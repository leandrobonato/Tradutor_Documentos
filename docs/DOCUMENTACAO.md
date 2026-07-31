# Documentação Técnica — Tradutor de Documentos & Leitor de PDF com IA

Versão 2.0.0 · Última atualização: julho/2026

Este documento descreve a arquitetura, os módulos, o fluxo de dados e as decisões de projeto da aplicação. Para instalação e uso básico, consulte o [README](../README.md).

---

## 1. Visão geral

A aplicação é uma ferramenta de linha de comando em Python com **dois pipelines independentes**, que compartilham o mesmo módulo de extração de PDF:

1. **Tradução** (`traduzir`) — lê o PDF inteiro com PyPDF2, traduz do inglês para PT-BR com `googletrans` e grava a saída sempre preservando o texto original.
2. **Leitor de PDF com IA** (`perguntar`) — lê qualquer PDF (inclusive com centenas de páginas), indexa o conteúdo com embeddings da OpenAI em um banco vetorial FAISS via LangChain, e responde perguntas em linguagem natural usando apenas os trechos relevantes do documento (RAG).

### Estrutura do projeto

```
Tradutor_Documentos/
├── main.py                     # Ponto de entrada (python main.py <comando> ...)
├── requirements.txt             # Dependências fixadas
├── README.md                    # Apresentação do projeto (portfólio)
├── docs/
│   └── DOCUMENTACAO.md          # Este documento
└── tradutor_documentos/         # Pacote principal
    ├── __init__.py               # Exports públicos e versão
    ├── extrator.py                # Extração e limpeza do texto do PDF (compartilhado)
    ├── tradutor.py                 # Tradução com divisão em blocos e retentativas
    ├── saida.py                     # Geração dos arquivos de resultado da tradução
    ├── leitor_ia.py                   # Indexação (RAG) e perguntas e respostas com IA
    └── cli.py                          # Interface de linha de comando (subcomandos)
```

## 2. Arquitetura e fluxo de dados

### 2.1 Pipeline de tradução

```
PDF ──► ExtratorPDF ──► list[PaginaExtraida] ──► TradutorTexto ──► list[PaginaTraduzida] ──► GeradorDeSaida ──► arquivos
```

Documentado em detalhe na seção 3 (módulos `extrator.py`, `tradutor.py`, `saida.py`), sem alterações na versão 2.0.

### 2.2 Pipeline do leitor de PDF com IA (RAG)

```
                     ┌─────────────── indexação (uma vez por PDF) ───────────────┐
PDF ──► ExtratorPDF ──► list[PaginaExtraida] ──► Document (LangChain) ──► RecursiveCharacterTextSplitter
                                                                                   │
                                                                                   ▼
                                                                     chunks (~1000 caracteres, overlap 150)
                                                                                   │
                                                                                   ▼
                                                              OpenAIEmbeddings (text-embedding-3-small)
                                                                                   │
                                                                                   ▼
                                                                      índice vetorial FAISS (em memória
                                                                       ou persistido em disco)
                     └────────────────────────────────────────────────────────────┘

                     ┌────────────────── pergunta (a cada consulta) ─────────────┐
pergunta ──► embedding da pergunta ──► busca por similaridade no FAISS (top-k)
                                                     │
                                                     ▼
                                        chunks mais relevantes (k=4 por padrão)
                                                     │
                                                     ▼
                              create_stuff_documents_chain + ChatOpenAI (gpt-4o-mini)
                                                     │
                                                     ▼
                                     resposta em PT-BR + páginas-fonte (metadados)
                     └─────────────────────────────────────────────────────────────┘
```

**Por que escala para centenas de páginas:** o custo e a latência de uma consulta a um LLM crescem com o tamanho do prompt. Enviar um documento de 300 páginas inteiro a cada pergunta seria inviável (estouraria o limite de contexto do modelo e o custo por chamada). O padrão **RAG (Retrieval-Augmented Generation)** resolve isso separando duas fases:

- **Indexação** (custosa, mas feita uma única vez por documento): todo o texto é convertido em vetores numéricos (embeddings) e armazenado em um índice de busca por similaridade.
- **Consulta** (rápida e barata, repetida a cada pergunta): apenas os poucos trechos mais relevantes para aquela pergunta específica — tipicamente 4 trechos de ~1000 caracteres — são recuperados e enviados ao modelo de chat.

Isso mantém o tamanho do prompt praticamente constante independentemente do tamanho do PDF.

## 3. Referência dos módulos

### 3.1 `extrator.py` (compartilhado pelos dois pipelines)

**`PaginaExtraida`** — dataclass com `numero` (1-indexado) e `texto`. A propriedade `vazia` indica páginas sem texto extraível.

**`ExtratorPDF(caminho_pdf)`**
- Valida existência e extensão do arquivo no construtor (lança `ErroDeExtracao`).
- `extrair() -> list[PaginaExtraida]` — abre o PDF com `PyPDF2.PdfReader`, tenta desbloquear PDFs criptografados com senha vazia e extrai o texto de cada página com `extract_text()`.
- `_limpar()` — remove hifenização de quebra de linha e normaliza quebras de linha artificiais do layout do PDF, preservando parágrafos reais. Melhora tanto a qualidade da tradução quanto a qualidade dos chunks enviados para embedding.

### 3.2 `tradutor.py`

Sem alterações estruturais na v2.0 — ver seção 3.2 da documentação anterior (traduzido em blocos de até 4.000 caracteres, 3 retentativas com backoff exponencial, compatibilidade com googletrans 3.x/4.x via `inspect.isawaitable`).

### 3.3 `saida.py`

Sem alterações — gera `_bilingue.md`, `_original.txt` e `_traduzido.txt` a partir das páginas traduzidas.

### 3.4 `leitor_ia.py` *(novo na v2.0)*

**Constantes**
- `TAMANHO_CHUNK = 1000` / `SOBREPOSICAO_CHUNK = 150` — tamanho e sobreposição (em caracteres) de cada trecho indexado. A sobreposição evita perder contexto de frases cortadas na fronteira entre dois chunks.
- `PROMPT_RESPOSTA` — template de prompt que instrui o modelo a responder **somente com base no contexto fornecido** e em português, reduzindo alucinação.

**`RespostaIA`** — dataclass com `pergunta`, `resposta` e `paginas_fonte` (lista das páginas do PDF de onde vieram os trechos usados), permitindo ao usuário verificar a resposta na fonte original.

**`ErroDeLeituraIA`** — exceção para falhas de extração, geração de embeddings ou consulta ao modelo de chat.

**`LeitorPDFComIA`**

| Parâmetro do construtor | Papel | Padrão |
|---|---|---|
| `chave_api_openai` | Chave da API OpenAI (ou lida de `OPENAI_API_KEY`) | `None` |
| `modelo_chat` | Modelo de chat para gerar respostas | `gpt-4o-mini` |
| `modelo_embeddings` | Modelo para vetorizar os chunks | `text-embedding-3-small` |
| `num_trechos_relevantes` | Quantos chunks recuperar por pergunta (k do retriever) | `4` |

| Método | Papel |
|---|---|
| `carregar_pdf(caminho)` | Extrai o texto (via `ExtratorPDF`), divide em chunks com `RecursiveCharacterTextSplitter` e constrói o índice `FAISS.from_documents`. Retorna o número de chunks indexados. |
| `persistir(diretorio)` | Salva o índice FAISS em disco (`save_local`) para reaproveitar sem reprocessar o PDF nem pagar embeddings novamente. |
| `carregar_indice(diretorio)` | Recarrega um índice salvo anteriormente (`load_local`). |
| `perguntar(pergunta)` | Recupera os `k` chunks mais relevantes (busca por similaridade) e monta uma cadeia RAG (`create_retrieval_chain` + `create_stuff_documents_chain`) para gerar a resposta com o modelo de chat. Retorna `RespostaIA`. |

**Divisão em chunks** — usa `RecursiveCharacterTextSplitter` do LangChain com separadores em ordem de preferência (`\n\n`, `\n`, `. `, ` `, `""`), o que tenta cortar em limites de parágrafo/frase antes de cortar no meio de uma palavra.

**Metadados de página** — cada `Document` do LangChain carrega `metadata={"pagina": N}` desde a extração; esse metadado sobrevive à divisão em chunks e é usado para reportar as páginas-fonte de cada resposta.

**Segurança do `load_local`** — `allow_dangerous_deserialization=True` é necessário porque o FAISS usa `pickle` internamente. Isso é seguro **apenas para índices que você mesmo gerou**; nunca carregue um índice de origem desconhecida ou não confiável.

### 3.5 `cli.py`

A partir da v2.0, a CLI usa **subcomandos** (`argparse` subparsers):

```bash
python main.py traduzir <pdf> [-o SAIDA] [--origem EN] [--destino PT]
python main.py perguntar <pdf> [-p PERGUNTA] [--interativo] [--indice DIR] [--modelo MODELO]
```

**Subcomando `perguntar`:**
- Verifica a presença de `OPENAI_API_KEY` no ambiente antes de qualquer processamento (falha rápida, código de saída `3`).
- Se `--indice` aponta para um diretório existente, carrega o índice salvo em vez de reprocessar o PDF.
- Se `--indice` é informado mas o diretório não existe, processa o PDF e o salva ali para reuso futuro.
- `--interativo` abre um laço de leitura contínua no terminal (`> `), até o usuário digitar `sair`/`exit`/`quit` ou interromper com Ctrl+C.
- Sem `--interativo`, exige `-p/--pergunta`.

Códigos de saída:

| Código | Significado |
|---|---|
| `0` | Sucesso |
| `1` | Erro de leitura/indexação do PDF |
| `2` | Erro na tradução (rede/API) **ou** na consulta à IA |
| `3` | `OPENAI_API_KEY` não configurada |
| `4` | Nenhuma pergunta fornecida e `--interativo` não usado |

## 4. Uso programático (como biblioteca)

### Tradução

```python
from tradutor_documentos import ExtratorPDF, TradutorTexto, GeradorDeSaida

paginas = ExtratorPDF("relatorio.pdf").extrair()
traduzidas = TradutorTexto().traduzir_paginas(paginas)
arquivos = GeradorDeSaida("saida", nome_base="relatorio").gerar_todos(traduzidas)
```

### Perguntas e respostas com IA

```python
from tradutor_documentos import LeitorPDFComIA

leitor = LeitorPDFComIA()  # usa OPENAI_API_KEY do ambiente
leitor.carregar_pdf("relatorio_anual.pdf")   # processa e indexa (uma vez)
leitor.persistir("indice_relatorio")          # opcional: reaproveitar depois

resposta = leitor.perguntar("Qual foi o crescimento de receita no Q3?")
print(resposta.resposta)
print(resposta.paginas_fonte)  # ex.: [46, 47]

# Em uma execução futura, sem reprocessar o PDF:
leitor2 = LeitorPDFComIA()
leitor2.carregar_indice("indice_relatorio")
leitor2.perguntar("Quais são os principais riscos mencionados?")
```

## 5. Decisões de projeto

| Decisão | Justificativa |
|---|---|
| RAG (recuperação + geração) em vez de enviar o PDF inteiro ao modelo | Único jeito de escalar para centenas de páginas sem estourar o limite de contexto nem o custo por chamada |
| FAISS em vez de um banco vetorial externo (Pinecone, Weaviate etc.) | Roda localmente, sem infraestrutura adicional, e é rápido o suficiente para índices de até dezenas de milhares de chunks |
| Persistência opcional do índice (`--indice`) | PDFs grandes podem levar minutos para indexar (custo de embeddings); salvar o índice evita repetir esse custo a cada pergunta |
| Prompt restringe a resposta ao contexto fornecido | Reduz alucinação — o modelo é instruído a dizer quando a informação não está no documento, em vez de inventar |
| `k=4` trechos por padrão | Equilíbrio entre contexto suficiente para responder e tamanho de prompt controlado; ajustável via `num_trechos_relevantes` |
| Pipeline de tradução e leitor de IA compartilham `ExtratorPDF` | Evita duplicar a lógica de extração/limpeza de PDF entre os dois modos |
| CLI com subcomandos (`traduzir` / `perguntar`) | Mantém os dois modos de uso claramente separados, com opções específicas para cada um |

## 6. Limitações e solução de problemas

| Sintoma | Causa provável | Solução |
|---|---|---|
| "Nenhuma página contém texto extraível" | PDF digitalizado (imagens) | Aplicar OCR antes (ex.: Tesseract) — fora do escopo atual, em ambos os modos |
| "O PDF está protegido por senha" | Criptografia com senha de abertura | Remover a senha com a ferramenta de origem |
| `OPENAI_API_KEY não definida` | Variável de ambiente ausente | Configurar a chave antes de usar o comando `perguntar` (ver README) |
| `ErroDeLeituraIA: Falha ao gerar embeddings via OpenAI` | Chave inválida, sem créditos, ou sem internet | Verificar a chave e o saldo da conta OpenAI |
| Respostas genéricas ou "não encontrado no documento" | A pergunta não corresponde semanticamente a nenhum trecho indexado, ou `k` é baixo demais para o assunto | Reformular a pergunta com termos mais próximos do documento; aumentar `num_trechos_relevantes` |
| Indexação lenta em PDFs muito grandes | Custo de gerar embeddings de milhares de chunks via API | Usar `--indice` para persistir e nunca reprocessar o mesmo PDF duas vezes |
| `ErroDeTraducao` recorrente (modo traduzir) | Sem internet, ou bloqueio temporário da API pública do Google Translate | Verificar conexão; aguardar alguns minutos; reduzir volume |

> **Nota sobre custos:** o modo `perguntar` consome créditos da API da OpenAI (embeddings na indexação + tokens de chat em cada pergunta). Para um PDF de 300 páginas, a indexação gera tipicamente algumas centenas de chunks — um custo único e baixo com `text-embedding-3-small`. Cada pergunta subsequente consome apenas os poucos tokens dos trechos recuperados, não o documento inteiro.

## 7. Ambiente e dependências

- **Python:** 3.10 ou superior (testado com 3.13)
- **Dependências diretas:** `PyPDF2==3.0.1`, `googletrans==4.0.2`, `openai`, `langchain==0.3.27`, `langchain-community==0.3.27`, `langchain-openai==0.3.28`, `langchain-core==0.3.72`, `langchain-text-splitters==0.3.9`, `faiss-cpu`, `tiktoken`
- **Rede:** a tradução e o leitor de IA exigem conexão com a internet (a extração de texto funciona offline).
- **Credenciais:** o comando `perguntar` exige a variável de ambiente `OPENAI_API_KEY` com uma chave válida da OpenAI.

## 8. Validação realizada

Antes da entrega, o pipeline de RAG foi validado com um PDF sintético de **300 páginas**, substituindo os modelos reais da OpenAI por implementações determinísticas (embeddings via hash e chat "eco") para testar a arquitetura sem custo de API:

- Extração e indexação das 300 páginas em chunks: concluída em menos de 1 segundo (tempo de rede da API real varia conforme o volume).
- Persistência (`save_local`) e recarregamento (`load_local`) do índice: bem-sucedidos.
- Consulta com recuperação dos metadados de página-fonte: bem-sucedida.

O pipeline de tradução foi validado de ponta a ponta com um PDF real de exemplo, incluindo geração dos três arquivos de saída.
