# django-nfe-system

Sistema em Django para automatizar o lançamento de Notas Fiscais eletrônicas (NF-e) para canteiros de obras, a partir do XML oficial da NF-e.

O objetivo é substituir o lançamento manual de notas por encarregados de pátio, reduzindo erros e tempo de digitação, utilizando a chave de acesso da NF-e e a leitura estruturada do XML.

> **Status:** MVP em desenvolvimento — já existe parsing de XML NF-e 4.0 e gravação em banco de dados. Próximo passo é integrar com a API do MeuDANFE e expor uma interface web para os encarregados.

---

## 🔧 Contexto do problema

Em canteiros de obras, a maior parte das notas fiscais chega em formato **escaneado**, e não como PDF original. Isso dificulta bastante o uso de OCR para extrair dados com precisão.

Além disso:

- Cada canteiro possui um encarregado responsável por lançar as NFs manualmente.
- Os lançamentos são feitos nota a nota, com digitação de fornecedor, valores, peso, descrição etc.
- Isso gera:
  - risco de erro de digitação  
  - atraso no lançamento  
  - falta de padronização entre canteiros  

A solução proposta é:

1. Utilizar a **chave de acesso (44 dígitos)** como ponto de entrada.
2. Obter o **XML oficial da NF-e** (via API externa, ex.: MeuDANFE).
3. Processar esse XML em um backend Django.
4. Salvar os dados estruturados em banco de dados, prontos para relatórios, planilhas e integrações futuras.

---

## ✅ Funcionalidades implementadas

### Modelagem de dados

O projeto possui dois modelos principais:

- `Canteiro`
  - Identifica cada canteiro de obras (ex.: `L101`, `L102`, `OURO BRANCO`).
  - Campos:
    - `nome` (único)

- `NotaFiscal`
  - Representa uma NF-e associada a um canteiro.
  - Campos principais:
    - `canteiro` (ForeignKey para `Cantequeiro`)
    - `chave_acesso`
    - `numero`, `serie`
    - `data_emissao`, `data_saida`
    - `nome_fornecedor`, `nome_fantasia_fornecedor`, `cnpj_fornecedor`
    - `nome_destinatario`, `cnpj_destinatario`
    - `descricao_item`, `quantidade`, `valor_unitario`, `valor_total_item`
    - `valor_total_nf`
    - `peso_liquido`
    - `endereco_entrega`
    - timestamps (`criado_em`, `atualizado_em`)

### Parser de XML NF-e 4.0

Função responsável por transformar o XML em uma instância de `NotaFiscal`:

```python
criar_nf_a_partir_do_xml(xml_str: str, chave_acesso: str, nome_canteiro: str) -> NotaFiscal
```

Ela realiza:

1. Tratamento de lixo antes da primeira tag (ex.: texto mostrado pelo navegador).
2. Parsing completo usando `ElementTree` com namespace correto.
3. Extração de:
   - dados de emissão e saída
   - fornecedor
   - destinatário
   - item principal
   - totais
   - peso líquido
   - endereço de entrega (via `infCpl`)
4. Criação/atualização da NF no banco.

---

## 🧱 Stack utilizada

- Python 3.13  
- Django  
- SQLite  
- xml.etree.ElementTree  
- Requests (para integração futura)

---

## 📂 Estrutura do projeto

```text
django-nfe-system/
├─ nf_canteiros/
├─ nfs/
│  ├─ models.py
│  ├─ utils.py
│  ├─ views.py
├─ exemplo.xml
├─ manage.py
└─ README.md
```

---

## 🚀 Como rodar

```bash
git clone https://github.com/SEU-USUARIO/django-nfe-system.git
cd django-nfe-system
python -m venv venv
venv/Scripts/activate
pip install django requests
python manage.py migrate
```

---

## 🧪 Teste rápido

```python
from pathlib import Path
from nfs.utils import criar_nf_a_partir_do_xml
xml_str = Path("exemplo.xml").read_text()
nf = criar_nf_a_partir_do_xml(xml_str, "CHAVE", "L102")
print(nf.numero, nf.nome_fantasia_fornecedor, nf.valor_total_nf)
```

---

## 🛣️ Próximos passos

- Endpoint REST  
- Interface web simples  
- Integração com API MeuDANFE  
- Exportação para Excel  
