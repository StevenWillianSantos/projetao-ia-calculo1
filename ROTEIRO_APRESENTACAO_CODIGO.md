# Roteiro para apresentar o código

**Duração sugerida:** 20 a 25 minutos, mais as perguntas. Para encurtar, pule os blocos marcados como *(opcional)*.

**Como ler este roteiro:**
- **🗣️ Fale:** o que dizer, em palavras simples.
- **📍 No código:** arquivo e linha para abrir na tela. No VSCode, use `Ctrl+G` e digite o número da linha.
- **❓ Pergunta provável:** o que um professor de IA do mestrado deve perguntar ali, com a resposta.

Os números de linha valem para a versão atual dos arquivos. Se alguém editar o código, confira antes de apresentar.

---

## Parte 1. Visão geral (2 minutos)

**🗣️ Fale:**
> "O problema é a reprovação em Cálculo 1. Ela costuma misturar duas coisas: a situação do aluno no regimento (faltas e notas) e lacunas que ele traz do Ensino Médio. Para olhar o aluno por vários ângulos, criamos quatro agentes, cada um de um paradigma diferente de IA. Cada agente dá a sua opinião. Quando eles discordam, uma regra de resolução decide. No fim, um agente LLM explica a decisão para o professor, citando as regras que usamos."

**Mapa do sistema (mostre na tela ou no slide):**

```
              dados do aluno (casos/base_casos.json)
                            │
        ┌───────────────────┼────────────────────┐
        ▼                   ▼                    ▼
 Agente Simbólico   Agente Probabilístico   Agente Neuro-Simbólico
 (regras)           (rede Bayesiana)        (LLM + grafo de pré-requisitos)
        │                   │                    │
        └──── cada um devolve um "veredito" ─────┘
                            ▼
          Resolução de conflitos (resolucao_conflitos.py)
                            ▼
       Agente LLM: parecer citando os protocolos + verificação
```

**📍 No código:** o fluxo inteiro está escrito no topo de [llm.py, linhas 4 a 9](llm.py#L4).

| Arquivo | Papel |
|---|---|
| `agente_simbolico.py` | Agente de regras |
| `agente_probabilistico.py` | Agente de rede Bayesiana |
| `agente_neuro_simbolico.py` | Agente neuro-simbólico |
| `resolucao_conflitos.py` | Compara os vereditos e resolve os conflitos |
| `llm.py` | Orquestrador (o "maestro") e Agente LLM |
| `gemini_util.py` | Acesso ao Gemini: modelo de reserva, novas tentativas, cache |
| `protocolos/protocolos.md` | Texto das regras (protocolos P1 a P6) |
| `casos/base_casos.json` | 14 casos de teste com gabarito |
| `avaliar_casos.py` | Roda todos os casos e faz a ablação |

**❓ Pergunta provável: "Isso é mesmo um sistema multiagente, ou são só funções chamadas em sequência?"**
> "Cada agente tem o seu próprio conhecimento e a sua própria forma de raciocinar: regras, probabilidade ou grafo. Eles não leem o resultado uns dos outros; cada um dá um veredito independente, num formato comum. A coordenação é centralizada: um orquestrador recolhe os vereditos e um mecanismo de resolução decide os conflitos. É parecido com uma arquitetura de quadro-negro (*blackboard*). Uma limitação que assumimos: os agentes são reativos. Eles não negociam entre si nem tomam iniciativa."

---

## Parte 2. De onde vêm os dados (2 minutos)

**🗣️ Fale:**
> "Antes dos agentes, preparamos o conhecimento sobre a disciplina. A ementa oficial vem do PDF do SIGAA. A partir dela montamos uma ontologia: a lista de tópicos e quais tópicos dependem de quais."

**📍 No código:**
- [main.py, linhas 20 a 23](main.py#L20): lê o texto do PDF.
- [main.py, linha 26](main.py#L26): recorta só o trecho entre "Conteúdo:" e "Tipo de material".
- [main.py, linhas 38 a 53](main.py#L38): divide em unidades e tópicos.
- [gerar_ontologia.py, linhas 16 a 18](gerar_ontologia.py#L16): a **Unidade 0**, com a base do Ensino Médio (T0.1 Fatoração, T0.2 Trigonometria, T0.3 Funções).
- [gerar_ontologia.py, linha 34](gerar_ontologia.py#L34): exemplo de pré-requisito. A **Regra da Cadeia (T2.5)** depende de **T0.3** e **T2.3**.
- O resultado é o arquivo `CSV/ontologia_calculo1.csv`; a [linha 16 do CSV](CSV/ontologia_calculo1.csv#L16) mostra o mesmo T2.5.

**Um caso de teste:** abra [casos/base_casos.json, linhas 279 a 307](casos/base_casos.json#L279), o caso **C01**.
- Linhas 282 a 288: os dados do aluno (74% de frequência, notas 9,0 e 8,5).
- Linhas 289 a 305: o gabarito, ou seja, o que cada agente deveria responder e qual deveria ser a decisão final.

**❓ Pergunta provável: "Quem definiu os pré-requisitos? Isso é confiável?"**
> "A ementa (Unidades 1 a 4) é oficial, do SIGAA. A Unidade 0 e as ligações entre os tópicos foram definidas pelo grupo, e isso está declarado no protocolo P4-ONT. O código confere duas coisas: se todo pré-requisito existe e se o grafo não tem ciclos. Um especialista da área poderia validar as ligações; esse é um trabalho futuro."

---

## Parte 3. O orquestrador: como os agentes são chamados (2 minutos)

**🗣️ Fale:**
> "O orquestrador é quem chama cada agente, junta as respostas e pede a decisão. Ele também permite desligar qualquer agente, e é isso que usamos no teste de ablação."

**📍 No código:**
- [llm.py, linha 32](llm.py#L32): a lista dos quatro agentes.
- [llm.py, linhas 171 a 174](llm.py#L171): quais agentes estão ligados. Um nome errado gera erro.
- [llm.py, linha 178](llm.py#L178): o cliente do Gemini é criado **uma vez** e compartilhado pelos dois agentes que usam LLM.
- [llm.py, linhas 180 a 183](llm.py#L180): cria os quatro agentes.
- [llm.py, linhas 196 a 202](llm.py#L196): chama cada agente especialista. Se o agente estiver desligado, guarda `None`.
- [llm.py, linha 204](llm.py#L204): **a ligação central**: manda todos os diagnósticos para `resolver()`.
- [llm.py, linhas 207 a 210](llm.py#L207): pede o parecer ao Agente LLM.

---

## Parte 4. Agente Simbólico: as regras (3 minutos)

**🗣️ Fale:**
> "Este agente aplica as regras do regimento como um especialista humano faria: primeiro olha a frequência, depois as notas, depois o engajamento. A cada regra que dispara, ele escreve uma linha explicando o motivo. Essa lista é o **rastro de regras**, e é ela que explica a decisão."

**📍 No código:**
- [agente_simbolico.py, linhas 19 a 25](agente_simbolico.py#L19): os limites. Frequência mínima de 75%, média 7 e nota máxima 10. O alerta de 5,0 é critério do grupo.
- [agente_simbolico.py, linhas 50 a 69](agente_simbolico.py#L50): **R01 e R02**, a frequência. Abaixo de 75%: reprovado por frequência e sem direito à final (linhas 55 a 65).
- [agente_simbolico.py, linhas 74 a 90](agente_simbolico.py#L74): **R03**, a média das duas ABs.
- [agente_simbolico.py, linhas 95 a 98](agente_simbolico.py#L95): sem nenhuma nota, o status é "Dados Insuficientes".
- [agente_simbolico.py, linhas 99 a 114](agente_simbolico.py#L99): **R04**, o semestre em andamento. Mostra quanto o aluno precisa tirar na AB que falta.
- [agente_simbolico.py, linhas 115 a 120](agente_simbolico.py#L115): **R05**, aprovado com média 7 ou mais.
- [agente_simbolico.py, linhas 121 a 139](agente_simbolico.py#L121): **R06**, a prova final. A nota necessária é **14 − (AB1 + AB2)** (linha 123). Se passar de 10, o aluno está reprovado por média (linhas 132 a 139).
- [agente_simbolico.py, linhas 144 a 158](agente_simbolico.py#L144): **R07 e R08**, o engajamento (listas e Moodle).
- [agente_simbolico.py, linhas 163 a 168](agente_simbolico.py#L163): **R09**, a nota da avaliação diagnóstica.
- [agente_simbolico.py, linhas 185 a 211](agente_simbolico.py#L185): **o veredito**, que traduz o status para o formato comum. RF, RM e AP são **definitivos** (linhas 194 a 199).

**Exemplo no C01:** o rastro mostra *"R01 [DISPARADA]: Frequência 74.0% < 75.0% -> Reprovado por Frequência"*.

**❓ Pergunta provável: "Isso é um motor de regras ou só um monte de `if`?"**
> "As regras estão escritas como condições em uma ordem fixa. É encadeamento para frente com prioridade fixa: primeiro frequência, depois notas. Não usamos um motor genérico (como Rete, CLIPS ou Experta) porque são poucas regras e a ordem vem do próprio regimento: frequência é verificada antes de nota. O que faz disso um agente simbólico é o conhecimento explícito, a explicação pelo rastro e a decisão determinística. Com um motor genérico, as regras ficariam separadas do código; isso seria uma melhoria."

**❓ Pergunta provável: "Por que as regras vencem a probabilidade?"**
> "Porque o regimento é uma restrição dura. Um aluno com 74% de frequência está reprovado, e não existe 'probabilidade' nisso. Por isso o veredito dele é marcado como definitivo (linha 195)."

---

## Parte 5. Agente Probabilístico: a rede Bayesiana (4 minutos)

**🗣️ Fale:**
> "Este agente trabalha com incerteza. Ele não diz 'reprovado' ou 'aprovado'; diz qual a chance de o aluno reprovar, sabendo o que sabemos dele. E, quando falta um dado, ele não inventa: faz a conta considerando todas as possibilidades."

**📍 No código:**
- [agente_probabilistico.py, linhas 13 a 18](agente_probabilistico.py#L13): **a estrutura da rede** (o grafo).
  ```
  Base_Matematica ─┐
                   ├─> Desempenho_Limites ─┐
  Dedicacao_Estudo ┤                       ├─> Risco_Reprovacao
                   └───────────────────────┘
  ```
- [agente_probabilistico.py, linhas 24 a 55](agente_probabilistico.py#L24): **as tabelas de probabilidade (CPTs)**. Por exemplo, nas linhas 50 e 51: com desempenho fraco **e** pouca dedicação, o risco alto é de 95%.
- [agente_probabilistico.py, linha 59](agente_probabilistico.py#L59): `check_model()` confere se as tabelas estão coerentes (cada coluna soma 1).
- [agente_probabilistico.py, linha 62](agente_probabilistico.py#L62): **inferência exata** por eliminação de variáveis.
- [agente_probabilistico.py, linhas 64 a 94](agente_probabilistico.py#L64): transforma os dados do aluno em evidências 0 ou 1. **Dado ausente não vira evidência** (linhas 76, 87 e 91).
- [agente_probabilistico.py, linhas 108 a 133](agente_probabilistico.py#L108): **a explicação pelas probabilidades**:
  - risco **a priori**, sem saber nada do aluno: 42,7%;
  - risco **a posteriori**, com as evidências;
  - probabilidade das variáveis que não foram observadas (linhas 117 a 120);
  - **impacto de cada evidência**: quanto o risco muda se tirarmos aquela evidência (linhas 122 a 127).
- [agente_probabilistico.py, linhas 104 a 106](agente_probabilistico.py#L104): as faixas. Abaixo de 30% é Baixo, até 60% é Moderado, acima disso é Alto.

**Exemplo para mostrar (é um ótimo ponto técnico):**

| Caso | P1 conhecida? | Impacto da base matemática no risco |
|---|---|---|
| C01 | Sim (9,0) | **+0,0 ponto percentual** |
| M02 | Não (sem notas) | **+13,5 pontos percentuais** |

> "Quando já sabemos a nota de limites, a base matemática não muda mais nada no risco. Na rede, a base só influencia o risco *através* do desempenho. Se o desempenho já foi observado, ele 'bloqueia' esse caminho. Isso é a **d-separação**. Quando a nota falta (M02), a base volta a importar. Ou seja, a rede explica o próprio raciocínio."

**❓ Pergunta provável: "De onde vieram essas probabilidades?"**
> "Foram definidas pelo grupo, com base em conhecimento do domínio (*elicitação*), porque não temos dados reais. Isso está declarado no protocolo P5-BAYES e é a principal limitação deste agente. Com dados históricos do SIGAA, daria para aprender as tabelas por máxima verossimilhança ou estimação bayesiana; o pgmpy já faz isso."

**❓ Pergunta provável: "Por que inferência exata e não amostragem?"**
> "A rede tem só 4 variáveis binárias. A inferência exata é instantânea e dá o valor certo, sem erro de amostragem. Amostragem só compensaria numa rede muito maior."

**❓ Pergunta provável: "Por que transformar as notas em 0 ou 1? Não se perde informação?"**
> "Perde. É uma escolha consciente para manter as tabelas pequenas, e ela tem efeito: nos casos A01 e A02, o aluno está exatamente no limite e a rede o vê como 'bom'. Por isso esses dois casos aparecem como divergentes nos resultados. Uma melhoria seria usar três níveis ou variáveis contínuas."

**❓ Pergunta provável: "A rede usa a AB2?"**
> "Não, e o caso C03 mostra o efeito: o aluno foi mal na AB2, está na prova final, e a rede ainda diz risco baixo. O sistema trata isso na resolução de conflitos (regra 2), e isso aparece como limitação no relatório."

---

## Parte 6. Agente Neuro-Simbólico: LLM + grafo (4 minutos)

**🗣️ Fale:**
> "Este agente junta os dois mundos. A parte **neuro** é a LLM: ela lê o que o aluno escreveu em texto livre e transforma isso em códigos de tópicos da ementa. A parte **simbólica** é o grafo de pré-requisitos: ele confere se esses códigos existem e depois descobre, sozinho, qual base do Ensino Médio está faltando. A LLM nunca decide a lacuna; quem decide é o grafo."

**📍 No código, em três passos:**

**Passo 1. Montar o grafo** a partir do CSV:
- [agente_neuro_simbolico.py, linhas 40 a 49](agente_neuro_simbolico.py#L40): cada tópico vira um nó. Os da Unidade 0 são marcados como "Base_Ensino_Medio" (linha 48).
- [agente_neuro_simbolico.py, linhas 51 a 55](agente_neuro_simbolico.py#L51): cada pré-requisito vira uma seta. Se citar um tópico que não existe, dá erro (linhas 53 e 54).
- [agente_neuro_simbolico.py, linhas 57 e 58](agente_neuro_simbolico.py#L57): confere se o grafo não tem ciclos.

**Passo 2. Parte neuro: a LLM extrai fatos**
- [agente_neuro_simbolico.py, linhas 74 a 77](agente_neuro_simbolico.py#L74): a lista de tópicos permitidos é gerada **a partir do grafo**. A LLM só pode responder com esse vocabulário.
- [agente_neuro_simbolico.py, linhas 79 a 91](agente_neuro_simbolico.py#L79): o prompt. Pede a resposta só em JSON.
- [agente_neuro_simbolico.py, linhas 99 a 108](agente_neuro_simbolico.py#L99): lê o JSON. Se vier quebrado, descarta.
- [agente_neuro_simbolico.py, linhas 110 a 114](agente_neuro_simbolico.py#L110): **a guarda simbólica**: códigos que não existem na ontologia são descartados.

**Passo 3. Parte simbólica: o grafo infere a causa**
- [agente_neuro_simbolico.py, linha 130](agente_neuro_simbolico.py#L130): `nx.ancestors` busca **todos** os pré-requisitos, diretos e indiretos.
- [agente_neuro_simbolico.py, linhas 136 a 139](agente_neuro_simbolico.py#L136): fica só com os que são da base (Unidade 0). O próprio tópico também entra, se for da base (correção feita a partir do caso A03).
- [agente_neuro_simbolico.py, linhas 141 a 143](agente_neuro_simbolico.py#L141): guarda o caminho causal, para explicar.
- [agente_neuro_simbolico.py, linha 167](agente_neuro_simbolico.py#L167): junta os tópicos vindos do relato (LLM) com os tópicos informados nos dados.
- [agente_neuro_simbolico.py, linhas 180 a 195](agente_neuro_simbolico.py#L180): **o veredito**, que é do tipo "**mínimo**": "pelo menos Moderado" quando há lacuna. Ele não estima risco de reprovação; ele diz que existe um problema de base.

**Exemplo no C02:** o aluno escreve *"estou perdido na regra da cadeia e em derivação implícita"*. A LLM devolve `T2.5, T2.6`. O grafo descobre, sem a LLM, que as raízes são **T0.1 (Fatoração)** e **T0.3 (Funções)**.

**❓ Pergunta provável (a mais importante): "Por que isso é neuro-simbólico de verdade, e não 'chamar a LLM e depois um if'?"**
> "Por três motivos.
> 1. A saída da LLM é **restrita a um vocabulário simbólico**, os IDs da ontologia (linhas 74 a 77).
> 2. O lado simbólico **valida** o que a LLM disse e descarta o que não existe (linhas 110 a 114).
> 3. O lado simbólico **gera conhecimento novo** que a LLM não deu: as lacunas-raiz vêm de um fecho transitivo no grafo (linha 130). A LLM disse 'regra da cadeia'; quem concluiu 'falta composição de funções do Ensino Médio' foi o grafo.
>
> Na classificação de Kautz, é um sistema do tipo **Neuro → Simbólico**: a rede neural percebe e o sistema simbólico raciocina."

**❓ Pergunta provável: "E se a LLM errar?"**
> "Se ela inventar um código, ele é descartado. Se ela escolher um código que existe mas está errado, isso passa, e aconteceu no caso M02: ela incluiu T1.2 (limites laterais), que o aluno não mencionou. As lacunas finais não mudaram, porque T1.2 leva às mesmas raízes, mas está registrado como limitação."

---

## Parte 7. Como os agentes se conectam: veredito comum e resolução de conflitos (3 minutos)

**🗣️ Fale:**
> "Os três agentes respondem coisas diferentes: um dá um status, outro uma probabilidade, outro lacunas. Para comparar, cada um traduz a sua resposta para uma linguagem comum: o **veredito**, com nível de risco Baixo, Moderado ou Alto. Aí dá para ver quando discordam e decidir quem vale mais."

**📍 No código:**
- [resolucao_conflitos.py, linhas 4 a 9](resolucao_conflitos.py#L4): o formato do veredito.
  - `tipo: "exato"` significa "o risco é este" (regras e rede).
  - `tipo: "minimo"` significa "o risco é pelo menos este" (neuro-simbólico).
  - `definitivo` significa "o regimento já decidiu".
- [resolucao_conflitos.py, linhas 48 a 57](resolucao_conflitos.py#L48): **a decisão do nível de risco**:
  - Regra 1 (linhas 48 e 49): situação definitiva do regimento vence.
  - Regra 2 (linhas 50 e 51): se as duas ABs já foram lançadas, vale o agente de regras, porque a rede não vê a AB2.
  - Regra 2 (linhas 52 e 53): fora isso, vale a rede Bayesiana.
- [resolucao_conflitos.py, linhas 62 a 72](resolucao_conflitos.py#L62): **conflito de nível**: dois vereditos exatos diferentes.
- [resolucao_conflitos.py, linhas 74 a 84](resolucao_conflitos.py#L74): **conflito de lacuna**: o neuro-simbólico diz "pelo menos Moderado" e outro agente diz "Baixo". Resolve pela regra 3: o risco segue a decisão e a intervenção segue as lacunas.
- O texto das regras está em [protocolos/protocolos.md, linhas 32 a 35](protocolos/protocolos.md#L32).

**Os conflitos da base de casos:**

| Caso | Quem discorda | Regra que resolve |
|---|---|---|
| C01 | Regras (Alto, RF) × Rede (Moderado, 50%) | 1: o regimento vence |
| C03 | Regras (prova final) × Rede (Baixo, não vê a AB2) | 2: as duas ABs já foram lançadas |
| C04 | Regras (Regular) × Rede (Moderado, pouco engajamento) | 2: em curso, o risco vem da rede |
| C02, A03 | Neuro (lacuna) × Regras e Rede (Baixo) | 3: complementares |

**❓ Pergunta provável: "Por que uma hierarquia e não uma votação ou uma média ponderada?"**
> "Porque os agentes produzem tipos diferentes de conhecimento. Uma regra do regimento é uma **restrição dura**. A rede dá uma **crença**. O grafo dá uma **causa**. Fazer média entre 'reprovado com certeza' e '50% de chance' não faz sentido: 74% de frequência reprova de qualquer jeito. A hierarquia diz qual tipo de conhecimento manda em qual pergunta: o regimento manda no status, a probabilidade manda no risco futuro, o grafo manda em onde intervir. É uma resolução por **prioridade entre fontes de conhecimento**."

**❓ Pergunta provável: "E se a rede e as regras discordarem num caso que as regras não cobrem?"**
> "Aí vale a rede (linhas 52 e 53), porque é ela que sabe lidar com incerteza e dados faltantes. É o que acontece no C04 e no M02."

---

## Parte 8. Agente LLM: justificativa com base nos protocolos (3 minutos)

**🗣️ Fale:**
> "O último agente é a LLM. Ela **não decide nada**: a decisão já foi tomada. O papel dela é explicar a decisão em linguagem humana, citando as regras pelo código, como [P1-REG]. Depois, o próprio sistema confere o que ela escreveu."

**📍 No código:**
- [llm.py, linha 45](llm.py#L45): carrega o arquivo de protocolos.
- [llm.py, linha 46](llm.py#L46): lista os códigos de protocolo válidos (P1-REG, P2-ENG e outros).
- [llm.py, linhas 61 a 86](llm.py#L61): **o prompt**:
  - linhas 62 e 63: "justifique com base EXCLUSIVAMENTE nos protocolos; não invente";
  - linha 66: o texto inteiro dos protocolos;
  - linha 72: a decisão já tomada;
  - linhas 75 a 78: cite o protocolo entre colchetes, não contradiga a decisão, só cite tópicos que os agentes apontaram.
- [llm.py, linhas 89 a 119](llm.py#L89): **a verificação automática do parecer**:
  - linhas 92 a 97: precisa citar algum protocolo, e só protocolos que existem;
  - linhas 99 a 109: só pode citar tópicos que existem; avisa se citar um tópico que nenhum agente apontou;
  - linhas 111 a 113: precisa mencionar o nível de risco final;
  - linhas 115 e 116: se houve conflito, precisa citar a regra de resolução [P6-RES].
- [llm.py, linhas 122 a 137](llm.py#L122): **o plano B**: se o Gemini não responder, o sistema monta um parecer simples sem LLM.

**Acesso ao Gemini** ([gemini_util.py](gemini_util.py)):
- [linhas 25 e 26](gemini_util.py#L25): modelo principal `gemini-3.8-flash` e modelo de reserva `gemini-3.5-flash-lite`.
- [linhas 80 a 84](gemini_util.py#L80): **cache**: se o mesmo pedido já foi feito, usa a resposta guardada. Isso economiza cota e deixa os testes repetíveis.
- [linhas 90 a 113](gemini_util.py#L90): tenta 3 vezes em erro 503 (servidor ocupado). Em 429 (cota acabou), passa direto para o modelo de reserva.
- [linhas 96 a 101](gemini_util.py#L96): **registra qual modelo respondeu**, para a declaração de uso de LLM.

**❓ Pergunta provável: "Como vocês garantem que a LLM não alucina?"**
> "Não garantimos totalmente, e isso está declarado. Reduzimos o risco de três formas:
> 1. ela **não decide**, só explica;
> 2. recebe o texto das regras e é proibida de inventar;
> 3. a saída passa por verificações automáticas.
>
> Mas a verificação tem limite. No parecer do C01, a LLM sugeriu 'abono de faltas' e 'regime de dependência', que não estão nos protocolos, e a verificação não pegou. Esse exemplo está no relatório."

**❓ Pergunta provável: "Por que não pedem para a LLM decidir tudo?"**
> "Porque ela não é auditável nem determinística. A decisão sobre um aluno precisa ser explicável e repetível. As regras e a rede dão isso; a LLM, não. Por isso deixamos para a LLM o que ela faz melhor: entender texto livre (no agente neuro-simbólico) e escrever explicações."

**❓ Pergunta provável: "A resposta muda a cada execução?"**
> "Poderia mudar. O cache guarda a primeira resposta para cada pedido, então os testes e a demo são repetíveis. Para ver uma resposta nova, é só apagar o cache."

---

## Parte 9. Testes: base de casos, resultados e ablação (3 minutos)

**🗣️ Fale:**
> "Criamos 14 casos de alunos fictícios: fáceis, ambíguos, com dados faltantes e com conflito. Cada um tem um gabarito. Um script roda todos os casos, compara com o gabarito e depois repete tudo tirando um agente de cada vez."

**📍 No código:**
- [avaliar_casos.py, linhas 37 a 96](avaliar_casos.py#L37): compara cada resposta com o gabarito:
  - linhas 43 a 52: agente de regras;
  - linhas 54 a 60: rede Bayesiana;
  - linhas 62 a 75: neuro-simbólico e extração da LLM;
  - linhas 77 a 90: decisão final e conflitos.
- [avaliar_casos.py, linhas 179 a 204](avaliar_casos.py#L179): **a ablação**. Cria uma configuração sem cada agente (linhas 181 a 183) e conta o que mudou (linhas 194 a 200).

**Comandos para mostrar ao vivo** (não gastam cota, porque usam o cache):

```powershell
python avaliar_casos.py --llm --ablacao
```

```powershell
python llm.py C01 --sem simbolico --sem-parecer
```

**Resultados (com LLM):**

| Verificação | Acertos |
|---|---|
| Regras, rede Bayesiana e lacunas | 14/14 |
| Detecção de conflito | 14/14 |
| Regra de resolução esperada | 5/5 |
| Risco final | 12/14 (os erros são os casos ambíguos A01 e A02) |
| Extração pela LLM | 4/5 (T1.2 a mais no M02) |

**Ablação:**

| Sem... | O que acontece |
|---|---|
| Regras | Perde o status. No C01, o risco cai de Alto para Moderado |
| Rede Bayesiana | No M02 (sem notas), o risco vira Indeterminado; o C04 perde o alerta |
| Neuro-simbólico | O risco não muda, mas o sistema não sabe **onde** intervir (0 casos com lacunas) |
| Agente LLM | Os números não mudam, mas some a explicação para o professor |

**❓ Pergunta provável: "Vocês mesmos fizeram o gabarito. Isso não é avaliar a si mesmos?"**
> "É um risco real, e tomamos três cuidados:
> 1. o gabarito tem dois níveis: o que **cada agente** deveria dar, que confere o código, e o que **um especialista** decidiria, que confere o sistema;
> 2. mantivemos casos em que o sistema **erra** de propósito (A01 e A02), em vez de ajustar o gabarito para tudo passar;
> 3. a base encontrou dois erros reais no código, que foram corrigidos.
>
> Mesmo assim, são só 14 casos sintéticos. A validação de verdade precisaria de dados reais e de professores avaliando."

**❓ Pergunta provável: "Por que o neuro-simbólico não muda o risco na ablação? Então ele é inútil?"**
> "Não. Ele responde outra pergunta. Os outros dizem **se** o aluno corre risco; ele diz **por quê** e **onde agir**. Sem ele, o professor sabe que o aluno vai mal, mas não sabe que o problema é composição de funções do Ensino Médio. Ele também é o único que vê um problema antes de ele aparecer na nota (C02)."

---

## Parte 10. O que cada paradigma trouxe de único (1 minuto, para fechar)

**🗣️ Fale:**
> "Para responder à pergunta central do projeto:
> - **Regras** trouxeram **certeza e auditoria**: só elas sabem que uma situação já está decidida, e o rastro mostra o porquê.
> - **A rede Bayesiana** trouxe **raciocínio com informação incompleta**: estima o risco mesmo sem notas e mostra o peso de cada evidência.
> - **O neuro-simbólico** trouxe **a causa**: transforma texto livre em fatos verificáveis e encontra a lacuna de base antes que ela vire nota baixa.
> - **A LLM** trouxe **comunicação**: transforma tudo em um parecer que o professor entende, preso às regras citadas.
>
> A ablação mostra isso: tirar qualquer um deles faz o sistema perder algo que os outros não cobrem."

---

## Anexo A. Onde cada exigência do enunciado está no código

| Exigência | Onde mostrar |
|---|---|
| Agente de regras que explica pelo rastro | [agente_simbolico.py, linhas 50 a 168](agente_simbolico.py#L50) e o campo `rastro_regras_disparadas` (linha 173) |
| Rede Bayesiana que explica pelas probabilidades | [agente_probabilistico.py, linhas 108 a 133](agente_probabilistico.py#L108) |
| LLM que justifica com base nos protocolos | [llm.py, linhas 61 a 86](llm.py#L61) (prompt) e [protocolos/protocolos.md](protocolos/protocolos.md) |
| Neuro-simbólico que combina de fato os dois mundos | [agente_neuro_simbolico.py, linhas 74 a 77, 110 a 114 e 130 a 139](agente_neuro_simbolico.py#L74) |
| Cooperação e resolução de conflitos | [resolucao_conflitos.py, linhas 48 a 84](resolucao_conflitos.py#L48) |
| Base com pelo menos 10 casos, gabarito e 2 conflitos | [casos/base_casos.json](casos/base_casos.json): 14 casos, 5 com conflito |
| Fonte dos protocolos | [casos/PROTOCOLOS_E_GABARITO.md](casos/PROTOCOLOS_E_GABARITO.md) |
| Teste de ablação | [avaliar_casos.py, linhas 179 a 204](avaliar_casos.py#L179) e `python llm.py --sem ...` ([llm.py, linhas 267 a 285](llm.py#L267)) |
| Modelo usado e como as saídas são verificadas | [gemini_util.py, linhas 25, 26 e 96 a 101](gemini_util.py#L25); [llm.py, linhas 89 a 119](llm.py#L89) |
| Código executável com README | [README.md](README.md) e [requirements.txt](requirements.txt) |

## Anexo B. Outras perguntas que podem aparecer

**"Como o sistema trata dados faltantes?"**
> "Cada agente trata do seu jeito:
> - as regras registram `[DADO_AUSENTE]` no rastro e não inventam status ([agente_simbolico.py, linhas 50 a 54 e 96 a 98](agente_simbolico.py#L50));
> - a rede **marginaliza**, ou seja, soma sobre todas as possibilidades ([agente_probabilistico.py, linhas 76, 87 e 91](agente_probabilistico.py#L76));
> - o neuro-simbólico usa o que tiver: só o relato, só os tópicos, ou os dois.
>
> No caso M03, que tem só o relato, o único agente que contribui é o neuro-simbólico, e o sistema declara o risco como Indeterminado em vez de inventar."

**"Os limites de nota são iguais em todos os agentes?"**
> "Não, e isso é uma inconsistência que encontramos e documentamos. A avaliação diagnóstica usa 5,0 nas regras e 6,0 na rede. O caso A02 foi criado justamente para mostrar isso."

**"O sistema escala para uma turma inteira?"**
> "Sim: cada aluno é avaliado de forma independente, a rede é pequena e o grafo tem 29 nós. O gargalo é a LLM (cota e tempo de resposta), e o cache reduz esse custo."

**"Vocês usaram IA para fazer o projeto?"**
> **[GRUPO]** Responder conforme a declaração do relatório. Diga com clareza o que foi feito com IA (código, casos, texto) e como vocês revisaram.

**"O que fariam com mais tempo?"**
> "Aprender as probabilidades da rede com dados reais do SIGAA; colocar a AB2 na rede; usar mais de dois níveis nas variáveis; usar um motor de regras genérico; ter um especialista para validar a ontologia; e criar uma verificação mais forte para o parecer, que pegue ações que não estão nos protocolos."

## Anexo C. Antes de apresentar

- [ ] Rodar `python llm.py C01` e `python llm.py C02` uma vez, para as respostas ficarem no cache.
- [ ] Rodar `python avaliar_casos.py --llm --ablacao` e conferir se os números batem com este roteiro.
- [ ] Deixar o VSCode aberto com os arquivos dos agentes e a fonte grande, porque o professor vai ler o código na tela.
- [ ] Tirar a chave da API do `llm.py` se for compartilhar a tela com o código ou entregar os arquivos.
