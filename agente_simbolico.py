import json
from typing import Dict, Any, List, Optional


class AgenteSimbolico:
    """
    Agente Simbólico (Motor de Regras Regimentais):
    Avalia a situação acadêmica do estudante com base nas normas da UFAL
    (frequência mínima de 75% e critérios de rendimento) e registra o rastro
    completo das regras disparadas para explicabilidade.

    Critério de rendimento (AB1 = P1, AB2 = P2):
    - Média (AB1 + AB2) / 2 >= 7,0 -> aprovado por média.
    - Média < 7,0 (com frequência regular) -> prova final, em que a nota necessária
      é o que falta para a soma chegar a 14 (média 7): 14 - (AB1 + AB2).
      Se a nota necessária passar de 10,0, a aprovação é impossível (reprovado por média).
    """

    def __init__(self, freq_minima: float = 75.0, media_aprovacao: float = 7.0,
                 nota_maxima: float = 10.0, limiar_alerta_parcial: float = 5.0):
        self.freq_minima = freq_minima
        self.media_aprovacao = media_aprovacao
        self.nota_maxima = nota_maxima
        # Heurística do grupo (não regimental): nota da AB1 abaixo disso gera alerta no meio do semestre
        self.limiar_alerta_parcial = limiar_alerta_parcial

    def avaliar_aluno(self, dados_aluno: Dict[str, Any]) -> Dict[str, Any]:
        rastro_regras: List[str] = []
        alertas: List[str] = []

        meta = dados_aluno.get("meta_dados") or {}
        avaliacoes = dados_aluno.get("avaliacoes") or {}
        diag_inicial = dados_aluno.get("diagnostico_inicial") or {}

        freq: Optional[float] = meta.get("frequencia_percentual")
        listas_pct: Optional[float] = meta.get("listas_entregues_pct")
        acessos_moodle: Optional[int] = meta.get("acessos_moodle_semanais")

        p1: Optional[float] = avaliacoes.get("P1_limites")
        p2: Optional[float] = avaliacoes.get("P2_derivadas")

        status_regimental = "Indeterminado"
        elegivel_prova_final = True
        reprovado_por_falta = False
        nota_necessaria_final: Optional[float] = None

        # -----------------------------------------------------------------
        # REGRA 01: Verificação de Assiduidade (Limiar Regimental de 75%)
        # -----------------------------------------------------------------
        if freq is None:
            rastro_regras.append(
                "R01_VERIFICACAO_FREQUENCIA [DADO_AUSENTE]: Frequência não informada -> Assiduidade pendente de verificação."
            )
            alertas.append("Frequência não registrada no sistema")
        elif freq < self.freq_minima:
            reprovado_por_falta = True
            status_regimental = "Reprovado por Frequência (RF)"
            elegivel_prova_final = False
            rastro_regras.append(
                f"R01_VERIFICACAO_FREQUENCIA [DISPARADA]: Frequência {freq:.1f}% < {self.freq_minima:.1f}% -> Status definido como 'Reprovado por Frequência (RF)'."
            )
            rastro_regras.append(
                "R02_BLOQUEIO_AVALIACAO_FINAL [DISPARADA]: Estudante em situação de RF perde regimentalmente o direito à Prova Final."
            )
            alertas.append(f"Frequência crítica ({freq:.1f}%), abaixo do mínimo de {self.freq_minima:.1f}%")
        else:
            rastro_regras.append(
                f"R01_VERIFICACAO_FREQUENCIA [REGULAR]: Frequência {freq:.1f}% >= {self.freq_minima:.1f}% -> Requisito de assiduidade cumprido."
            )

        # -----------------------------------------------------------------
        # REGRA 03: Cálculo de Média Parcial
        # -----------------------------------------------------------------
        notas_disponiveis = [n for n in (p1, p2) if n is not None]
        media_parcial: Optional[float] = None

        if len(notas_disponiveis) == 2:
            media_parcial = round(sum(notas_disponiveis) / 2.0, 2)
            rastro_regras.append(
                f"R03_CALCULO_MEDIA_PARCIAL [DISPARADA]: P1 ({p1}) e P2 ({p2}) disponíveis -> Média Parcial = {media_parcial:.2f}."
            )
        elif len(notas_disponiveis) == 1:
            media_parcial = round(notas_disponiveis[0], 2)
            rastro_regras.append(
                f"R03_CALCULO_MEDIA_PARCIAL [PARCIAL]: Apenas uma avaliação lançada (P1={p1}, P2={p2}) -> Média provisória = {media_parcial:.2f}."
            )
        else:
            rastro_regras.append(
                "R03_CALCULO_MEDIA_PARCIAL [DADO_AUSENTE]: Nenhuma nota de prova lançada -> Média indisponível."
            )

        # -----------------------------------------------------------------
        # REGRAS 04 a 06: Enquadramento de Rendimento (se não houver RF)
        # -----------------------------------------------------------------
        if not reprovado_por_falta:
            if media_parcial is None:
                # Sem nenhuma nota não há como enquadrar o rendimento, com ou sem frequência
                status_regimental = "Dados Insuficientes para Enquadramento"
            elif p1 is None or p2 is None:
                # Semestre em andamento (uma AB pendente): informa quanto falta na AB pendente para a aprovação direta
                nota_necessaria_ab_pendente = round(2 * self.media_aprovacao - media_parcial, 2)
                if media_parcial < self.limiar_alerta_parcial:
                    status_regimental = "Em Curso - Alerta Crítico de Rendimento"
                    rastro_regras.append(
                        f"R04_MONITORAMENTO_SEMESTRE [DISPARADA]: Semestre em andamento (uma AB pendente) com nota lançada {media_parcial:.2f} < {self.limiar_alerta_parcial:.1f} "
                        f"-> Precisa de {nota_necessaria_ab_pendente:.2f} na AB pendente para média {self.media_aprovacao:.1f}; risco alto de ir para a final."
                    )
                    alertas.append(f"Nota inicial ({media_parcial:.2f}) abaixo do limiar de segurança")
                else:
                    status_regimental = "Em Curso - Regular"
                    rastro_regras.append(
                        f"R04_MONITORAMENTO_SEMESTRE [REGULAR]: Semestre em andamento (uma AB pendente) com nota lançada {media_parcial:.2f} >= {self.limiar_alerta_parcial:.1f} "
                        f"-> Precisa de {nota_necessaria_ab_pendente:.2f} na AB pendente para média {self.media_aprovacao:.1f}."
                    )
            elif media_parcial >= self.media_aprovacao:
                status_regimental = "Aprovado por Média (AP)"
                elegivel_prova_final = False
                rastro_regras.append(
                    f"R05_APROVACAO_DIRETA [DISPARADA]: Média {media_parcial:.2f} >= {self.media_aprovacao:.1f} e frequência regular -> Aprovado sem necessidade de prova final."
                )
            else:
                soma = round(p1 + p2, 2)
                nota_necessaria_final = round(2 * self.media_aprovacao - soma, 2)
                if nota_necessaria_final <= self.nota_maxima:
                    status_regimental = "Em Exame Final / Reavaliação"
                    rastro_regras.append(
                        f"R06_ENCAMINHAMENTO_FINAL [DISPARADA]: Média {media_parcial:.2f} < {self.media_aprovacao:.1f} -> Prova Final; "
                        f"nota necessária = {2 * self.media_aprovacao:.0f} - ({p1} + {p2}) = {nota_necessaria_final:.2f}."
                    )
                    if nota_necessaria_final > self.media_aprovacao:
                        alertas.append(f"Precisa de {nota_necessaria_final:.2f} na prova final")
                else:
                    status_regimental = "Reprovado por Média (RM)"
                    elegivel_prova_final = False
                    rastro_regras.append(
                        f"R06_REPROVACAO_POR_MEDIA [DISPARADA]: Nota necessária na final = {2 * self.media_aprovacao:.0f} - ({p1} + {p2}) = {nota_necessaria_final:.2f} "
                        f"> {self.nota_maxima:.1f} -> Aprovação impossível mesmo com nota máxima."
                    )
                    alertas.append(f"Média {media_parcial:.2f} não permite aprovação na final")

        # -----------------------------------------------------------------
        # REGRA 07: Monitoramento de Engajamento Contínuo
        # -----------------------------------------------------------------
        if listas_pct is not None and listas_pct < 50.0:
            rastro_regras.append(
                f"R07_ENGAJAMENTO_LISTAS [DISPARADA]: Entrega de listas em {listas_pct:.1f}% (< 50.0%) -> Indicador de baixa prática autônoma."
            )
            alertas.append(f"Baixa entrega de listas ({listas_pct:.1f}%)")
        elif listas_pct is not None:
            rastro_regras.append(
                f"R07_ENGAJAMENTO_LISTAS [REGULAR]: Entrega de listas em {listas_pct:.1f}% >= 50.0%."
            )

        if acessos_moodle is not None and acessos_moodle < 3:
            rastro_regras.append(
                f"R08_ENGAJAMENTO_AVA [DISPARADA]: Apenas {acessos_moodle} acessos semanais ao Moodle (< 3) -> Risco de evasão silenciosa."
            )
            alertas.append("Baixa frequência de acesso ao AVA/Moodle")

        # -----------------------------------------------------------------
        # REGRA 09: Triagem Diagnóstica de Pré-Requisitos
        # -----------------------------------------------------------------
        nota_base = diag_inicial.get("fatoracao_produtos_notaveis")
        if nota_base is not None and nota_base < 5.0:
            rastro_regras.append(
                f"R09_TRIAGEM_PRE_REQUISITOS [DISPARADA]: Nota {nota_base:.1f} (< 5.0) na avaliação diagnóstica de Álgebra -> Encaminhar para nivelamento."
            )
            alertas.append("Defasagem detectada na avaliação diagnóstica inicial")

        return {
            "agente": "Simbólico (Motor de Regras Regimentais)",
            "protocolo_referencia": "Regimento Geral UFAL - Assiduidade Mínima (75%) e Critérios de Avaliação",
            "rastro_regras_disparadas": rastro_regras,
            "resultado": {
                "status_regimental": status_regimental,
                "frequencia_percentual": freq,
                "media_parcial": media_parcial,
                "elegivel_prova_final": elegivel_prova_final,
                "nota_necessaria_final": nota_necessaria_final,
                "alertas_ativos": alertas
            },
            "veredito": self._veredito(status_regimental, nota_necessaria_final, p1, p2),
        }

    def _veredito(self, status: str, nota_final: Optional[float],
                  p1: Optional[float], p2: Optional[float]) -> Dict[str, Any]:
        """
        Traduz o status regimental para o formato comum de veredito (nível de risco).
        'definitivo' = a situação já está decidida pelo regimento (nenhuma probabilidade a muda).
        'dados_completos' = as duas ABs estão lançadas (as regras usam informação que a rede não modela).
        """
        dados_completos = p1 is not None and p2 is not None
        base = {"tipo": "exato", "dados_completos": dados_completos}
        if status in ("Reprovado por Frequência (RF)", "Reprovado por Média (RM)"):
            return {**base, "nivel_risco": "Alto", "definitivo": True,
                    "justificativa": f"{status}: reprovação já determinada pelo regimento."}
        if status == "Aprovado por Média (AP)":
            return {**base, "nivel_risco": "Baixo", "definitivo": True,
                    "justificativa": "Aprovado por média: situação já determinada pelo regimento."}
        if status == "Em Exame Final / Reavaliação":
            nivel = "Alto" if nota_final is not None and nota_final > self.media_aprovacao else "Moderado"
            return {**base, "nivel_risco": nivel, "definitivo": False,
                    "justificativa": f"Em prova final, precisando de {nota_final:.2f}."}
        if status == "Em Curso - Alerta Crítico de Rendimento":
            return {**base, "nivel_risco": "Alto", "definitivo": False,
                    "justificativa": "Nota parcial abaixo do limiar de segurança."}
        if status == "Em Curso - Regular":
            return {**base, "nivel_risco": "Baixo", "definitivo": False,
                    "justificativa": "Semestre em curso sem alerta de rendimento."}
        return {**base, "nivel_risco": "Indeterminado", "definitivo": False,
                "justificativa": f"Status '{status}': sem dados para enquadrar o rendimento."}


# Teste isolado do agente
if __name__ == "__main__":
    agente = AgenteSimbolico()
    aluno_exemplo = {
        "aluno_id": "CALC1-MOCK-01",
        "meta_dados": {
            "frequencia_percentual": 72.0,
            "listas_entregues_pct": 40.0,
            "acessos_moodle_semanais": 2
        },
        "diagnostico_inicial": {
            "fatoracao_produtos_notaveis": 3.0
        },
        "avaliacoes": {
            "P1_limites": 3.5,
            "P2_derivadas": None
        }
    }
    print(json.dumps(agente.avaliar_aluno(aluno_exemplo), indent=2, ensure_ascii=False))