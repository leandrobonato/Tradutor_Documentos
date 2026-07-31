# 📄 Tradutor de Documentos & Leitor de PDF com IA

> **Traduza PDFs inteiros do inglês para o português (PT-BR) e converse com qualquer PDF — mesmo com centenas de páginas — através de perguntas em linguagem natural.**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-0.3-1C3C3C)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-412991?logo=openai&logoColor=white)
![PyPDF2](https://img.shields.io/badge/PyPDF2-3.0-red)
![FAISS](https://img.shields.io/badge/FAISS-vector%20search-yellow)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-lightgrey)

---

## 💡 O problema que este projeto resolve

Profissionais e empresas lidam diariamente com contratos, manuais, artigos e relatórios extensos. Traduzir manualmente é lento; **ler e encontrar uma informação específica em um PDF de 300 páginas é ainda pior** — buscar por palavra-chave não entende contexto, e colar o documento inteiro em um chatbot de IA não é viável (estoura o limite de contexto e custa caro).

Este projeto entrega duas soluções complementares em uma única ferramenta de linha de comando:

1. **Tradução automática** de PDFs em inglês para PT-BR, com o texto original sempre preservado lado a lado.
2. **Leitor de PDF com IA** — um sistema de perguntas e respostas (RAG) que lê qualquer PDF automaticamente e responde perguntas sobre o conteúdo, **funcionando com documentos de centenas de páginas** sem estourar limites de tokens nem custo.

## ✨ Funcionalidades

### 🌐 Tradução de documentos
- Leitura completa do PDF, página a página
- Tradução EN → PT-BR automática
- Texto original sempre preservado (saída bilíngue)
- Divisão inteligente em blocos e retentativas com backoff

### 🤖 Leitor de PDF com IA
- 📖 **Lê qualquer PDF automaticamente** — basta apontar o caminho do arquivo
- ❓ **Responde perguntas sobre o conteúdo** em português, citando as páginas-fonte
- 📚 **Funciona com centenas de páginas** — usa busca vetorial (FAISS) para enviar ao modelo apenas os trechos relevantes de cada pergunta, não o documento inteiro
- 💾 **Índice reutilizável** — o PDF é processado uma vez; perguntas seguintes reaproveitam o índice salvo em disco, sem reprocessar nem pagar embeddings de novo
- 💬 **Modo interativo** — conversa contínua no terminal
- 🛡️ **Respostas fundamentadas** — o modelo é instruído a responder apenas com base no PDF, sinalizando quando a informação não está no documento (reduz alucinação)

## 🎬 Demonstração

### Traduzindo um documento

```console
$ python main.py traduzir contrato.pdf -o resultados/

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

### Perguntando sobre um relatório de 300 páginas

```console
$ python main.py perguntar relatorio_anual.pdf --indice indice_relatorio -p "Qual foi o crescimento de receita no terceiro trimestre?"

📄 Lendo e indexando PDF: relatorio_anual.pdf
   842 trecho(s) indexado(s) para busca.
💾 Índice salvo em: indice_relatorio (reutilizável em próximas execuções)

❓ Pergunta: Qual foi o crescimento de receita no terceiro trimestre?
💬 Resposta: De acordo com o documento, a receita cresceu 18% no terceiro
trimestre em relação ao mesmo período do ano anterior, impulsionada pela
expansão para novos mercados.
📎 Fonte(s): página(s) 46, 47
```

Na execução seguinte, o índice já existe e a resposta sai em segundos, sem reprocessar as 300 páginas:

```console
$ python main.py perguntar relatorio_anual.pdf --indice indice_relatorio --interativo

📂 Carregando índice existente: indice_relatorio

💬 Modo interativo — digite sua pergunta (ou 'sair' para encerrar).

> Quais são os principais riscos mencionados no relatório?
💬 Resposta: ...
📎 Fonte(s): página(s) 112, 130, 205
```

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

# 4. Configure sua chave da OpenAI (necessária apenas para o modo "perguntar")
setx OPENAI_API_KEY "sk-..."          # Windows (nova sessão do terminal)
export OPENAI_API_KEY="sk-..."        # Linux / macOS
```

## 📌 Como usar

### Traduzir um PDF

```bash
python main.py traduzir documento.pdf                      # saída em ./saida
python main.py traduzir documento.pdf -o resultados/
python main.py traduzir documento.pdf --origem es --destino pt
```

| Opção | Descrição | Padrão |
|---|---|---|
| `pdf` | Caminho do arquivo PDF a traduzir | — |
| `-o, --saida` | Diretório dos arquivos gerados | `./saida` |
| `--origem` | Idioma de origem (ISO-639) | `en` |
| `--destino` | Idioma de destino (ISO-639) | `pt` |

### Perguntar sobre um PDF

```bash
# Uma pergunta pontual
python main.py perguntar documento.pdf -p "Qual o objetivo deste contrato?"

# Modo conversa contínua
python main.py perguntar documento.pdf --interativo

# Salvando o índice para reaproveitar em execuções futuras (recomendado para PDFs grandes)
python main.py perguntar documento.pdf --indice indice_documento --interativo
```

| Opção | Descrição | Padrão |
|---|---|---|
| `pdf` | Caminho do arquivo PDF a analisar | — |
| `-p, --pergunta` | Pergunta única sobre o conteúdo | — |
| `--interativo` | Modo de perguntas contínuo no terminal | desligado |
| `--indice` | Diretório para salvar/reaproveitar o índice de embeddings | não persiste |
| `--modelo` | Modelo de chat da OpenAI | `gpt-4o-mini` |

## 🏗️ Arquitetura

```mermaid
flowchart TB
    subgraph Tradução
        A[📄 PDF em inglês] --> B[ExtratorPDF · PyPDF2]
        B --> C[Limpeza do texto]
        C --> D[TradutorTexto · googletrans]
        D --> E[GeradorDeSaida]
        E --> F[📑 Markdown bilíngue + TXT]
    end

    subgraph "Leitor de PDF com IA (RAG)"
        G[📄 Qualquer PDF] --> H[ExtratorPDF · PyPDF2]
        H --> I[Divisão em chunks<br/>LangChain TextSplitter]
        I --> J[Embeddings · OpenAI]
        J --> K[(Índice vetorial · FAISS)]
        L[❓ Pergunta do usuário] --> M[Busca por similaridade]
        K --> M
        M --> N[Trechos mais relevantes]
        N --> O[ChatOpenAI · gpt-4o-mini]
        O --> P[💬 Resposta com página-fonte]
    end
```

**Por que funciona com centenas de páginas:** em vez de enviar o PDF inteiro ao modelo de IA (o que estouraria o limite de contexto e custaria caro), o documento é dividido em milhares de pequenos trechos (*chunks*) e indexado uma única vez em um banco vetorial **FAISS**. A cada pergunta, apenas os poucos trechos mais relevantes — encontrados por similaridade semântica — são enviados ao modelo de chat. Esse padrão é conhecido como **RAG (Retrieval-Augmented Generation)**.

Detalhes completos de cada módulo estão na [documentação técnica](docs/DOCUMENTACAO.md).

## 🛠️ Tecnologias

| Tecnologia | Papel |
|---|---|
| [Python 3.10+](https://www.python.org/) | Linguagem principal |
| [PyPDF2](https://pypi.org/project/PyPDF2/) | Extração de texto dos PDFs |
| [googletrans](https://pypi.org/project/googletrans/) | Tradução automática (Google Translate) |
| [LangChain](https://www.langchain.com/) | Orquestração do pipeline de RAG (chunking, retrieval, prompt) |
| [OpenAI API](https://platform.openai.com/) | Embeddings (`text-embedding-3-small`) e chat (`gpt-4o-mini`) |
| [FAISS](https://github.com/facebookresearch/faiss) | Índice vetorial para busca por similaridade em memória |

## ⚠️ Limitações conhecidas

- **PDFs digitalizados (imagem)** não possuem texto extraível — exigiriam OCR (evolução planejada), em ambos os modos.
- O modo **perguntar** exige uma chave de API da OpenAI (`OPENAI_API_KEY`) e conexão com a internet; o uso da API é pago conforme a tabela de preços da OpenAI.
- A `googletrans` (modo traduzir) usa a interface pública e gratuita do Google Translate, sem SLA; para volume comercial intenso, recomenda-se migrar para a API oficial paga (a arquitetura já isola essa troca no módulo `tradutor.py`).

## 🗺️ Roadmap

- [ ] OCR para PDFs digitalizados (Tesseract)
- [ ] Exportação em PDF bilíngue
- [ ] Interface gráfica (web) com upload de arquivos
- [ ] Suporte a DOCX e TXT como entrada, também no leitor com IA
- [ ] Suporte a outros provedores de LLM (Anthropic, modelos locais) via LangChain

## 📚 Documentação

A documentação técnica completa — arquitetura, referência de módulos, fluxo de dados do RAG e guia de solução de problemas — está em [`docs/DOCUMENTACAO.md`](docs/DOCUMENTACAO.md).

## 📄 Licença

Distribuído sob a licença MIT. Sinta-se livre para usar, estudar e evoluir.

---

<p align="center">Desenvolvido com 🐍 por <b>Leandro Miozzo Bonato</b></p>
