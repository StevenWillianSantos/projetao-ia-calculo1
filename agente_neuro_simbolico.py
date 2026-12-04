import json
from pathlib import Path
from typing import Dict, List, Any, Optional

import networkx as nx
import pandas as pd

from gemini_util import ClienteGemini, MODELO_PRINCIPAL


# Fonte única da verdade da ontologia (gerada por gerar_ontologia.py)
ONTOLOGIA_CSV = Path(__file__).resolve().parent / "CSV" / "ontologia_calculo1.csv"


class AgenteNeuroSimbolico:
    """
    Agente Neuro-Simbólico Híbrido:
    - Componente Neuro (LLM): Extrai conceitos estruturados (IDs da ontologia) a partir de
      queixas/relatos não estruturados.
    - Componente Simbólico (Grafo DAG via NetworkX): Consome os conceitos e navega deterministicamente
      na ontologia de pré-requisitos (CSV/ontologia_calculo1.csv) para encontrar as lacunas-raiz.
    """
    def __init__(self, api_key: str = None, model_name: str = MODELO_PRINCIPAL,
                 caminho_ontologia: Path = ONTOLOGIA_CSV,
                 cliente: Optional[ClienteGemini] = None, usar_llm: bool = True):
        # usar_llm=False desliga a etapa neuro (útil para testes determinísticos e ablação)
        self.usar_llm = usar_llm
        self.cliente = cliente or ClienteGemini(api_key=api_key, modelo=model_name)
        self.ultimo_modelo: Optional[str] = None

        # Inicializa o Grafo Dirigido Acíclico (DAG) da ontologia de pré-requisitos
        self.grafo_prerequisitos = self._construir_grafo_ontologia(caminho_ontologia)

    def _construir_grafo_ontologia(self, caminho_csv: Path) -> nx.DiGraph:
        """
        Constrói o grafo de dependências a partir do CSV da ontologia.
        Uma aresta (A, B) indica que A é pré-requisito direto de B.
        Tópicos da 'Unidade 0' são a base (Ensino Médio / Módulo 0); os demais são Cálculo 1.
        """
        df = pd.read_csv(caminho_csv, encoding="utf-8-sig").fillna("")
        G = nx.DiGraph()

        for _, row in df.iterrows():
            G.add_node(
                row["id_assunto"],
                nome=row["assunto"],
                unidade=row["unidade"],
                tipo="Base_Ensino_Medio" if row["unidade"] == "Unidade 0" else "Calculo_1",
            )

        for _, row in df.iterrows():
            for pre in filter(None, (p.strip() for p in str(row["pre_requisitos"]).split(";"))):
                if pre not in G:
                    raise ValueError(f"Pré-requisito '{pre}' de {row['id_assunto']} não existe na ontologia.")
                G.add_edge(pre, row["id_assunto"])

        if not nx.is_directed_acyclic_graph(G):
            raise ValueError("A ontologia de pré-requisitos contém ciclos.")

        return G

    def _nome(self, id_conceito: str) -> str:
        return self.grafo_prerequisitos.nodes[id_conceito].get("nome", id_conceito)

    def extrair_conceitos_neuro(self, relato_aluno: str) -> List[str]:
        """
        ETAPA NEURO: Processa texto livre utilizando LLM e extrai IDs de conceitos da ontologia.
        """
        self.ultimo_modelo = None
        if not self.usar_llm or not relato_aluno:
            return []

        # Lista permitida gerada a partir do próprio grafo (sempre sincronizada com o CSV)
        lista_permitida = "\n".join(
            f"- {no}: {dados['nome']}"
            for no, dados in self.grafo_prerequisitos.nodes(data=True)
        )

        prompt = f"""
Você é um sistema extrator de conceitos matemáticos para Cálculo 1.
Analise a queixa/relato do estudante a seguir e extraia APENAS os conceitos diretamente afetados presentes na lista permitida.

LISTA PERMITIDA DE CONCEITOS (ID: descrição):
{lista_permitida}

Texto do Estudante/Observação:
"{relato_aluno}"

Responda EXCLUSIVAMENTE um objeto JSON com os IDs, no formato:
{{"conceitos_identificados": ["T1.3", "T2.5"]}}
"""

        resposta = self.cliente.gerar(prompt, tarefa="Neuro-Simbólico/extração")
        self.ultimo_modelo = resposta["modelo"]
        if resposta["texto"] is None:
            print("⚠️ [Neuro-Simbólico] Nenhum modelo disponível; seguindo só com os tópicos estruturados.")
            return []

        try:
            txt = resposta["texto"].strip()
            if "```" in txt:
                txt = txt.split("```")[1]
                if txt.startswith("json"):
                    txt = txt[4:]
            ids = json.loads(txt.strip()).get("conceitos_identificados", [])
        except (json.JSONDecodeError, AttributeError) as e:
            print(f"⚠️ [Neuro-Simbólico] Resposta da LLM não é um JSON válido: {e}")
            return []

        # Guarda simbólica: descarta qualquer ID que a LLM tenha inventado
        descartados = [i for i in ids if i not in self.grafo_prerequisitos]
        if descartados:
            print(f"⚠️ [Neuro-Simbólico] IDs inexistentes descartados: {descartados}")
        return [i for i in ids if i in self.grafo_prerequisitos]

    def inferir_lacunas_simbolico(self, conceitos_afetados: List[str]) -> Dict[str, Any]:
        """
        ETAPA SIMBÓLICA: Navega no Grafo DAG (ancestors) para rastrear as raízes da defasagem.
        """
        lacunas_raiz = set()
        caminhos_causais = {}
        conceitos_desconhecidos = []

        for conceito in conceitos_afetados:
            if conceito not in self.grafo_prerequisitos:
                conceitos_desconhecidos.append(conceito)
                continue

            # Todos os pré-requisitos (diretos e indiretos), em ordem topológica
            antecessores = nx.ancestors(self.grafo_prerequisitos, conceito)
            ordenados = [n for n in nx.topological_sort(self.grafo_prerequisitos) if n in antecessores]

            # Filtra apenas os antecessores pertencentes à base (Unidade 0).
            # O próprio conceito também entra: se a dificuldade já está num tópico de base,
            # ele é a lacuna-raiz (nx.ancestors não inclui o nó de origem).
            lacunas = {
                node for node in antecessores | {conceito}
                if self.grafo_prerequisitos.nodes[node].get("tipo") == "Base_Ensino_Medio"
            }
            lacunas_raiz.update(lacunas)
            caminhos_causais[f"{conceito} ({self._nome(conceito)})"] = [
                f"{n} ({self._nome(n)})" for n in ordenados
            ]

        resultado = {
            "conceitos_avancados_afetados": [
                f"{c} ({self._nome(c)})" for c in conceitos_afetados if c in self.grafo_prerequisitos
            ],
            "lacunas_raiz_encontradas": [f"{n} ({self._nome(n)})" for n in sorted(lacunas_raiz)],
            "detalhamento_caminho_causal": caminhos_causais
        }
        if conceitos_desconhecidos:
            resultado["conceitos_ignorados_fora_da_ontologia"] = conceitos_desconhecidos
        return resultado

    def avaliar_aluno(self, dados_aluno: dict) -> dict:
        """
        Executa o ciclo completo Neuro-Simbólico.
        """
        relato = dados_aluno.get("observacao_qualitativa", "")
        topicos_estruturados = (dados_aluno.get("diagnostico_conceitual") or {}).get("topicos_com_dificuldade", [])

        # 1. Extração Neuro (LLM) a partir do relato qualitativo
        conceitos_neuro = self.extrair_conceitos_neuro(relato) if relato else []

        # União dos conceitos (via relato LLM + via estrutura de dados), sem duplicatas e em ordem estável
        todos_conceitos = sorted(set(topicos_estruturados) | set(conceitos_neuro))

        # 2. Inferência Simbólica via Grafo
        resultado_simbolico = self.inferir_lacunas_simbolico(todos_conceitos)

        return {
            "agente": "Neuro-Simbólico",
            "extracoes_neuro_llm": conceitos_neuro,
            "modelo_llm_utilizado": self.ultimo_modelo,
            "resultado": resultado_simbolico,
            "veredito": self._veredito(todos_conceitos, resultado_simbolico),
        }

    @staticmethod
    def _veredito(conceitos: List[str], resultado: Dict[str, Any]) -> Dict[str, Any]:
        """
        Veredito no formato comum. Este agente não estima risco de reprovação:
        ele aponta lacunas. Por isso o nível é um MÍNIMO ('pelo menos Moderado'),
        e só entra em conflito com agentes que digam risco Baixo.
        """
        lacunas = resultado["lacunas_raiz_encontradas"]
        if not conceitos:
            return {"nivel_risco": "Indeterminado", "tipo": "minimo", "definitivo": False,
                    "justificativa": "Nenhuma dificuldade conceitual informada ou extraída."}
        if lacunas:
            return {"nivel_risco": "Moderado", "tipo": "minimo", "definitivo": False,
                    "justificativa": f"Lacunas de base encontradas: {', '.join(l.split()[0] for l in lacunas)}."}
        return {"nivel_risco": "Baixo", "tipo": "minimo", "definitivo": False,
                "justificativa": "Dificuldades informadas não levam a lacunas de base."}


# Teste isolado do agente
if __name__ == "__main__":
    agente = AgenteNeuroSimbolico()
    aluno_exemplo = {
        "observacao_qualitativa": "Sinto que não consigo resolver limites do tipo 0/0 e travo totalmente ao tentar derivar funções compostas usando a regra da cadeia.",
        "diagnostico_conceitual": {
            # IDs da ontologia; usados mesmo sem LLM disponível
            "topicos_com_dificuldade": ["T1.3", "T2.5"]
        }
    }
    res = agente.avaliar_aluno(aluno_exemplo)
    print(json.dumps(res, indent=2, ensure_ascii=False))
