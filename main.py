#Colocando importes
import os
import re
import pandas as pd
from pathlib import Path
from pypdf import PdfReader

#caminhos (relativos à pasta deste script, funcionam em qualquer máquina)
BASE_DIR = Path(__file__).resolve().parent
pdf_folder = BASE_DIR / "PDF"
csv_folder = BASE_DIR / "CSV"

#Nome do arquivo de entrada do PDF
pdf_filename = "Sistema Integrado de Gestão de Atividades Acadêmicas-CA1.pdf"
pdf_path = os.path.join(pdf_folder, pdf_filename)
csv_path = os.path.join(csv_folder, "assuntos_calculo1.csv")

os.makedirs(csv_folder, exist_ok=True)

reader = PdfReader(pdf_path)
texto_completo = ""
for page in reader.pages:
    texto_completo += page.extract_text() + "\n"

#isolando o que queremos
match = re.search(r"Conteúdo:(.*?)Tipo de material", texto_completo, re.DOTALL)
if match:
    conteudo_raw = match.group(1).strip()
else:
    conteudo_raw = texto_completo.split("Conteúdo:")[-1].split("Tipo de material")[0].strip()

#Seguementando o conteúdo
unidades = re.split(r'(\d+\.)', conteudo_raw)

dados = []
unidade_atual = "Unidade 1"

for item in unidades:
    item = item.strip()
    if not item:
        continue
    
    if re.match(r'^\d+\.$', item):
        unidade_atual = f"Unidade {item.replace('.', '')}"
    else:
        topicos = [t.strip() for t in item.split(';') if t.strip()]
        for idx, topico in enumerate(topicos, start=1):
            topico_limpo = " ".join(topico.split())
            dados.append({
                "unidade": unidade_atual,
                "id_assunto": f"{unidade_atual.replace('Unidade ', 'T')}.{idx}",
                "assunto": topico_limpo
            })

#Salvando CSV
df = pd.DataFrame(dados)
df.to_csv(csv_path, index=False, encoding='utf-8-sig')