"""Leitor de PDF com IA — perguntas e respostas sobre o conteúdo (RAG).

Implementa um pipeline de *Retrieval-Augmented Generation* (RAG) com
LangChain para permitir perguntas em linguagem natural sobre qualquer PDF,
incluindo documentos com **centenas de páginas**:

1. O PDF é lido com :class:`~tradutor_documentos.extrator.ExtratorPDF`
   (PyPDF2) — reaproveitando a extração e limpeza já usadas na tradução.
2. O texto de cada página é dividido em pedaços menores ("chunks") com
   sobreposição, para não perder contexto nas bordas.
3. Cada chunk é transformado em um vetor (embedding) via API da OpenAI e
   armazenado em um índice **FAISS** (busca por similaridade em memória).
4. Ao perguntar, apenas os chunks mais relevantes para a pergunta são
   recuperados e enviados ao modelo de chat da OpenAI — não o documento
   inteiro. É isso que permite escalar para centenas de páginas sem
   estourar o limite de contexto do modelo nem o orçamento de tokens.

O índice FAISS pode ser salvo em disco (``persistir``) e recarregado depois
(``carregar``), evitando reprocessar (e pagar embeddings) o mesmo PDF a cada
pergunta.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from tradutor_documentos.extrator import ErroDeExtracao, ExtratorPDF

# Tamanho de cada pedaço de texto (em caracteres) enviado para embedding.
# Valores menores aumentam a precisão da busca; maiores dão mais contexto
# por trecho. 1000/150 é um equilíbrio comum para texto em prosa.
TAMANHO_CHUNK = 1000
SOBREPOSICAO_CHUNK = 150

PROMPT_RESPOSTA = ChatPromptTemplate.from_template(
    "Você é um assistente que responde perguntas EXCLUSIVAMENTE com base no "
    "trecho de documento fornecido abaixo. Se a resposta não estiver no "
    "contexto, diga claramente que a informação não foi encontrada no "
    "documento — não invente respostas. Responda sempre em português do "
    "Brasil, de forma clara e objetiva.\n\n"
    "Contexto:\n{context}\n\n"
    "Pergunta: {input}"
)


class ErroDeLeituraIA(Exception):
    """Falha ao processar o PDF ou consultar o modelo de IA."""


@dataclass
class RespostaIA:
    """Resposta gerada pela IA, com as fontes usadas (para verificação)."""

    pergunta: str
    resposta: str
    paginas_fonte: list[int]


class LeitorPDFComIA:
    """Permite fazer perguntas em linguagem natural sobre um PDF.

    Funciona com documentos de qualquer tamanho — inclusive centenas de
    páginas — porque nunca envia o PDF inteiro ao modelo: apenas os
    trechos mais relevantes para cada pergunta (busca por similaridade).

    Args:
        chave_api_openai: chave da API da OpenAI. Se omitida, é lida da
            variável de ambiente ``OPENAI_API_KEY``.
        modelo_chat: modelo de chat usado para gerar as respostas.
        modelo_embeddings: modelo usado para vetorizar os trechos do texto.
        num_trechos_relevantes: quantos trechos recuperar por pergunta (k).
    """

    def __init__(
        self,
        chave_api_openai: str | None = None,
        modelo_chat: str = "gpt-4o-mini",
        modelo_embeddings: str = "text-embedding-3-small",
        num_trechos_relevantes: int = 4,
    ) -> None:
        self.modelo_chat = modelo_chat
        self.modelo_embeddings = modelo_embeddings
        self.num_trechos_relevantes = num_trechos_relevantes
        self._chave_api = chave_api_openai
        self._embeddings = OpenAIEmbeddings(
            model=modelo_embeddings, api_key=chave_api_openai
        )
        self._vectorstore: FAISS | None = None
        self.caminho_pdf: Path | None = None

    # ------------------------------------------------------------------
    # Indexação
    # ------------------------------------------------------------------
    def carregar_pdf(self, caminho_pdf: str | Path) -> int:
        """Lê o PDF inteiro e constrói o índice de busca (embeddings).

        Suporta documentos de centenas de páginas: o texto é dividido em
        milhares de chunks pequenos, e os embeddings são calculados em
        lotes pela própria integração da OpenAI/LangChain.

        Returns:
            Número de chunks indexados.
        """
        self.caminho_pdf = Path(caminho_pdf)
        try:
            paginas = ExtratorPDF(self.caminho_pdf).extrair()
        except ErroDeExtracao as exc:
            raise ErroDeLeituraIA(str(exc)) from exc

        documentos = [
            Document(page_content=pagina.texto, metadata={"pagina": pagina.numero})
            for pagina in paginas
            if not pagina.vazia
        ]
        if not documentos:
            raise ErroDeLeituraIA(
                "Nenhuma página contém texto extraível. Para PDFs "
                "digitalizados é necessário OCR, fora do escopo desta ferramenta."
            )

        divisor = RecursiveCharacterTextSplitter(
            chunk_size=TAMANHO_CHUNK,
            chunk_overlap=SOBREPOSICAO_CHUNK,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        chunks = divisor.split_documents(documentos)

        try:
            self._vectorstore = FAISS.from_documents(chunks, self._embeddings)
        except Exception as exc:  # noqa: BLE001 — erros variados da API OpenAI
            raise ErroDeLeituraIA(
                f"Falha ao gerar embeddings via OpenAI: {exc}"
            ) from exc
        return len(chunks)

    def persistir(self, diretorio: str | Path) -> Path:
        """Salva o índice FAISS em disco para reuso sem reprocessar o PDF."""
        self._exigir_indice_carregado()
        caminho = Path(diretorio)
        caminho.mkdir(parents=True, exist_ok=True)
        self._vectorstore.save_local(str(caminho))
        return caminho

    def carregar_indice(self, diretorio: str | Path) -> None:
        """Recarrega um índice FAISS previamente salvo com :meth:`persistir`."""
        caminho = Path(diretorio)
        if not caminho.exists():
            raise ErroDeLeituraIA(f"Índice não encontrado em: {caminho}")
        self._vectorstore = FAISS.load_local(
            str(caminho),
            self._embeddings,
            allow_dangerous_deserialization=True,
        )

    # ------------------------------------------------------------------
    # Perguntas e respostas
    # ------------------------------------------------------------------
    def perguntar(self, pergunta: str) -> RespostaIA:
        """Responde a uma pergunta com base apenas no conteúdo do PDF indexado.

        Recupera os trechos mais relevantes (busca por similaridade no
        FAISS) e os envia ao modelo de chat — nunca o documento inteiro,
        o que mantém o custo e a latência baixos mesmo em PDFs enormes.
        """
        self._exigir_indice_carregado()

        modelo = ChatOpenAI(
            model=self.modelo_chat, temperature=0, api_key=self._chave_api
        )
        cadeia_documentos = create_stuff_documents_chain(modelo, PROMPT_RESPOSTA)
        retriever = self._vectorstore.as_retriever(
            search_kwargs={"k": self.num_trechos_relevantes}
        )
        cadeia_rag = create_retrieval_chain(retriever, cadeia_documentos)

        try:
            resultado = cadeia_rag.invoke({"input": pergunta})
        except Exception as exc:  # noqa: BLE001 — erros variados da API OpenAI
            raise ErroDeLeituraIA(f"Falha ao consultar a IA: {exc}") from exc

        fontes = sorted(
            {doc.metadata.get("pagina") for doc in resultado.get("context", [])}
        )
        return RespostaIA(
            pergunta=pergunta,
            resposta=resultado["answer"],
            paginas_fonte=[p for p in fontes if p is not None],
        )

    def _exigir_indice_carregado(self) -> None:
        if self._vectorstore is None:
            raise ErroDeLeituraIA(
                "Nenhum PDF foi carregado ainda. Chame carregar_pdf() ou "
                "carregar_indice() antes de perguntar()."
            )
