import os
import pandas as pd
from pathlib import Path

# 1. Configuração do caminho de saída (relativo à pasta deste script)
BASE_DIR = Path(__file__).resolve().parent
csv_folder = BASE_DIR / "CSV"
output_path = os.path.join(csv_folder, "ontologia_calculo1.csv")

os.makedirs(csv_folder, exist_ok=True)

# 2. Definição da Ontologia Completa (Tópicos da ementa + Pré-requisitos)
# Nota: Pré-requisitos múltiplos são separados por ponto e vírgula (;)
ontologia_dados = [
    # Módulo 0: Pré-requisitos de Base (Matemática Básica)
    {"unidade": "Unidade 0", "id_assunto": "T0.1", "assunto": "Fatoração e Produtos Notáveis", "pre_requisitos": ""},
    {"unidade": "Unidade 0", "id_assunto": "T0.2", "assunto": "Trigonometria e Círculo Trigonométrico", "pre_requisitos": ""},
    {"unidade": "Unidade 0", "id_assunto": "T0.3", "assunto": "Conceito de Função e Composição de Funções", "pre_requisitos": ""},
    
    # Unidade 1: Limites e Continuidade
    {"unidade": "Unidade 1", "id_assunto": "T1.1", "assunto": "O limite de uma função", "pre_requisitos": "T0.3"},
    {"unidade": "Unidade 1", "id_assunto": "T1.2", "assunto": "Limites laterais e limites infinitos", "pre_requisitos": "T1.1"},
    {"unidade": "Unidade 1", "id_assunto": "T1.3", "assunto": "Cálculo usando as propriedades dos limites", "pre_requisitos": "T0.1;T1.1"},
    {"unidade": "Unidade 1", "id_assunto": "T1.4", "assunto": "Função maior inteiro e Teorema do Confronto", "pre_requisitos": "T1.1"},
    {"unidade": "Unidade 1", "id_assunto": "T1.5", "assunto": "Continuidade", "pre_requisitos": "T1.2;T1.3"},
    {"unidade": "Unidade 1", "id_assunto": "T1.6", "assunto": "Teorema do Valor Intermediário, Limites no infinito e Assíntotas horizontais", "pre_requisitos": "T1.5"},
    {"unidade": "Unidade 1", "id_assunto": "T1.7", "assunto": "Derivadas e taxas de variação", "pre_requisitos": "T1.3;T1.5"},

    # Unidade 2: A Derivada e Regras de Derivação
    {"unidade": "Unidade 2", "id_assunto": "T2.1", "assunto": "A derivada como uma função", "pre_requisitos": "T1.7"},
    {"unidade": "Unidade 2", "id_assunto": "T2.2", "assunto": "Derivadas de funções polinomiais e exponenciais", "pre_requisitos": "T2.1"},
    {"unidade": "Unidade 2", "id_assunto": "T2.3", "assunto": "As regras do produto e quociente", "pre_requisitos": "T2.2"},
    {"unidade": "Unidade 2", "id_assunto": "T2.4", "assunto": "Derivadas das funções trigonométricas", "pre_requisitos": "T0.2;T2.2"},
    {"unidade": "Unidade 2", "id_assunto": "T2.5", "assunto": "Regra da Cadeia", "pre_requisitos": "T0.3;T2.3"},
    {"unidade": "Unidade 2", "id_assunto": "T2.6", "assunto": "Derivação implícita", "pre_requisitos": "T2.5"},
    {"unidade": "Unidade 2", "id_assunto": "T2.7", "assunto": "Derivadas das funções trigonométricas inversas", "pre_requisitos": "T2.4;T2.6"},

    # Unidade 3: Aplicações de Derivadas e Teoremas
    {"unidade": "Unidade 3", "id_assunto": "T3.1", "assunto": "Derivada das funções logarítmicas", "pre_requisitos": "T2.5"},
    {"unidade": "Unidade 3", "id_assunto": "T3.2", "assunto": "Derivação logarítmica e o número e como limite", "pre_requisitos": "T3.1"},
    {"unidade": "Unidade 3", "id_assunto": "T3.3", "assunto": "Taxas relacionadas", "pre_requisitos": "T2.5;T2.6"},
    {"unidade": "Unidade 3", "id_assunto": "T3.4", "assunto": "Aproximações lineares e diferenciais", "pre_requisitos": "T2.1"},
    {"unidade": "Unidade 3", "id_assunto": "T3.5", "assunto": "Funções hiperbólicas", "pre_requisitos": "T2.2"},
    {"unidade": "Unidade 3", "id_assunto": "T3.6", "assunto": "Valores Máximos e Mínimos", "pre_requisitos": "T2.1;T1.6"},
    {"unidade": "Unidade 3", "id_assunto": "T3.7", "assunto": "Teorema de Rolle e Teorema do Valor Médio", "pre_requisitos": "T1.5;T3.6"},

    # Unidade 4: Análise de Gráficos, Otimização e Primitivas
    {"unidade": "Unidade 4", "id_assunto": "T4.1", "assunto": "Como as derivadas afetam a forma dos gráficos", "pre_requisitos": "T3.6;T3.7"},
    {"unidade": "Unidade 4", "id_assunto": "T4.2", "assunto": "Formas indeterminadas e Regra de L'Hôpital", "pre_requisitos": "T1.3;T2.1"},
    {"unidade": "Unidade 4", "id_assunto": "T4.3", "assunto": "Resumo do Esboço de Curvas", "pre_requisitos": "T1.6;T4.1"},
    {"unidade": "Unidade 4", "id_assunto": "T4.4", "assunto": "Problemas de otimização", "pre_requisitos": "T3.6;T4.1"},
    {"unidade": "Unidade 4", "id_assunto": "T4.5", "assunto": "Primitivas (Antiderivadas)", "pre_requisitos": "T2.2;T2.5"}
]

# 3. Exportação para CSV
df_ontologia = pd.DataFrame(ontologia_dados)
df_ontologia.to_csv(output_path, index=False, encoding='utf-8-sig')

print(f"✅ Ontologia gerada com sucesso em: {output_path}")
print("\nExemplo das primeiras linhas:")
print(df_ontologia.head(10).to_string(index=False))