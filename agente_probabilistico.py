import json
from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination

class AgenteProbabilistico:
    """
    Agente especialista em raciocínio sob incerteza utilizando
    Redes Bayesianas para calcular o risco probabilístico de reprovação.
    """
    def __init__(self):
        # 1. Definição da Estrutura do Grafo (DAG) usando DiscreteBayesianNetwork
        self.modelo = DiscreteBayesianNetwork([
            ('Base_Matematica', 'Desempenho_Limites'),
            ('Dedicao_Estudo', 'Desempenho_Limites'),
            ('Desempenho_Limites', 'Risco_Reprovacao'),
            ('Dedicao_Estudo', 'Risco_Reprovacao')
        ])

        # 2. Definição das CPTs (Tabelas de Probabilidade Condicional)
        # Estados: 0 = Baixo/Insuficiente, 1 = Bom/Suficiente

        # CPT 1: Prior da Base Matemática
        cpd_base = TabularCPD(
            variable='Base_Matematica', variable_card=2,
            values=[[0.4], [0.6]]
        )

        # CPT 2: Prior da Dedicação aos Estudos
        cpd_dedicao = TabularCPD(
            variable='Dedicao_Estudo', variable_card=2,
            values=[[0.3], [0.7]]
        )

        # CPT 3: Desempenho em Limites dado (Base_Matematica, Dedicao_Estudo)
        cpd_limites = TabularCPD(
            variable='Desempenho_Limites', variable_card=2,
            values=[
                [0.90, 0.60, 0.40, 0.10],  # Prob. de desempenho Insuficiente (0)
                [0.10, 0.40, 0.60, 0.90]   # Prob. de desempenho Suficiente (1)
            ],
            evidence=['Base_Matematica', 'Dedicao_Estudo'],
            evidence_card=[2, 2]
        )

        # CPT 4: Risco de Reprovação dado (Desempenho_Limites, Dedicao_Estudo)
        cpd_risco = TabularCPD(
            variable='Risco_Reprovacao', variable_card=2,
            values=[
                [0.05, 0.30, 0.50, 0.90],  # Prob. de Risco Baixo (0)
                [0.95, 0.70, 0.50, 0.10]   # Prob. de Risco Alto (1)
            ],
            evidence=['Desempenho_Limites', 'Dedicao_Estudo'],
            evidence_card=[2, 2]
        )

        # Associa as CPTs ao modelo
        self.modelo.add_cpds(cpd_base, cpd_dedicao, cpd_limites, cpd_risco)
        assert self.modelo.check_model(), "Estrutura do Modelo Bayesiano Inválida!"

        # Mecanismo de Inferência Exata
        self.inferencia = VariableElimination(self.modelo)

    def MapearEvidencias(self, dados_aluno: dict) -> dict:
        """
        Converte os dados do aluno em evidências discretas (0 ou 1) para a rede.
        Dado ausente => variável fica sem evidência e a rede a marginaliza
        usando as probabilidades a priori (em vez de inventar um valor padrão).
        """
        evidencias = {}
        meta = dados_aluno.get("meta_dados") or {}
        diag = dados_aluno.get("diagnostico_inicial") or {}
        aval = dados_aluno.get("avaliacoes") or {}

        nota_base = diag.get("fatoracao_produtos_notaveis")
        if nota_base is not None:
            evidencias['Base_Matematica'] = 1 if nota_base >= 6.0 else 0

        # Dedicação: usa os sinais disponíveis; todos precisam estar adequados
        freq = meta.get("frequencia_percentual")
        listas = meta.get("listas_entregues_pct")
        sinais = []
        if freq is not None:
            sinais.append(freq >= 75.0)
        if listas is not None:
            sinais.append(listas >= 50.0)
        if sinais:
            evidencias['Dedicao_Estudo'] = 1 if all(sinais) else 0

        p1 = aval.get("P1_limites")
        if p1 is not None:
            evidencias['Desempenho_Limites'] = 1 if p1 >= 5.0 else 0

        return evidencias

    VARIAVEIS_EVIDENCIA = ("Base_Matematica", "Dedicao_Estudo", "Desempenho_Limites")
    NOMES_ESTADO = {0: "Insuficiente/Baixa", 1: "Suficiente/Boa"}

    def _prob_risco(self, evidencias: dict) -> float:
        """P(Risco_Reprovacao = Alto | evidências), em %."""
        r = self.inferencia.query(variables=['Risco_Reprovacao'], evidence=evidencias or None)
        return float(r.values[1]) * 100.0

    @staticmethod
    def faixa(prob_pct: float) -> str:
        return "Baixo" if prob_pct < 30.0 else ("Moderado" if prob_pct <= 60.0 else "Alto")

    def explicar(self, evidencias: dict) -> dict:
        """
        Explicação pelas probabilidades:
        - risco a priori (sem nenhuma evidência) x risco a posteriori;
        - probabilidade inferida para cada variável NÃO observada;
        - impacto de cada evidência: quanto o risco muda se ela for retirada.
        """
        risco_post = self._prob_risco(evidencias)
        nao_observadas = {}
        for var in self.VARIAVEIS_EVIDENCIA:
            if var not in evidencias:
                r = self.inferencia.query(variables=[var], evidence=evidencias or None)
                nao_observadas[var] = f"P({var} = Suficiente/Boa) = {float(r.values[1]) * 100:.1f}%"
        impacto = {}
        for var in evidencias:
            sem_ela = {k: v for k, v in evidencias.items() if k != var}
            delta = risco_post - self._prob_risco(sem_ela)
            impacto[f"{var} = {self.NOMES_ESTADO[evidencias[var]]}"] = (
                f"{delta:+.1f} pontos percentuais no risco"
            )
        return {
            "risco_a_priori_pct": round(self._prob_risco({}), 2),
            "risco_a_posteriori_pct": round(risco_post, 2),
            "variaveis_inferidas": nao_observadas,
            "impacto_de_cada_evidencia": impacto,
        }

    def avaliar_aluno(self, dados_aluno: dict) -> dict:
        evidencias = self.MapearEvidencias(dados_aluno)
        prob_risco_alto = self._prob_risco(evidencias)

        evidencias_texto = [f"Evidência {k}: {self.NOMES_ESTADO[v]}" for k, v in evidencias.items()]

        if not evidencias:
            veredito = {"nivel_risco": "Indeterminado", "tipo": "exato", "definitivo": False,
                        "justificativa": f"Sem evidências: só a probabilidade a priori ({prob_risco_alto:.1f}%)."}
        else:
            veredito = {"nivel_risco": self.faixa(prob_risco_alto), "tipo": "exato", "definitivo": False,
                        "justificativa": f"P(risco alto | {len(evidencias)} evidência(s)) = {prob_risco_alto:.1f}%."}

        return {
            "agente_id": "agente_probabilistico_bayesiano",
            "status_execucao": "sucesso",
            "resultado": {
                "probabilidade_risco_reprovacao_pct": round(prob_risco_alto, 2),
                "nivel_incerteza": (
                    "Baixo" if len(evidencias) >= 3 else
                    "Moderado" if len(evidencias) >= 1 else
                    "Alto (sem evidências, apenas priors)"
                )
            },
            "evidencias_utilizadas": evidencias_texto,
            "explicacao_probabilistica": self.explicar(evidencias),
            "recomendacao_tecnica": (
                "Intervenção pedagógica urgente recomendada." if prob_risco_alto > 60.0 else
                "Desempenho probabilístico dentro da margem de segurança."
            ),
            "veredito": veredito,
        }


# =====================================================================
# BLOCO DE TESTE
# =====================================================================
if __name__ == "__main__":
    aluno_teste = {
        "aluno_id": "CALC1-MOCK-01",
        "meta_dados": {
            "frequencia_percentual": 80.0,
            "listas_entregues_pct": 40.0
        },
        "diagnostico_inicial": {
            "fatoracao_produtos_notaveis": 3.0
        },
        "avaliacoes": {
            "P1_limites": 3.5,
            "P2_derivadas": None
        }
    }

    agente = AgenteProbabilistico()
    resposta = agente.avaliar_aluno(aluno_teste)

    print(json.dumps(resposta, indent=2, ensure_ascii=False))