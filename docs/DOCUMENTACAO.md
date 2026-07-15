# Documentação Técnica — Tradutor de Documentos

Versão 1.0.0 · Última atualização: julho/2026

Este documento descreve a arquitetura, os módulos, o fluxo de dados e as decisões de projeto da aplicação. Para instalação e uso básico, consulte o [README](../README.md).

---

## 1. Visão geral

O Tradutor de Documentos é uma aplicação de linha de comando em Python que:

1. Lê um arquivo **PDF inteiro** (todas as páginas) com **PyPDF2**;
2. Normaliza o texto extraído (remoção de quebras de linha artificiais e hifenização);
3. Traduz do **inglês para o português do Brasil** com **googletrans**;
4. Grava a saída em três arquivos, **sempre preservando o texto original**.

### Estrutura do projeto

```
Tradutor_Documentos/
├── main.py                     # Ponto de entrada (python main.py arquivo.pdf)
├── requirements.txt            # Dependências fixadas
├── README.md                   # Apresentação do projeto (portfólio)
├── docs/
│   └── DOCUMENTACAO.md         # Este documento
└── tradutor_documentos/        # Pacote principal
    ├── __init__.py             # Exports públicos e versão
    ├── extrator.py             # Extração e limpeza do texto do PDF
    ├── tradutor.py             # Tradução com divisão em blocos e retentativas
    ├── saida.py                # Geração dos arquivos de resultado
    └── cli.py                  # Interface de linha de comando (argparse)
```

## 2. Arquitetura e fluxo de dados

O sistema é um **pipeline em três estágios**, cada um encapsulado em uma classe com responsabilidade única:

```
PDF ──► ExtratorPDF ──► list[PaginaExtraida] ──► TradutorTexto ──► list[PaginaTraduzida] ──► GeradorDeSaida ──► arquivos
```

| Estágio | Classe | Entrada | Saída |
|---|---|---|---|
| Extração | `ExtratorPDF` | caminho do PDF | `list[PaginaExtraida]` |
| Tradução | `TradutorTexto` | `list[PaginaExtraida]` | `list[PaginaTraduzida]` |
| Persistência | `GeradorDeSaida` | `list[PaginaTraduzida]` | `.md` + 2 × `.txt` |

Os dados trafegam entre os estágios por **dataclasses imutáveis em intenção** (`PaginaExtraida`, `PaginaTraduzida`), que carregam o número da página e o texto — garantindo a correspondência página a página entre original e tradução do início ao fim.

## 3. Referência dos módulos

### 3.1 `extrator.py`

**`PaginaExtraida`** — dataclass com `numero` (1-indexado) e `texto`. A propriedade `vazia` indica páginas sem texto extraível.

**`ExtratorPDF(caminho_pdf)`**
- Valida existência e extensão do arquivo no construtor (lança `ErroDeExtracao`).
- `extrair() -> list[PaginaExtraida]` — abre o PDF com `PyPDF2.PdfReader`, tenta desbloquear PDFs criptografados com senha vazia e extrai o texto de cada página com `extract_text()`.

**Limpeza do texto (`_limpar`)** — o texto cru de um PDF vem quebrado pelo layout visual, o que degrada a tradução. A normalização aplica, nesta ordem:

1. `(\w)-\n(\w)` → junta palavras hifenizadas na quebra de linha (`transla-\ntion` → `translation`);
2. Quebras duplas (`\n\n`) são protegidas — representam parágrafos reais;
3. Quebras simples viram espaço — eram apenas o layout do PDF;
4. Espaços consecutivos são colapsados.

### 3.2 `tradutor.py`

**`TradutorTexto(idioma_origem="en", idioma_destino="pt", tentativas=3, pausa_entre_blocos=0.5)`**

- `traduzir_paginas(paginas, ao_progredir=None)` — API síncrona pública; internamente executa o pipeline assíncrono com `asyncio.run()`. O callback `ao_progredir(pagina_atual, total)` permite exibir progresso sem acoplar o módulo à CLI.

**Divisão em blocos (`_dividir_em_blocos`)** — a API pública do Google Translate limita o tamanho por requisição. O texto é dividido em blocos de até **4.000 caracteres** (constante `TAMANHO_MAXIMO_BLOCO`), respeitando limites de parágrafo; parágrafos maiores que o limite são divididos por sentença (`(?<=[.!?])\s+`). Nunca há corte no meio de palavra.

**Resiliência (`_traduzir_bloco`)** — cada bloco é traduzido com até 3 tentativas e *backoff* exponencial (2 s, 4 s). Esgotadas as tentativas, lança `ErroDeTraducao` com a causa original encadeada. Entre blocos há uma pausa de 0,5 s para não sobrecarregar a API pública.

**Compatibilidade googletrans 3.x/4.x** — na versão 4.x `translate()` é uma corrotina; o código detecta com `inspect.isawaitable()` e faz `await` apenas quando necessário.

**Páginas vazias** — páginas sem texto (digitalizações) não são enviadas ao tradutor; seguem no pipeline com tradução vazia e são sinalizadas na saída.

### 3.3 `saida.py`

**`GeradorDeSaida(diretorio_saida, nome_base)`** — cria o diretório de saída se não existir.

| Método | Arquivo gerado | Conteúdo |
|---|---|---|
| `gerar_bilingue()` | `<nome>_bilingue.md` | Por página: seção *Original* + seção *Tradução (PT-BR)* |
| `gerar_texto(paginas, "original")` | `<nome>_original.txt` | Apenas o texto original, com marcadores de página |
| `gerar_texto(paginas, "traduzido")` | `<nome>_traduzido.txt` | Apenas a tradução, com marcadores de página |
| `gerar_todos()` | os três acima | — |

Todos os arquivos são gravados em **UTF-8**.

### 3.4 `cli.py`

Interface `argparse` com os argumentos documentados no README. Códigos de saída:

| Código | Significado |
|---|---|
| `0` | Sucesso |
| `1` | Erro de leitura do PDF (inexistente, corrompido, protegido ou 100% digitalizado) |
| `2` | Erro definitivo de tradução (rede/API, após retentativas) |

## 4. Uso programático (como biblioteca)

```python
from tradutor_documentos import ExtratorPDF, TradutorTexto, GeradorDeSaida

paginas = ExtratorPDF("relatorio.pdf").extrair()
traduzidas = TradutorTexto().traduzir_paginas(paginas)
arquivos = GeradorDeSaida("saida", nome_base="relatorio").gerar_todos(traduzidas)
```

## 5. Decisões de projeto

| Decisão | Justificativa |
|---|---|
| Pipeline em 3 módulos desacoplados | Trocar o motor de tradução (ex.: API oficial do Google Cloud, DeepL) exige alterar apenas `tradutor.py` |
| Dataclasses como contrato entre estágios | Correspondência página a página garantida por construção |
| API pública síncrona sobre núcleo assíncrono | A CLI permanece simples; o `asyncio` fica confinado ao módulo de tradução |
| Blocos de 4.000 caracteres (limite conservador) | Menos erros da API pública e tradução mais estável |
| Saída em Markdown + TXT (não PDF) | PyPDF2 não gera PDFs com texto novo; Markdown é legível, versionável e conversível (Pandoc etc.) |

## 6. Limitações e solução de problemas

| Sintoma | Causa provável | Solução |
|---|---|---|
| "Nenhuma página contém texto extraível" | PDF digitalizado (imagens) | Aplicar OCR antes (ex.: Tesseract) — fora do escopo atual |
| "O PDF está protegido por senha" | Criptografia com senha de abertura | Remover a senha com a ferramenta de origem |
| `ErroDeTraducao` recorrente | Sem internet, ou bloqueio temporário da API pública | Verificar conexão; aguardar alguns minutos; reduzir volume |
| Tradução com termos estranhos | Limite de qualidade da API gratuita | Para uso comercial intenso, migrar para API oficial paga |
| Texto original com palavras coladas/faltando | Qualidade da extração do PyPDF2 em layouts complexos (colunas, tabelas) | Conferir no arquivo `_original.txt`; layouts multicoluna podem sair fora de ordem |

> **Nota sobre a `googletrans`:** a biblioteca usa a interface pública e gratuita do Google Translate, sem SLA. É adequada para uso pessoal, protótipos e volumes moderados. O projeto fixa a versão `4.0.2` no `requirements.txt` por ser a mais estável no momento.

## 7. Ambiente e dependências

- **Python:** 3.10 ou superior (testado com 3.13)
- **Dependências diretas:** `googletrans==4.0.2`, `PyPDF2==3.0.1`
- **Rede:** a tradução exige conexão com a internet; a extração funciona offline.
