"""
Detecção e resolução de conflitos entre os agentes (protocolo P6-RES).

Cada agente devolve um "veredito" no formato comum:
    {"nivel_risco": "Baixo" | "Moderado" | "Alto" | "Indeterminado",
     "tipo": "exato" | "minimo",      # "minimo" = "pelo menos este nível"
     "definitivo": bool,              # situação já decidida pelo regimento
     "dados_completos": bool,         # (só simbólico) as duas ABs estão lançadas
     "justificativa": str}

Conflito:
- dois vereditos "exatos" com níveis diferentes;
- um veredito "minimo" acima de um veredito "exato" (ex.: lacunas de base x risco Baixo).
Vereditos "Indeterminado" não participam.

Resolução (P6-RES):
- Regra 1: status regimental definitivo (RF, RM, AP) vence qualquer probabilidade.
- Regra 2: fora disso, o status vem das regras e o nível de risco vem da rede Bayesiana,
           EXCETO quando as regras já usam as duas ABs (a rede só modela a AB1): aí vale o simbólico.
- Regra 3: lacunas do neuro-simbólico não mudam o risco; elas definem onde intervir.
"""
from typing import Any, Dict, List, Optional

ORDEM = {"Baixo": 0, "Moderado": 1, "Alto": 2}
NOMES = {"simbolico": "Simbólico", "probabilistico": "Probabilístico", "neuro_simbolico": "Neuro-Simbólico"}


def _veredito(diag: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not diag:
        return None
    v = diag.get("veredito")
    return v if v and v.get("nivel_risco") in ORDEM else None


def resolver(diagnosticos: Dict[str, Optional[Dict[str, Any]]]) -> Dict[str, Any]:
    """
    diagnosticos: {"simbolico": saída | None, "probabilistico": saída | None, "neuro_simbolico": saída | None}
    (None = agente desligado, por exemplo na ablação)
    """
    vereditos = {nome: _veredito(d) for nome, d in diagnosticos.items()}
    exatos = {n: v for n, v in vereditos.items() if v and v["tipo"] == "exato"}
    minimos = {n: v for n, v in vereditos.items() if v and v["tipo"] == "minimo"}

    simb = vereditos.get("simbolico")
    prob = vereditos.get("probabilistico")

    # ----------------------------------------------------------- decisão do nível de risco
    if simb and simb["definitivo"]:
        nivel, decidido_por, regra_decisao = simb["nivel_risco"], "simbolico", "P6-RES regra 1"
    elif simb and simb.get("dados_completos"):
        nivel, decidido_por, regra_decisao = simb["nivel_risco"], "simbolico", "P6-RES regra 2"
    elif prob:
        nivel, decidido_por, regra_decisao = prob["nivel_risco"], "probabilistico", "P6-RES regra 2"
    elif simb:
        nivel, decidido_por, regra_decisao = simb["nivel_risco"], "simbolico", "P6-RES regra 2"
    else:
        nivel, decidido_por, regra_decisao = "Indeterminado", None, None

    # ----------------------------------------------------------- detecção de conflitos
    conflitos: List[Dict[str, Any]] = []

    niveis_exatos = {v["nivel_risco"] for v in exatos.values()}
    if len(niveis_exatos) > 1:
        envolvidos = sorted(exatos)
        conflitos.append({
            "tipo": "nivel_de_risco",
            "agentes": envolvidos,
            "descricao": "; ".join(f"{NOMES[n]}: {exatos[n]['nivel_risco']} ({exatos[n]['justificativa']})"
                                   for n in envolvidos),
            "regra_aplicada": regra_decisao,
            "vencedor": decidido_por,
        })

    for n, v in minimos.items():
        abaixo = [m for m, e in exatos.items() if ORDEM[e["nivel_risco"]] < ORDEM[v["nivel_risco"]]]
        if abaixo:
            conflitos.append({
                "tipo": "lacuna_vs_risco",
                "agentes": sorted([n] + abaixo),
                "descricao": (f"{NOMES[n]}: pelo menos {v['nivel_risco']} ({v['justificativa']}) x "
                              + "; ".join(f"{NOMES[m]}: {exatos[m]['nivel_risco']}" for m in abaixo)),
                "regra_aplicada": "P6-RES regra 3",
                "vencedor": "nenhum (complementares: risco segue a decisão, intervenção segue as lacunas)",
            })

    # ----------------------------------------------------------- status e intervenção
    status = (diagnosticos.get("simbolico") or {}).get("resultado", {}).get("status_regimental")
    neuro = diagnosticos.get("neuro_simbolico") or {}
    lacunas = neuro.get("resultado", {}).get("lacunas_raiz_encontradas", [])

    return {
        "status_final": status or "Indeterminado (agente simbólico desligado)",
        "nivel_risco_final": nivel,
        "decidido_por": decidido_por,
        "regra_de_decisao": regra_decisao,
        "vereditos": {n: (v["nivel_risco"] if v else ("Indeterminado" if diagnosticos.get(n) else "desligado"))
                      for n, v in vereditos.items()},
        "conflito": bool(conflitos),
        "conflitos": conflitos,
        "regras_aplicadas": sorted({c["regra_aplicada"] for c in conflitos if c["regra_aplicada"]}),
        "alvos_de_intervencao": lacunas,
    }
