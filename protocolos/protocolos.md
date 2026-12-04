# Protocolos do sistema (texto entregue ao agente LLM)

Cada protocolo tem um ID. O parecer deve citar o ID entre colchetes, por exemplo [P1-REG], sempre que usar a regra.

## [P1-REG] Regras regimentais de frequência e notas
- Frequência mínima obrigatória: 75%. Abaixo disso o aluno é Reprovado por Frequência (RF) e perde o direito à prova final.
- Duas avaliações bimestrais: AB1 (P1, limites) e AB2 (P2, derivadas). Média = (AB1 + AB2) / 2.
- Média maior ou igual a 7,0 com frequência regular: Aprovado por Média (AP).
- Média abaixo de 7,0 com frequência regular: prova final. A nota necessária na final é o que falta para a soma das ABs chegar a 14: 14 − (AB1 + AB2).
- Se a nota necessária passar de 10,0, a aprovação é impossível: Reprovado por Média (RM).
- Fonte: regimento / normas de graduação da UFAL (regra confirmada pelo grupo; artigo a anexar).

## [P2-ENG] Critérios de engajamento (definidos pelo grupo)
- Entrega de listas abaixo de 50%: indicador de baixa prática autônoma.
- Menos de 3 acessos semanais ao Moodle: risco de evasão silenciosa.
- Primeira AB abaixo de 5,0 com a outra AB pendente: alerta de rendimento no meio do semestre.

## [P3-DIAG] Avaliação diagnóstica de base (definida pelo grupo)
- Nota abaixo de 5,0 na avaliação diagnóstica de álgebra (fatoração e produtos notáveis): encaminhar para nivelamento.
- A rede Bayesiana considera a base suficiente a partir de 6,0.

## [P4-ONT] Ementa e pré-requisitos de Cálculo 1
- Ementa oficial do plano da disciplina no SIGAA (Unidades 1 a 4).
- Unidade 0 (base do Ensino Médio, definida pelo grupo): T0.1 Fatoração e Produtos Notáveis; T0.2 Trigonometria; T0.3 Conceito de Função e Composição de Funções.
- Cada tópico tem pré-requisitos; uma dificuldade num tópico aponta para os tópicos da Unidade 0 de que ele depende (lacunas-raiz). Um tópico da Unidade 0 com dificuldade é ele mesmo uma lacuna-raiz.

## [P5-BAYES] Rede Bayesiana de risco (probabilidades definidas pelo grupo)
- Base matemática e dedicação influenciam o desempenho em limites (AB1); desempenho e dedicação influenciam o risco de reprovação.
- A rede não modela a AB2.
- Faixas: Baixo < 30%; Moderado de 30% a 60%; Alto > 60%.

## [P6-RES] Resolução de conflitos entre os agentes
- Regra 1: situação regimental definitiva (RF, RM ou AP) prevalece sobre qualquer probabilidade.
- Regra 2: fora disso, o status vem das regras e o nível de risco vem da rede Bayesiana; mas, se as duas ABs já foram lançadas, prevalece o agente de regras, porque a rede não modela a AB2.
- Regra 3: lacunas apontadas pelo agente neuro-simbólico não mudam o nível de risco; elas definem onde intervir.
