# Sistema multiagente de diagnóstico em Cálculo 1

Projetão da disciplina de Inteligência Artificial (PPGI/UFAL).

O sistema avalia um aluno de Cálculo 1 (frequência, notas, engajamento, avaliação diagnóstica e relato em texto livre) com **quatro agentes de paradigmas diferentes**. Ele detecta e resolve conflitos entre eles e produz um parecer pedagógico justificado pelos protocolos.

## Arquitetura

```
dados do aluno ─┬─> Agente Simbólico (regras)            ─┐
                ├─> Agente Probabilístico (rede Bayesiana) ├─> Resolução de conflitos (P6-RES) ─> Agente LLM ─> parecer verificado
                └─> Agente Neuro-Simbólico (LLM + grafo)  ─┘
```

| Agente | Arquivo | Paradigma | Explica por meio de |
|---|---|---|---|
| Simbólico | `agente_simbolico.py` | Motor de regras (R01 a R09) | Rastro das regras disparadas |
| Probabilístico | `agente_probabilistico.py` | Rede Bayesiana (pgmpy) | Risco a priori e a posteriori, variáveis inferidas e impacto de cada evidência |
| Neuro-simbólico | `agente_neuro_simbolico.py` | A LLM extrai conceitos (IDs da ontologia); o grafo de pré-requisitos (NetworkX) valida os IDs e infere as lacunas-raiz | Caminho causal no grafo |
| LLM | `llm.py` (`AgenteLLM`) | Gemini | Parecer que cita os protocolos de `protocolos/protocolos.md`, com verificação automática |

Cada agente especialista devolve um **veredito** no mesmo formato (nível de risco Baixo, Moderado, Alto ou Indeterminado). `resolucao_conflitos.py` compara os vereditos, detecta conflitos e decide com as regras do protocolo P6-RES:

1. Situação regimental definitiva (RF, RM ou AP) prevalece sobre qualquer probabilidade.
2. Fora disso, o risco vem da rede Bayesiana, exceto quando as duas ABs já foram lançadas, porque a rede só modela a AB1.
3. Lacunas do neuro-simbólico não mudam o risco; elas definem onde intervir.

## Arquivos

| Caminho | Conteúdo |
|---|---|
| `llm.py` | Orquestrador, Agente LLM e demonstração de um caso |
| `resolucao_conflitos.py` | Vereditos, detecção e resolução de conflitos |
| `gemini_util.py` | Acesso ao Gemini: modelo de reserva, novas tentativas, cache e registro do modelo usado |
| `avaliar_casos.py` | Roda a base de casos, compara com o gabarito e faz a ablação |
| `casos/base_casos.json` | 14 casos sintéticos com gabarito |
| `casos/PROTOCOLOS_E_GABARITO.md` | Fonte de cada protocolo e como ler o gabarito |
| `protocolos/protocolos.md` | Texto das regras entregue ao Agente LLM |
| `CSV/ontologia_calculo1.csv` | Ementa e pré-requisitos (gerada por `gerar_ontologia.py`) |
| `main.py` | Extrai os tópicos da ementa do PDF do SIGAA para `CSV/assuntos_calculo1.csv` |
| `resultados/` | Saída de `avaliar_casos.py` |
| `cache_llm/respostas.json` | Respostas do Gemini já obtidas, reaproveitadas para economizar cota |

## Instalação

Testado com Python 3.13.

```powershell
pip install -r requirements.txt
```

Para usar o Gemini, defina a chave da API:

```powershell
setx GEMINI_API_KEY "sua-chave"
```

> Atenção: hoje o `llm.py` traz uma chave escrita no próprio código (`API_KEY_GEMINI`). Remova-a antes de publicar ou compartilhar o projeto.

Sem chave, o sistema funciona: a extração por LLM fica desligada e o parecer é montado a partir de um modelo de texto fixo.

## Como rodar

Demonstração de um caso (vereditos, conflito, decisão e parecer):

```powershell
python llm.py C01
```

Ablação num caso: desliga um ou mais agentes e compara com o sistema completo.

```powershell
python llm.py C01 --sem simbolico --sem-parecer
```

Os agentes que podem ser desligados são `simbolico`, `probabilistico`, `neuro_simbolico` e `llm`. A opção `--sem-parecer` evita gerar o parecer, então a execução não gasta cota.

Avaliação da base de casos e ablação:

```powershell
python avaliar_casos.py --ablacao
```

| Opção | Efeito |
|---|---|
| (nenhuma) | Sem LLM: determinístico, não gasta cota |
| `--llm` | Usa o Gemini na extração neuro (5 chamadas na primeira vez, depois vem do cache) |
| `--llm --parecer` | Também gera e verifica o parecer dos 14 casos (14 chamadas) |
| `--ablacao` | Roda de novo removendo um agente de cada vez |

Os resultados ficam em `resultados/avaliacao_sem_llm.md` e `resultados/avaliacao_com_llm.md`.

## Modelos de LLM e cota

- Modelo principal: `gemini-3.8-flash`. Modelo de reserva: `gemini-3.5-flash-lite`. Isso está em `gemini_util.py`.
- A cota gratuita do modelo principal é de 20 requisições por dia. Quando ela acaba, o sistema usa o modelo de reserva.
- Toda resposta registra qual modelo a produziu (`modelo_llm_utilizado` e `gerado_por`). As respostas ficam em `cache_llm/respostas.json`; apague esse arquivo para forçar novas chamadas.
