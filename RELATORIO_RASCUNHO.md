# Rascunho do relatório: Sistema multiagente de diagnóstico em Cálculo 1

> Rascunho. Os trechos marcados com **[GRUPO]** precisam ser escritos ou confirmados por vocês. Os números vêm de `resultados/avaliacao_com_llm.md` (3 de dezembro de 2026); rode `python avaliar_casos.py --llm --ablacao` de novo antes de entregar.

## 1. Problema

A reprovação em Cálculo 1 costuma ter duas causas misturadas: situação regimental (frequência, notas) e lacunas de base do Ensino Médio. O sistema avalia cada aluno com quatro agentes de paradigmas diferentes e entrega ao docente uma decisão (status e nível de risco), os conflitos entre os agentes e como foram resolvidos, e um plano de intervenção justificado pelos protocolos.

**[GRUPO]** Contexto da disciplina e motivação.

## 2. Arquitetura e papel de cada agente

(Diagrama no README.)

**Agente Simbólico (motor de regras).** Aplica as regras R01 a R09 sobre frequência, médias, prova final, engajamento e diagnóstico de base, seguindo os protocolos P1-REG, P2-ENG e P3-DIAG. A explicação é o rastro de regras disparadas, com o motivo de cada uma. É o único agente que dá uma situação *definitiva* (RF, RM, AP).

**Agente Probabilístico (rede Bayesiana).** É um grafo `Base_Matematica, Dedicação → Desempenho_Limites → Risco_Reprovacao`, com inferência exata por eliminação de variáveis (protocolo P5-BAYES). Os dados ausentes não viram evidência e a rede os marginaliza. A explicação é dada pelas probabilidades: risco a priori e a posteriori, variáveis não observadas inferidas e o impacto de cada evidência (quanto o risco muda sem ela).

**Agente Neuro-Simbólico.** A parte neuro é a LLM, que lê o relato livre do aluno e extrai IDs de tópicos da ontologia. A parte simbólica é um grafo de pré-requisitos montado do CSV da ementa (P4-ONT). Ele (a) **valida** os IDs, descartando os que não existem, e (b) **infere** as lacunas-raiz percorrendo os antecessores até a Unidade 0. A LLM nunca decide as lacunas; ela só fornece fatos que o grafo confere e usa para inferir.

**Agente LLM.** Recebe o texto dos protocolos (`protocolos/protocolos.md`), os diagnósticos e a decisão do sistema, e escreve um parecer que *justifica* a decisão citando os protocolos por ID. A saída passa por uma verificação automática (seção 6).

## 3. Cooperação e resolução de conflitos

Cada agente especialista devolve um veredito no formato comum (`nivel_risco`, `tipo`, `definitivo`). O neuro-simbólico não estima risco de reprovação; o veredito dele é um *mínimo* ("pelo menos Moderado" quando há lacunas).

**Detecção.** Há conflito quando dois vereditos exatos discordam, ou quando um mínimo fica acima de um veredito exato.

**Resolução (P6-RES):**
1. Situação regimental definitiva prevalece sobre probabilidade (caso C01).
2. Fora disso, o risco vem da rede; mas, se as duas ABs já foram lançadas, prevalece o agente de regras, porque a rede não modela a AB2 (casos C03 e C04).
3. Lacunas não mudam o risco; elas definem a intervenção (casos A03 e C02).

**[GRUPO]** Discutir por que a hierarquia é essa e não um voto ou uma média.

## 4. Base de casos

São 14 casos sintéticos (`casos/base_casos.json`): 4 fáceis, 3 ambíguos, 3 com dados faltantes e 4 de conflito explícito (o A03 também tem conflito, somando 5). Cada caso tem gabarito por agente e consolidado, e cita os protocolos usados. As fontes de cada protocolo estão em `casos/PROTOCOLOS_E_GABARITO.md`.

**[GRUPO]** Anexar o artigo do regimento ou da resolução da UFAL que define frequência mínima e prova final (P1-REG).

## 5. Resultados nos casos de teste

Modo com LLM:

| Verificação | Acertos |
|---|---|
| Status, média, nota da final e regras disparadas (simbólico) | 14/14 |
| Evidências e probabilidade (Bayesiano) | 14/14 |
| Lacunas-raiz (neuro-simbólico) | 14/14 |
| Extração de conceitos pela LLM | 4/5 |
| Nível de risco final | 12/14 |
| Detecção de conflito | 14/14 |
| Regra de resolução esperada | 5/5 |

Divergências:
- **A01 e A02** (ambíguos): o sistema dá risco Baixo, o especialista daria Moderado. Os indicadores estão exatamente no limiar e a discretização binária da rede (0 ou 1) esconde essa proximidade. É uma limitação de modelagem, não um erro de código.
- **M02**: a LLM extraiu T1.2 (limites laterais), que o relato não menciona. As lacunas finais não mudaram, porque T1.2 leva às mesmas raízes.

Erros encontrados pela base e corrigidos durante o desenvolvimento: aluno sem notas ficava "Indeterminado" (M02); tópico de base com dificuldade não virava lacuna (A03).

### Teste de ablação

| Configuração | Risco final correto | Conflitos corretos | Casos com lacunas | Casos com status regimental | Casos com parecer | Casos que mudam o risco |
|---|---|---|---|---|---|---|
| Completo | 12/14 | 14/14 | 7 | 14 | 14 | — |
| Sem simbólico | 10/14 | 12/14 | 7 | 0 | 14 | C01, C03 |
| Sem probabilístico | 10/14 | 11/14 | 7 | 14 | 14 | M02, C04 |
| Sem neuro-simbólico | 12/14 | 12/14 | 0 | 14 | 14 | — |
| Sem LLM | 12/14 | 14/14 | 7 | 14 | 0 | — |

Leitura:
- **Sem o agente simbólico**, o sistema perde o status regimental. No C01 (RF com notas 9,0 e 8,5) o risco cai para Moderado. No C03 (aluno em prova final) cai para Baixo.
- **Sem a rede Bayesiana**, o sistema perde a estimativa para quem não tem nota (M02 vira Indeterminado) e o risco de engajamento (C04 vira Baixo).
- **Sem o neuro-simbólico**, o nível de risco não muda, mas o sistema não sabe *onde* intervir (0 casos com lacunas) e perde os conflitos de C02 e A03.
- **Sem o Agente LLM**, as métricas não mudam, mas não há justificativa em linguagem natural nem citação de protocolos para o docente.

## 6. O que cada paradigma trouxe de único

**[GRUPO]** Revisar e desenvolver.

- **Regras:** certeza e auditabilidade. É o único agente que sabe que uma situação já está decidida. O rastro mostra exatamente qual regra levou à decisão.
- **Rede Bayesiana:** raciocínio com dados incompletos. Estima risco sem notas (M02) e mostra o peso de cada evidência. Por exemplo, com a AB1 observada, a base matemática tem impacto zero no risco, porque na rede ela só influencia o risco através do desempenho.
- **Neuro-simbólico:** transforma texto livre em fatos verificáveis e encontra a *causa* (lacuna de base), não só o risco. É o único que aponta problemas que as notas ainda não mostram (C02, A03).
- **LLM:** comunicação. Transforma a decisão e o rastro em um parecer legível, ancorado em protocolos citados.

## 7. Declaração de uso de LLM

### No sistema
- **Modelos:** `gemini-3.8-flash` (principal) e `gemini-3.5-flash-lite` (reserva, usado quando o principal responde 503 ou 429). O modelo que produziu cada resposta fica registrado.
- **Para quê:** (1) extrair IDs de tópicos do relato do aluno; (2) escrever o parecer justificado.
- **Como as saídas são verificadas:**
  - Extração: IDs que não existem na ontologia são descartados; a inferência de lacunas é feita pelo grafo, não pela LLM.
  - Parecer: verificação automática exige que (a) cite ao menos um protocolo, (b) só cite protocolos que existem, (c) só cite tópicos da ontologia e avise sobre tópicos que nenhum agente apontou, (d) mencione o nível de risco final e (e) cite o P6-RES quando houver conflito.
  - A LLM não toma nenhuma decisão: status e risco vêm dos agentes e da regra P6-RES.

### No desenvolvimento
**[GRUPO]** Descrever o que vocês fizeram com IA e como revisaram. Para referência, numa sessão com o Claude Code (Anthropic), o assistente:
- corrigiu caminhos fixos, o tratamento de dados ausentes na rede e a passagem da chave para o agente neuro;
- montou o grafo a partir do CSV;
- criou a base de 14 casos e o gabarito, revisados pelo grupo, que forneceu a regra da prova final;
- implementou vereditos, resolução de conflitos, Agente LLM com verificação, cache do Gemini e script de avaliação e ablação;
- escreveu README e este rascunho.

### Limitações observadas
- **Extração a mais:** no M02 a LLM incluiu T1.2, que o relato não menciona. É barrado só quando o ID não existe; um ID válido mas indevido passa.
- **Ações fora dos protocolos:** no parecer do C01, a LLM sugeriu "abono de faltas" e "regime de dependência", que não constam dos protocolos. A verificação automática não detecta esse tipo de acréscimo.
- **Indisponibilidade:** o modelo principal respondeu 503 (sobrecarga) e 429 (cota de 20 requisições por dia) durante os testes. Tratado com novas tentativas, modelo de reserva e cache.
- **Variação entre execuções:** o cache torna os testes reproduzíveis, mas uma nova chamada pode extrair conceitos diferentes.

## 8. Limitações do sistema e trabalhos futuros
- As probabilidades da rede foram definidas pelo grupo, sem dados reais.
- A rede não tem nó para a AB2 (o conflito do C03 mostra isso).
- A discretização binária esconde casos no limiar (A01, A02).
- Os limiares de base diferem entre agentes (5,0 nas regras e 6,0 na rede).
- A ontologia tem só 3 tópicos de base; quase todo tópico leva a T0.1 e T0.3.

---

## Roteiro da demo (10 minutos)

| Tempo | O que mostrar | Comando ou arquivo |
|---|---|---|
| 0:00–1:30 | Problema e arquitetura (4 agentes + resolução) | README, diagrama |
| 1:30–3:00 | Base de casos e gabarito; abrir o C01 | `casos/base_casos.json` |
| 3:00–6:30 | **Caso completo com conflito:** C01 (74% de frequência, notas 9,0 e 8,5). Mostrar o rastro de regras (RF), a rede (50%, com o impacto da dedicação), o conflito detectado, a regra 1 decidindo e o parecer citando [P1-REG] e [P6-RES], aprovado na verificação | `python llm.py C01` |
| 6:30–7:30 | Segundo tipo de conflito: C02 (notas boas, lacuna em T0.3 vinda do relato) | `python llm.py C02` |
| 7:30–9:00 | **Ablação.** (1) Desligar o agente de regras no C01: o status some, o risco cai de Alto para Moderado e o conflito desaparece. (2) Desligar o neuro-simbólico no C02: o risco não muda, mas somem as lacunas T0.1 e T0.3 e o conflito. (3) Tabela com os 14 casos | `python llm.py C01 --sem simbolico --sem-parecer`<br>`python llm.py C02 --sem neuro_simbolico --sem-parecer`<br>`python avaliar_casos.py --llm --ablacao` |
| 9:00–10:00 | O que cada paradigma trouxe e limitações | Seções 6 e 7 |

Dica: rode `python llm.py C01` e `python llm.py C02` uma vez antes da apresentação. As respostas ficam no cache, e a demo não depende da cota nem da disponibilidade do Gemini.
