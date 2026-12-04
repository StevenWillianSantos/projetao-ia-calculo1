"""
Orquestrador do sistema multiagente e Agente LLM.

Fluxo:
  1. Os três agentes especialistas avaliam o aluno (simbólico, probabilístico, neuro-simbólico).
  2. resolucao_conflitos.resolver() compara os vereditos, detecta conflitos e decide (protocolo P6-RES).
  3. O Agente LLM recebe os protocolos (protocolos/protocolos.md), os diagnósticos e a decisão,
     e escreve um parecer que JUSTIFICA a decisão citando os protocolos.
  4. O parecer é verificado automaticamente (IDs de protocolo, tópicos e nível de risco citados).

Uso:  python llm.py                          -> roda o caso C01 da base (conflito regras x rede)
      python llm.py C02                      -> roda outro caso da base
      python llm.py C01 --sem simbolico      -> ablação: desliga um agente e compara com o sistema completo
      python llm.py C01 --sem simbolico --sem-parecer   -> idem, sem gerar o parecer (não gasta cota)
"""
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Set

from agente_simbolico import AgenteSimbolico
from agente_probabilistico import AgenteProbabilistico
from agente_neuro_simbolico import AgenteNeuroSimbolico
from gemini_util import ClienteGemini, MODELO_PRINCIPAL
from resolucao_conflitos import ORDEM, resolver

BASE_DIR = Path(__file__).resolve().parent
PROTOCOLOS_MD = BASE_DIR / "protocolos" / "protocolos.md"
BASE_CASOS = BASE_DIR / "casos" / "base_casos.json"

AGENTES = ("simbolico", "probabilistico", "neuro_simbolico", "llm")


class AgenteLLM:
    """
    Agente LLM: justifica a decisão do sistema com base nos protocolos fornecidos.
    A saída é verificada por regras simples antes de ser aceita.
    """

    def __init__(self, cliente: ClienteGemini, ids_ontologia: Set[str],
                 caminho_protocolos: Path = PROTOCOLOS_MD):
        self.cliente = cliente
        self.ids_ontologia = ids_ontologia
        self.protocolos_txt = caminho_protocolos.read_text(encoding="utf-8")
        self.ids_protocolos = set(re.findall(r"^## \[(P\d-[A-Z]+)\]", self.protocolos_txt, re.M))

    # ------------------------------------------------------------------ prompt
    def _montar_prompt(self, aluno_id: str, diagnosticos: Dict[str, Any], decisao: Dict[str, Any]) -> str:
        resumo = {}
        if diagnosticos.get("simbolico"):
            s = diagnosticos["simbolico"]
            resumo["agente_regras"] = {"rastro_de_regras": s["rastro_regras_disparadas"], "resultado": s["resultado"]}
        if diagnosticos.get("probabilistico"):
            p = diagnosticos["probabilistico"]
            resumo["agente_bayesiano"] = {"resultado": p["resultado"], "evidencias": p["evidencias_utilizadas"],
                                          "explicacao": p["explicacao_probabilistica"]}
        if diagnosticos.get("neuro_simbolico"):
            resumo["agente_neuro_simbolico"] = diagnosticos["neuro_simbolico"]["resultado"]

        return f"""Você é o Agente LLM de um sistema multiagente que acompanha alunos de Cálculo 1.
Sua tarefa é JUSTIFICAR a decisão já tomada pelo sistema, com base EXCLUSIVAMENTE nos protocolos abaixo
e nos diagnósticos dos agentes. Não invente regras, notas, tópicos ou percentuais.

=== PROTOCOLOS ===
{self.protocolos_txt}

=== DIAGNÓSTICOS DOS AGENTES (aluno {aluno_id}) ===
{json.dumps(resumo, indent=1, ensure_ascii=False)}

=== DECISÃO DO SISTEMA (já resolvida pelo protocolo P6-RES) ===
{json.dumps({k: decisao[k] for k in ("status_final", "nivel_risco_final", "regra_de_decisao", "conflitos", "alvos_de_intervencao")}, indent=1, ensure_ascii=False)}

=== INSTRUÇÕES ===
- Cite o ID do protocolo entre colchetes (ex.: [P1-REG]) em cada afirmação baseada numa regra.
- Escreva explicitamente o nível de risco final ("{decisao['nivel_risco_final']}") e o status final.
- Não contradiga a decisão. Se houver conflito, explique qual agente prevaleceu e por qual regra do [P6-RES].
- Só cite tópicos (T0.1, T2.5...) que aparecem nos diagnósticos acima.

Estruture o parecer em:
1. **Resumo da situação acadêmica** (status, frequência, notas, nível de risco).
2. **Conflitos entre os agentes e como foram resolvidos** (ou "não houve conflito").
3. **Diagnóstico causal** (lacunas de base, se houver).
4. **Plano de intervenção** (3 ações concretas para o docente ou a monitoria).
5. **Mensagem ao aluno** (um parágrafo construtivo).
"""

    # ------------------------------------------------------------------ verificação
    def verificar(self, texto: str, decisao: Dict[str, Any], diagnosticos: Dict[str, Any]) -> Dict[str, Any]:
        problemas, avisos = [], []

        citados = set(re.findall(r"\[(P\d-[A-Z]+)\]", texto))
        if not citados:
            problemas.append("Não cita nenhum protocolo.")
        invalidos = citados - self.ids_protocolos
        if invalidos:
            problemas.append(f"Cita protocolos inexistentes: {sorted(invalidos)}.")

        topicos = set(re.findall(r"\bT\d\.\d\b", texto))
        inexistentes = topicos - self.ids_ontologia
        if inexistentes:
            problemas.append(f"Cita tópicos inexistentes na ontologia: {sorted(inexistentes)}.")
        neuro = (diagnosticos.get("neuro_simbolico") or {}).get("resultado", {})
        respaldados = {x.split()[0] for x in neuro.get("conceitos_avancados_afetados", []) + neuro.get("lacunas_raiz_encontradas", [])}
        for cam in neuro.get("detalhamento_caminho_causal", {}).values():
            respaldados |= {x.split()[0] for x in cam}
        sem_respaldo = (topicos & self.ids_ontologia) - respaldados
        if sem_respaldo:
            avisos.append(f"Cita tópicos que nenhum agente apontou: {sorted(sem_respaldo)}.")

        nivel = decisao["nivel_risco_final"]
        if nivel in ORDEM and nivel.lower() not in texto.lower():
            problemas.append(f"Não menciona o nível de risco final ('{nivel}').")

        if decisao["conflito"] and "P6-RES" not in citados:
            problemas.append("Há conflito, mas o parecer não cita a regra de resolução [P6-RES].")

        return {"aprovado": not problemas, "problemas": problemas, "avisos": avisos,
                "protocolos_citados": sorted(citados), "topicos_citados": sorted(topicos)}

    # ------------------------------------------------------------------ fallback
    @staticmethod
    def _parecer_fallback(aluno_id: str, decisao: Dict[str, Any], motivo: str) -> str:
        lacunas = ", ".join(decisao["alvos_de_intervencao"]) or "nenhuma"
        if decisao["conflito"]:
            conflitos = " ".join(f"{c['descricao']} -> resolvido por [{c['regra_aplicada'].split()[0]}] {c['regra_aplicada'].split(' ', 1)[1]}."
                                 for c in decisao["conflitos"])
        else:
            conflitos = "Não houve conflito entre os agentes."
        return (
            f"⚠️ [Parecer gerado sem LLM: {motivo}]\n\n"
            f"Aluno {aluno_id}. Status final: {decisao['status_final']} [P1-REG]. "
            f"Nível de risco final: {decisao['nivel_risco_final']}.\n"
            f"Conflitos: {conflitos}\n"
            f"Lacunas de base [P4-ONT]: {lacunas}.\n"
            f"Recomendação: monitoria focada nas lacunas apontadas e acompanhamento do engajamento [P2-ENG]."
        )

    # ------------------------------------------------------------------ execução
    def justificar(self, aluno_id: str, diagnosticos: Dict[str, Any], decisao: Dict[str, Any],
                   usar_llm: bool = True) -> Dict[str, Any]:
        resposta = {"texto": None, "modelo": None, "do_cache": False, "erros": ["LLM desligada"]}
        if usar_llm:
            prompt = self._montar_prompt(aluno_id, diagnosticos, decisao)
            resposta = self.cliente.gerar(prompt, tarefa="Agente LLM/parecer")

        if resposta["texto"]:
            texto, gerado_por = resposta["texto"], resposta["modelo"]
        else:
            motivo = (resposta["erros"] or ["sem resposta"])[-1]
            texto, gerado_por = self._parecer_fallback(aluno_id, decisao, motivo), "fallback (sem LLM)"

        return {
            "texto": texto,
            "gerado_por": gerado_por,
            "do_cache": resposta["do_cache"],
            "erros_de_chamada": resposta["erros"],
            "verificacao": self.verificar(texto, decisao, diagnosticos),
        }


class AgenteOrquestradorLLM:
    """
    Coordena os agentes. agentes_ativos permite desligar qualquer agente (teste de ablação).
    usar_llm=False roda tudo sem chamar o Gemini (extração neuro desligada, parecer por fallback).
    """

    def __init__(self, api_key: Optional[str] = None, model_name: str = MODELO_PRINCIPAL,
                 agentes_ativos: Optional[Iterable[str]] = None, usar_llm: bool = True,
                 usar_cache: bool = True, verbose: bool = True):
        self.ativos = set(agentes_ativos) if agentes_ativos is not None else set(AGENTES)
        desconhecidos = self.ativos - set(AGENTES)
        if desconhecidos:
            raise ValueError(f"Agentes desconhecidos: {desconhecidos}")
        self.usar_llm = usar_llm
        self.verbose = verbose
        # A chave é resolvida uma única vez aqui e o cliente é compartilhado pelos agentes que usam LLM
        self.cliente = ClienteGemini(api_key=api_key, modelo=model_name, usar_cache=usar_cache, verbose=verbose)

        self.agente_simbolico = AgenteSimbolico()
        self.agente_probabilistico = AgenteProbabilistico()
        self.agente_neuro_simbolico = AgenteNeuroSimbolico(cliente=self.cliente, usar_llm=usar_llm)
        self.agente_llm = AgenteLLM(self.cliente, ids_ontologia=set(self.agente_neuro_simbolico.grafo_prerequisitos.nodes))

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg)

    def orquestrar_analise(self, dados_aluno: dict, gerar_parecer: bool = True) -> dict:
        especialistas = [
            ("simbolico", "Agente Simbólico (Regimento)", self.agente_simbolico),
            ("probabilistico", "Agente Probabilístico (Rede Bayesiana)", self.agente_probabilistico),
            ("neuro_simbolico", "Agente Neuro-Simbólico (LLM + Grafo de Pré-requisitos)", self.agente_neuro_simbolico),
        ]
        diagnosticos: Dict[str, Any] = {}
        for i, (nome, rotulo, agente) in enumerate(especialistas, start=1):
            if nome in self.ativos:
                self._log(f"🔄 [{i}/3] Executando {rotulo}...")
                diagnosticos[nome] = agente.avaliar_aluno(dados_aluno)
            else:
                self._log(f"⏭️  [{i}/3] {rotulo} desligado.")
                diagnosticos[nome] = None

        decisao = resolver(diagnosticos)
        aluno_id = dados_aluno.get("aluno_id", "DESCONHECIDO")

        parecer = None
        if gerar_parecer and "llm" in self.ativos:
            self._log("\n🧠 Agente LLM justificando a decisão com base nos protocolos...")
            parecer = self.agente_llm.justificar(aluno_id, diagnosticos, decisao, usar_llm=self.usar_llm)

        return {
            "aluno_id": aluno_id,
            "agentes_ativos": sorted(self.ativos),
            "diagnosticos_especialistas": diagnosticos,
            "decisao": decisao,
            "parecer_llm": parecer,
            "parecer_pedagogico_llm": parecer["texto"] if parecer else None,
        }


def carregar_caso(caso_id: str) -> dict:
    base = json.loads(BASE_CASOS.read_text(encoding="utf-8"))
    for caso in base["casos"]:
        if caso["id"] == caso_id:
            return caso
    raise SystemExit(f"Caso {caso_id} não existe em {BASE_CASOS.name}.")


if __name__ == "__main__":
    API_KEY_GEMINI = "AQ.Ab8RN6L6XziUxDsOgcgDy5SuJ1Hs-H69vzLYD8z37R4l652m1Q"

    import argparse
    ap = argparse.ArgumentParser(description="Roda um caso da base com todos os agentes ou com alguns desligados.")
    ap.add_argument("caso", nargs="?", default="C01", help="ID do caso (padrão: C01)")
    ap.add_argument("--sem", nargs="+", default=[], choices=AGENTES, metavar="AGENTE",
                    help=f"desliga um ou mais agentes (ablação): {', '.join(AGENTES)}")
    ap.add_argument("--sem-parecer", action="store_true", help="não gera o parecer do Agente LLM")
    args = ap.parse_args()

    caso = carregar_caso(args.caso)
    ativos = [a for a in AGENTES if a not in args.sem]
    print(f"📂 Caso {caso['id']}: {caso['titulo']}")
    if args.sem:
        print(f"🔌 Ablação: agente(s) desligado(s): {', '.join(args.sem)}")
    print()

    orquestrador = AgenteOrquestradorLLM(api_key=API_KEY_GEMINI, agentes_ativos=ativos)
    relatorio = orquestrador.orquestrar_analise(caso["dados_aluno"], gerar_parecer=not args.sem_parecer)
    decisao = relatorio["decisao"]

    print("\n" + "=" * 70)
    print("                 VEREDITOS E RESOLUÇÃO DE CONFLITOS")
    print("=" * 70)
    for agente, nivel in decisao["vereditos"].items():
        print(f"  {agente:<16} -> {nivel}")
    if decisao["conflito"]:
        for c in decisao["conflitos"]:
            print(f"\n  ⚔️  CONFLITO ({c['tipo']}): {c['descricao']}")
            print(f"      Resolução: {c['regra_aplicada']} | prevalece: {c['vencedor']}")
    else:
        print("\n  ✅ Sem conflito entre os agentes.")
    print(f"\n  Status final: {decisao['status_final']}")
    print(f"  Nível de risco final: {decisao['nivel_risco_final']} (decidido por {decisao['decidido_por']}, {decisao['regra_de_decisao']})")
    print(f"  Alvos de intervenção: {', '.join(decisao['alvos_de_intervencao']) or 'nenhum'}")

    if args.sem:
        # Mesmo caso com todos os agentes, para mostrar o que a remoção mudou
        completo = AgenteOrquestradorLLM(api_key=API_KEY_GEMINI, verbose=False).orquestrar_analise(
            caso["dados_aluno"], gerar_parecer=False)["decisao"]
        print("\n" + "=" * 70)
        print("                 COMPARAÇÃO COM O SISTEMA COMPLETO")
        print("=" * 70)
        linhas = [
            ("Status final", completo["status_final"], decisao["status_final"]),
            ("Nível de risco final", completo["nivel_risco_final"], decisao["nivel_risco_final"]),
            ("Conflito detectado", "sim" if completo["conflito"] else "não", "sim" if decisao["conflito"] else "não"),
            ("Alvos de intervenção", ", ".join(x.split()[0] for x in completo["alvos_de_intervencao"]) or "nenhum",
             ", ".join(x.split()[0] for x in decisao["alvos_de_intervencao"]) or "nenhum"),
            # Capacidade do sistema, não se o parecer foi gerado nesta execução (--sem-parecer)
            ("Parecer do Agente LLM", "sim", "não" if "llm" in args.sem else "sim"),
        ]
        print(f"  {'':<24}{'Completo':<34}{'Sem ' + ', '.join(args.sem)}")
        for rotulo, a, b in linhas:
            print(f"  {rotulo:<24}{a:<34}{b}{'   <- mudou' if a != b else ''}")

    parecer = relatorio["parecer_llm"]
    if parecer is None:
        motivo = "Agente LLM desligado" if "llm" in args.sem else "opção --sem-parecer"
        print(f"\n(Sem parecer: {motivo}.)")
        sys.exit(0)
    print("\n" + "=" * 70)
    print(f"        PARECER DO AGENTE LLM (gerado por: {parecer['gerado_por']}"
          f"{', do cache' if parecer['do_cache'] else ''})")
    print("=" * 70 + "\n")
    print(parecer["texto"])
    v = parecer["verificacao"]
    print("\n" + "-" * 70)
    print(f"Verificação automática do parecer: {'APROVADO' if v['aprovado'] else 'REPROVADO'}")
    for p in v["problemas"]:
        print(f"  ❌ {p}")
    for a in v["avisos"]:
        print(f"  ⚠️ {a}")
    print(f"  Protocolos citados: {v['protocolos_citados']}")
