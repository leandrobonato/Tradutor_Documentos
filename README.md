# 📄 Tradutor de Documentos

> **Traduza PDFs inteiros do inglês para o português (PT-BR) em segundos — mantendo sempre o texto original lado a lado.**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![PyPDF2](https://img.shields.io/badge/PyPDF2-3.0-red)
![googletrans](https://img.shields.io/badge/googletrans-4.0-green)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-lightgrey)

---

## 💡 O problema que este projeto resolve

Profissionais e empresas lidam diariamente com contratos, manuais, artigos e relatórios em inglês. Traduzir manualmente é lento e caro; copiar e colar trechos em tradutores online é trabalhoso e **perde a referência do texto original** — essencial para conferência em documentos técnicos e jurídicos.

O **Tradutor de Documentos** automatiza esse fluxo de ponta a ponta: recebe um PDF, lê **todas as páginas**, traduz para o português do Brasil e entrega um documento bilíngue em que cada página traduzida aparece ao lado da original.

## ✨ Funcionalidades

- 📖 **Leitura completa do PDF** — processa o documento inteiro, página a página
- 🌐 **Tradução EN → PT-BR** automática via Google Translate
- 🔁 **Texto original preservado** — saída bilíngue para conferência lado a lado
- 🧹 **Limpeza inteligente do texto** — remove quebras de linha artificiais e hifenização do PDF antes de traduzir, melhorando a qualidade
- 📦 **Divisão automática em blocos** — documentos longos são fatiados respeitando parágrafos e sentenças
- 🔄 **Retentativas com backoff** — resiliente a falhas momentâneas de rede
- 📊 **Progresso em tempo real** no terminal
- 🗂️ **Três formatos de saída**: Markdown bilíngue, `.txt` original e `.txt` traduzido

## 🎬 Demonstração

```console
$ python main.py contrato.pdf -o resultados/

📄 Lendo PDF: contrato.pdf
   2 página(s) encontrada(s).
🌐 Traduzindo (en → pt)...
   Página 1/2 traduzida.
   Página 2/2 traduzida.
✅ Tradução concluída! Arquivos gerados:
   • resultados\contrato_bilingue.md
   • resultados\contrato_original.txt
   • resultados\contrato_traduzido.txt
```

Trecho real da saída bilíngue (`contrato_bilingue.md`):

> ### 🇺🇸 Original
> Artificial intelligence is transforming the way companies operate...
>
> ### 🇧🇷 Tradução (PT-BR)
> A inteligência artificial está transformando a forma como as empresas operam...

## 🚀 Instalação

```bash
# 1. Clone o repositório
git clone https://github.com/<seu-usuario>/Tradutor_Documentos.git
cd Tradutor_Documentos

# 2. Crie e ative um ambiente virtual
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux / macOS

# 3. Instale as dependências
pip install -r requirements.txt
```

## 📌 Como usar

```bash
# Uso básico (saída no diretório ./saida)
python main.py documento.pdf

# Escolhendo o diretório de saída
python main.py documento.pdf -o resultados/

# Outros idiomas (ex.: espanhol → português)
python main.py documento.pdf --origem es --destino pt
```

| Opção | Descrição | Padrão |
|---|---|---|
| `pdf` | Caminho do arquivo PDF a traduzir | — |
| `-o, --saida` | Diretório dos arquivos gerados | `./saida` |
| `--origem` | Idioma de origem (ISO-639) | `en` |
| `--destino` | Idioma de destino (ISO-639) | `pt` |
| `--versao` | Exibe a versão | — |

## 🏗️ Arquitetura

```mermaid
flowchart LR
    A[📄 PDF em inglês] --> B[ExtratorPDF<br/>PyPDF2]
    B --> C[Limpeza do texto]
    C --> D[TradutorTexto<br/>googletrans]
    D --> E[GeradorDeSaida]
    E --> F[📑 Markdown bilíngue]
    E --> G[📃 TXT original]
    E --> H[📃 TXT traduzido]
```

O projeto segue **separação de responsabilidades** em três módulos independentes — extração, tradução e saída — o que facilita testes, manutenção e evolução (ex.: trocar o motor de tradução sem tocar no restante do código). Detalhes completos na [documentação técnica](docs/DOCUMENTACAO.md).

## 🛠️ Tecnologias

| Tecnologia | Papel |
|---|---|
| [Python 3.10+](https://www.python.org/) | Linguagem principal |
| [PyPDF2](https://pypi.org/project/PyPDF2/) | Extração de texto dos PDFs |
| [googletrans](https://pypi.org/project/googletrans/) | Tradução automática (Google Translate) |
| `asyncio` | Orquestração assíncrona das requisições de tradução |

## ⚠️ Limitações conhecidas

- **PDFs digitalizados (imagem)** não possuem texto extraível — exigiriam OCR (evolução planejada).
- A `googletrans` usa a API pública e gratuita do Google Translate; para volume comercial intenso, recomenda-se migrar para a API oficial do Google Cloud Translation (a arquitetura já permite a troca isolada do módulo `tradutor.py`).

## 🗺️ Roadmap

- [ ] OCR para PDFs digitalizados (Tesseract)
- [ ] Exportação em PDF bilíngue
- [ ] Interface gráfica (web) com upload de arquivos
- [ ] Suporte a DOCX e TXT como entrada

## 📚 Documentação

A documentação técnica completa — arquitetura, referência de módulos, fluxo de dados e guia de solução de problemas — está em [`docs/DOCUMENTACAO.md`](docs/DOCUMENTACAO.md).

## 📄 Licença

Distribuído sob a licença MIT. Sinta-se livre para usar, estudar e evoluir.

---

<p align="center">Desenvolvido com 🐍 por <b>Leandro Miozzo Bonato</b></p>
