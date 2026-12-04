# Resultados da base de casos (com_llm)

Gerado em 03/12/2026 22:37 por `avaliar_casos.py`. ✅ = igual ao gabarito, ❌ = diferente, ➖ = não avaliável neste modo.

## Conferência por caso

| Caso | Categoria | simb_status | simb_media | simb_final | simb_regras | prob_evidencias | prob_valor | neuro_lacunas | neuro_extracao | nivel_final | conflito_detectado | regra_resolucao |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F01 | facil | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  | ✅ | ✅ |  |
| F02 | facil | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  | ✅ | ✅ |  |
| F03 | facil | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  | ✅ | ✅ |  |
| F04 | facil | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  | ✅ | ✅ |  |
| A01 | ambiguo | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  | ❌ | ✅ |  |
| A02 | ambiguo | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |  |
| A03 | ambiguo | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| M01 | dados_faltantes | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  | ✅ | ✅ |  |
| M02 | dados_faltantes | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ |  |
| M03 | dados_faltantes | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  |
| C01 | conflito | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  | ✅ | ✅ | ✅ |
| C02 | conflito | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| C03 | conflito | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  | ✅ | ✅ | ✅ |
| C04 | conflito | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |  | ✅ | ✅ | ✅ |
| **Total** | | **14/14** | **14/14** | **14/14** | **14/14** | **14/14** | **14/14** | **14/14** | **4/5** | **12/14** | **14/14** | **5/5** |

## Decisão do sistema por caso

| Caso | Vereditos (simb / prob / neuro) | Conflito | Regra | Status final | Risco final | Risco esperado |
|---|---|---|---|---|---|---|
| F01 | Baixo / Baixo / Indeterminado | não | — | Aprovado por Média (AP) | Baixo | Baixo |
| F02 | Alto / Alto / Moderado | não | — | Reprovado por Frequência (RF) | Alto | Alto |
| F03 | Baixo / Baixo / Indeterminado | não | — | Em Curso - Regular | Baixo | Baixo |
| F04 | Alto / Alto / Moderado | não | — | Reprovado por Média (RM) | Alto | Alto |
| A01 | Baixo / Baixo / Indeterminado | não | — | Em Curso - Regular | Baixo | Moderado |
| A02 | Baixo / Baixo / Indeterminado | não | — | Em Curso - Regular | Baixo | Moderado |
| A03 | Baixo / Baixo / Moderado | sim | P6-RES regra 3 | Em Curso - Regular | Baixo | Baixo |
| M01 | Baixo / Baixo / Indeterminado | não | — | Em Curso - Regular | Baixo | Baixo |
| M02 | Indeterminado / Alto / Moderado | não | — | Dados Insuficientes para Enquadramento | Alto | Alto |
| M03 | Indeterminado / Indeterminado / Moderado | não | — | Dados Insuficientes para Enquadramento | Indeterminado | Indeterminado |
| C01 | Alto / Moderado / Indeterminado | sim | P6-RES regra 1 | Reprovado por Frequência (RF) | Alto | Alto |
| C02 | Baixo / Baixo / Moderado | sim | P6-RES regra 3 | Em Curso - Regular | Baixo | Baixo |
| C03 | Moderado / Baixo / Moderado | sim | P6-RES regra 2, P6-RES regra 3 | Em Exame Final / Reavaliação | Moderado | Moderado |
| C04 | Baixo / Moderado / Indeterminado | sim | P6-RES regra 2 | Em Curso - Regular | Moderado | Moderado |

## Divergências em relação ao gabarito

- **A01** `nivel_final`: obtido Baixo
- **A02** `nivel_final`: obtido Baixo
- **M02** `neuro_extracao`: obtido ['T1.1', 'T1.2', 'T1.3', 'T4.2'] via gemini-3.5-flash-lite

## Teste de ablação

Cada linha remove um agente e roda os mesmos casos. O parecer do Agente LLM não entra nas métricas numéricas.

| Configuração | Risco final correto | Conflitos detectados corretamente | Casos com lacunas apontadas | Casos com status regimental | Casos com parecer justificado | Casos que mudam o risco final |
|---|---|---|---|---|---|---|
| completo | 12/14 | 14/14 | 7 | 14 | 14 | — |
| sem_simbolico | 10/14 | 12/14 | 7 | 0 | 14 | C01, C03 |
| sem_probabilistico | 10/14 | 11/14 | 7 | 14 | 14 | M02, C04 |
| sem_neuro_simbolico | 12/14 | 12/14 | 0 | 14 | 14 | — |
| sem_llm | 12/14 | 14/14 | 7 | 14 | 0 | — |
