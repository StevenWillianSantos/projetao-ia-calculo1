"""
Roda a base de casos (casos/base_casos.json), compara com o gabarito e faz o teste de ablação.

Uso:
  python avaliar_casos.py                 # sem LLM: totalmente determinístico, não gasta cota
  python avaliar_casos.py --llm           # usa o Gemini na extração neuro (respostas ficam em cache)
  python avaliar_casos.py --llm --parecer # também gera e verifica o parecer do Agente LLM (14 chamadas)
  python avaliar_casos.py --ablacao       # acrescenta o teste de ablação (combina com --llm)

Saída: resultados/avaliacao_<modo>.md e resultados/avaliacao_<modo>.json
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from llm import AGENTES, BASE_CASOS, AgenteOrquestradorLLM  # noqa: E402

RESULTADOS = BASE_DIR / "resultados"


def _ids(lista):
    return [x.split()[0] for x in lista]


def _regras(rastro, marcadores):
    padrao = re.compile(r"^(R\d\d)_\w+ \[(" + "|".join(marcadores) + r")\]")
    return sorted({m.group(1) for t in rastro if (m := padrao.match(t))})


def conferir_caso(caso, saida, usar_llm):
    """Compara a saída do orquestrador com o gabarito. Devolve {verificação: (ok|None, detalhe)}."""
    g, d = caso["gabarito"], caso["dados_aluno"]
    diag, dec = saida["diagnosticos_especialistas"], saida["decisao"]
    r = {}

    s = diag.get("simbolico")
    if s:
        res, gs = s["resultado"], g["simbolico"]
        r["simb_status"] = (res["status_regimental"] == gs["status_regimental"], res["status_regimental"])
        r["simb_media"] = (res["media_parcial"] == gs["media_parcial"], res["media_parcial"])
        r["simb_final"] = (res["nota_necessaria_final"] == gs["nota_necessaria_final"], res["nota_necessaria_final"])
        disp = _regras(s["rastro_regras_disparadas"], ["DISPARADA", "PARCIAL"])
        aus = _regras(s["rastro_regras_disparadas"], ["DADO_AUSENTE"])
        r["simb_regras"] = (disp == sorted(gs["regras_disparadas"]) and aus == sorted(gs["regras_dado_ausente"]),
                            f"{disp} / ausentes {aus}")

    p = diag.get("probabilistico")
    if p:
        gp = g["probabilistico"]
        evid = {k.split()[1].rstrip(":"): (1 if "Suficiente" in k else 0) for k in p["evidencias_utilizadas"]}
        prob = p["resultado"]["probabilidade_risco_reprovacao_pct"]
        r["prob_evidencias"] = (evid == gp["evidencias"], evid)
        r["prob_valor"] = (abs(prob - gp["probabilidade_referencia_pct"]) <= 0.05, prob)

    n = diag.get("neuro_simbolico")
    if n:
        lac = _ids(n["resultado"]["lacunas_raiz_encontradas"])
        esperado = g["neuro_simbolico"]["lacunas_raiz"]
        depende_llm = bool(d.get("observacao_qualitativa")) and g["neuro_simbolico"]["conceitos_relato_aceitos"]
        if lac != esperado and depende_llm and not usar_llm:
            r["neuro_lacunas"] = (None, f"{lac} (depende da LLM)")
        else:
            r["neuro_lacunas"] = (lac == esperado, lac)
        if usar_llm and d.get("observacao_qualitativa"):
            extr = n["extracoes_neuro_llm"]
            aceitos = set(g["neuro_simbolico"]["conceitos_relato_aceitos"])
            r["neuro_extracao"] = (set(extr) <= aceitos and (bool(extr) == bool(aceitos)),
                                   f"{extr} via {n.get('modelo_llm_utilizado')}")

    gc = g["consolidado"]
    r["nivel_final"] = (dec["nivel_risco_final"] == gc["nivel_risco_final"], dec["nivel_risco_final"])
    esperado_conf = gc["conflito"] is not None
    # Conflito que só aparece pelo relato (extração da LLM) não é avaliável no modo sem LLM
    conflito_via_relato = (esperado_conf and "neuro_simbolico" in gc["conflito"]["agentes"]
                           and g["neuro_simbolico"]["conceitos_relato_aceitos"]
                           and not (d.get("diagnostico_conceitual") or {}).get("topicos_com_dificuldade"))
    if conflito_via_relato and not usar_llm and not dec["conflito"]:
        r["conflito_detectado"] = (None, "não (depende da LLM)")
    else:
        r["conflito_detectado"] = (dec["conflito"] == esperado_conf, "sim" if dec["conflito"] else "não")
    if esperado_conf and dec["conflito"]:
        regra = gc["conflito"]["regra_de_resolucao"]
        r["regra_resolucao"] = (regra in dec["regras_aplicadas"], ", ".join(dec["regras_aplicadas"]))

    par = saida.get("parecer_llm")
    if par and par["gerado_por"] != "fallback (sem LLM)":
        v = par["verificacao"]
        r["parecer_verificado"] = (v["aprovado"], f"{par['gerado_por']}; " + ("; ".join(v["problemas"]) or "ok"))
    return r


def rodar(casos, ativos, usar_llm, gerar_parecer):
    orq = AgenteOrquestradorLLM(agentes_ativos=ativos, usar_llm=usar_llm, verbose=False,
                                api_key=os.environ.get("GEMINI_API_KEY") or _chave_do_llm_py())
    saidas = {}
    for caso in casos:
        saidas[caso["id"]] = orq.orquestrar_analise(caso["dados_aluno"], gerar_parecer=gerar_parecer)
    return saidas


def _chave_do_llm_py():
    m = re.search(r'API_KEY_GEMINI = "([^"]+)"', (BASE_DIR / "llm.py").read_text(encoding="utf-8"))
    return m.group(1) if m else None


def _marca(ok):
    return "✅" if ok is True else ("❌" if ok is False else "➖")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--llm", action="store_true", help="usa o Gemini (com cache) na extração neuro")
    ap.add_argument("--parecer", action="store_true", help="gera e verifica o parecer do Agente LLM (exige --llm)")
    ap.add_argument("--ablacao", action="store_true", help="roda o teste de ablação")
    args = ap.parse_args()
    if args.parecer and not args.llm:
        ap.error("--parecer exige --llm")

    casos = json.loads(BASE_CASOS.read_text(encoding="utf-8"))["casos"]
    modo = "com_llm" if args.llm else "sem_llm"
    print(f"Rodando {len(casos)} casos ({modo})...")

    saidas = rodar(casos, AGENTES, args.llm, args.parecer)
    conferencia = {c["id"]: conferir_caso(c, saidas[c["id"]], args.llm) for c in casos}

    # ----------------------------------------------------------- tabela principal
    colunas = ["simb_status", "simb_media", "simb_final", "simb_regras", "prob_evidencias", "prob_valor",
               "neuro_lacunas", "neuro_extracao", "nivel_final", "conflito_detectado", "regra_resolucao",
               "parecer_verificado"]
    colunas = [c for c in colunas if any(c in conferencia[k] for k in conferencia)]
    md = [f"# Resultados da base de casos ({modo})", "",
          f"Gerado em {datetime.now():%d/%m/%Y %H:%M} por `avaliar_casos.py`. "
          "✅ = igual ao gabarito, ❌ = diferente, ➖ = não avaliável neste modo.", "",
          "## Conferência por caso", "",
          "| Caso | Categoria | " + " | ".join(colunas) + " |",
          "|---|---|" + "---|" * len(colunas)]
    totais = {c: [0, 0] for c in colunas}
    for caso in casos:
        conf = conferencia[caso["id"]]
        celulas = []
        for c in colunas:
            if c in conf:
                ok, _ = conf[c]
                celulas.append(_marca(ok))
                if ok is not None:
                    totais[c][1] += 1
                    totais[c][0] += ok is True
            else:
                celulas.append("")
        md.append(f"| {caso['id']} | {caso['categoria']} | " + " | ".join(celulas) + " |")
    md.append("| **Total** | | " + " | ".join(f"**{a}/{b}**" for a, b in totais.values()) + " |")

    md += ["", "## Decisão do sistema por caso", "",
           "| Caso | Vereditos (simb / prob / neuro) | Conflito | Regra | Status final | Risco final | Risco esperado |",
           "|---|---|---|---|---|---|---|"]
    for caso in casos:
        dec = saidas[caso["id"]]["decisao"]
        v = dec["vereditos"]
        md.append(f"| {caso['id']} | {v['simbolico']} / {v['probabilistico']} / {v['neuro_simbolico']} | "
                  f"{'sim' if dec['conflito'] else 'não'} | {', '.join(dec['regras_aplicadas']) or '—'} | "
                  f"{dec['status_final']} | {dec['nivel_risco_final']} | {caso['gabarito']['consolidado']['nivel_risco_final']} |")

    divergencias = [(cid, c, det) for cid, conf in conferencia.items() for c, (ok, det) in conf.items() if ok is False]
    md += ["", "## Divergências em relação ao gabarito", ""]
    md += [f"- **{cid}** `{c}`: obtido {det}" for cid, c, det in divergencias] or ["Nenhuma."]

    resultado_json = {"modo": modo, "conferencia": {k: {c: {"ok": ok, "obtido": str(det)} for c, (ok, det) in v.items()}
                                                    for k, v in conferencia.items()},
                      "decisoes": {k: s["decisao"] for k, s in saidas.items()}}

    # ----------------------------------------------------------- ablação
    if args.ablacao:
        print("Rodando ablação...")
        configs = {"completo": AGENTES}
        for ag in AGENTES:
            configs[f"sem_{ag}"] = tuple(a for a in AGENTES if a != ag)
        md += ["", "## Teste de ablação", "",
               "Cada linha remove um agente e roda os mesmos casos. O parecer do Agente LLM não entra nas métricas numéricas.", "",
               "| Configuração | Risco final correto | Conflitos detectados corretamente | Casos com lacunas apontadas | Casos com status regimental | Casos com parecer justificado | Casos que mudam o risco final |",
               "|---|---|---|---|---|---|---|"]
        ref = None
        resultado_json["ablacao"] = {}
        for nome, ativos in configs.items():
            sa = saidas if nome == "completo" else rodar(casos, ativos, args.llm, gerar_parecer=False)
            if ref is None:
                ref = sa
            nivel_ok = sum(sa[c["id"]]["decisao"]["nivel_risco_final"] == c["gabarito"]["consolidado"]["nivel_risco_final"] for c in casos)
            conf_ok = sum(sa[c["id"]]["decisao"]["conflito"] == (c["gabarito"]["consolidado"]["conflito"] is not None) for c in casos)
            com_lacuna = sum(bool(sa[c["id"]]["decisao"]["alvos_de_intervencao"]) for c in casos)
            com_status = sum("desligado" not in sa[c["id"]]["decisao"]["status_final"] for c in casos)
            com_parecer = len(casos) if "llm" in ativos else 0
            mudam = [c["id"] for c in casos
                     if sa[c["id"]]["decisao"]["nivel_risco_final"] != ref[c["id"]]["decisao"]["nivel_risco_final"]]
            md.append(f"| {nome} | {nivel_ok}/{len(casos)} | {conf_ok}/{len(casos)} | {com_lacuna} | {com_status} | "
                      f"{com_parecer} | {', '.join(mudam) or '—'} |")
            resultado_json["ablacao"][nome] = {"nivel_ok": nivel_ok, "conflito_ok": conf_ok, "com_lacuna": com_lacuna,
                                               "com_status": com_status, "mudam_risco": mudam}

    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / f"avaliacao_{modo}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (RESULTADOS / f"avaliacao_{modo}.json").write_text(json.dumps(resultado_json, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(md))
    print(f"\nSalvo em resultados/avaliacao_{modo}.md")


if __name__ == "__main__":
    main()
