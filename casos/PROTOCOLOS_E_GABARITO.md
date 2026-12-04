# Base de casos: protocolos, gabarito e conferência

Os casos ficam em [`base_casos.json`](base_casos.json). São 14 alunos fictícios de Cálculo 1.

| Categoria | Casos | O que testam |
|---|---|---|
| Fáceis | F01, F02, F03, F04 | Situações em que todos os agentes concordam |
| Ambíguos | A01, A02, A03 | Valores no limiar, relato vago, dificuldade num tópico de base |
| Dados faltantes | M01, M02, M03 | Sem frequência, sem notas, só o relato |
| Conflito | C01, C02, C03, C04 | Agentes que discordam e qual resolução se espera (o A03 também tem conflito) |

## Como ler o gabarito

Cada caso tem dois níveis de gabarito:

- **Gabarito por agente** (`simbolico`, `probabilistico`, `neuro_simbolico`): o que cada agente **deve** produzir seguindo o próprio protocolo. Serve para conferir a implementação.
- **Gabarito consolidado**: a decisão que um especialista humano tomaria olhando tudo. Serve para avaliar o sistema como um todo e para descrever os conflitos e como devem ser resolvidos.

O campo `nivel_risco_final` do gabarito consolidado é comparado com a decisão do sistema. Faixas de risco usadas: **Baixo** abaixo de 30%, **Moderado** de 30% a 60%, **Alto** acima de 60%. O corte de 60% é o mesmo que o agente probabilístico já usa para recomendar intervenção urgente.

## Protocolos (fontes)

O texto das regras que o Agente LLM recebe está em [`protocolos/protocolos.md`](../protocolos/protocolos.md). A tabela abaixo diz de onde vem cada uma.

| ID | Protocolo | Onde está no código | Fonte | Situação |
|---|---|---|---|---|
| **P1-REG** | Frequência mínima de 75%. Média (AB1 + AB2) / 2 ≥ 7,0 aprova direto. Abaixo de 7,0, todo aluno com frequência regular vai para a final, e a nota necessária é **14 − (AB1 + AB2)**, o que falta para completar a média 7. Se a nota necessária passar de 10, o aluno está reprovado por média. Aluno reprovado por frequência perde a final | `agente_simbolico.py`, regras R01 a R06 | Regimento Geral / resolução de graduação da UFAL | Regra de notas confirmada pelo grupo. ⚠️ Falta anexar o artigo exato do documento da UFAL (não encontrei online) |
| **P2-ENG** | Entrega de listas abaixo de 50% e menos de 3 acessos semanais ao Moodle são alertas de engajamento. Nota abaixo de 5,0 na primeira AB gera alerta no meio do semestre | Regras R04, R07 e R08 | Critério definido pelo grupo | Não vem do regimento; deve ser declarado como heurística |
| **P3-DIAG** | Nota diagnóstica de álgebra abaixo de 5,0 leva a nivelamento (regras); abaixo de 6,0 conta como base insuficiente (rede Bayesiana) | Regra R09 e `MapearEvidencias` | Critério definido pelo grupo | ⚠️ Os dois agentes usam limiares diferentes para o mesmo dado (o caso A02 mostra isso) |
| **P4-ONT** | Ementa de Cálculo 1 e grafo de pré-requisitos; um tópico da Unidade 0 com dificuldade é uma lacuna-raiz | `CSV/ontologia_calculo1.csv`, `agente_neuro_simbolico.py` | Ementa: plano da disciplina no SIGAA (`PDF/`). Pré-requisitos e Unidade 0: definidos pelo grupo | Ementa com fonte oficial; dependências definidas pelo grupo |
| **P5-BAYES** | Estrutura da rede e tabelas de probabilidade | `agente_probabilistico.py` | Probabilidades escolhidas pelo grupo | Sem dados reais; deve ser declarado como limitação |
| **P6-RES** | Política de resolução de conflitos (abaixo) | `resolucao_conflitos.py` | Definida pelo grupo | Implementada |

### P6-RES: política de resolução de conflitos

1. **Restrição regimental vence probabilidade.** Se as regras dão um status definitivo (reprovado por frequência ou aprovado), ele prevalece sobre qualquer probabilidade. Caso C01.
2. **Status vem das regras, nível de risco vem da rede.** Quando o aluno ainda está em curso, o status é o das regras. Quando a rede ignora dados que as regras usam (como a P2 no caso C03), prevalecem as regras e a omissão é registrada como limitação. Casos C03 e C04.
3. **Lacunas de conteúdo se somam, não competem.** O diagnóstico neuro-simbólico não muda status nem risco; ele define onde intervir. Caso C02.

## Resultados

Os resultados atualizados ficam em [`resultados/`](../resultados/), gerados por `python avaliar_casos.py`. Veja o README para os comandos.

Ao rever o gabarito para a resolução de conflitos, o **A03** passou a ter conflito esperado (regra 3). Ele tem a mesma estrutura do C02: notas boas e uma lacuna de base ainda não avaliada.

## Conferência (3 de dezembro de 2026)

O gabarito foi conferido contra os agentes. A parte determinística (regras, rede Bayesiana e grafo com os tópicos estruturados) foi rodada nos 14 casos. A extração por LLM foi rodada nos 5 casos que têm relato, com o Gemini.

**Regras, rede Bayesiana e grafo:** os 14 casos batem com o gabarito em status, média, nota necessária na final, regras disparadas, evidências, probabilidade e lacunas. Três casos (M02, M03 e C02) só têm as lacunas vindas do relato, então essa parte depende da LLM.

**Erros encontrados na primeira conferência e já corrigidos:**

| Caso | Agente | Problema | Correção |
|---|---|---|---|
| M02 | Simbólico | Aluno com frequência e sem notas ficava `Indeterminado` | Sem nenhuma nota, o status passa a ser `Dados Insuficientes para Enquadramento`, com ou sem frequência |
| A03 | Neuro-simbólico | Tópico de base com dificuldade (T0.2) nunca virava lacuna, porque `nx.ancestors` não inclui o próprio nó | O próprio tópico entra na busca de lacunas quando é da Unidade 0 |

A regra de notas também foi alterada para a regra confirmada (P1-REG). Saiu o mínimo de 5,0 para ter direito à final e a menção à prova substitutiva. Entraram o cálculo da nota necessária e o status `Reprovado por Média (RM)`. O caso F04 testa esse último.

**Extração pela LLM** (rodada antes das correções acima, que não mudam a extração):

| Caso | Conceitos extraídos | Aceitos pelo gabarito | Resultado |
|---|---|---|---|
| A02 (relato vago) | nenhum | nenhum | ✅ Não inventou conceitos |
| A03 | T0.2 | T0.2, T2.4 | ✅ |
| M02 | T1.1, T1.2, T1.3, T4.2 | T1.1, T1.3, T4.2 | ⚠️ Extraiu T1.2 (limites laterais), que o relato não menciona. As lacunas finais não mudaram |
| M03 | T2.4 | T2.4 | ✅ Lacunas T0.1, T0.2, T0.3 como no gabarito |
| C02 | T2.5, T2.6 | T2.5, T2.6 | ✅ Lacunas T0.1, T0.3 como no gabarito |

**Observações sobre a LLM:** o modelo principal (`gemini-3.8-flash`) respondeu 503 e depois 429, porque a cota gratuita é de 20 requisições por dia. A partir daí as extrações foram feitas pelo modelo de reserva (`gemini-3.5-flash-lite`). Como o sistema não registra qual modelo respondeu, não dá para saber pela saída qual modelo produziu cada extração.
