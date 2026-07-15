"""Extração de texto de arquivos PDF usando PyPDF2.

Responsável por ler o PDF inteiro, página a página, e devolver o texto
limpo (sem quebras de linha artificiais e sem hifenização de fim de linha),
pronto para ser enviado ao tradutor.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from PyPDF2 import PdfReader
from PyPDF2.errors import PdfReadError


@dataclass
class PaginaExtraida:
    """Texto extraído de uma única página do PDF."""

    numero: int  # 1-indexado, como o leitor de PDF exibe
    texto: str

    @property
    def vazia(self) -> bool:
        return not self.texto.strip()


class ErroDeExtracao(Exception):
    """Falha ao abrir ou ler o arquivo PDF."""


class ExtratorPDF:
    """Lê um arquivo PDF e extrai o texto de todas as páginas."""

    def __init__(self, caminho_pdf: str | Path) -> None:
        self.caminho = Path(caminho_pdf)
        if not self.caminho.exists():
            raise ErroDeExtracao(f"Arquivo não encontrado: {self.caminho}")
        if self.caminho.suffix.lower() != ".pdf":
            raise ErroDeExtracao(f"O arquivo não é um PDF: {self.caminho}")

    def extrair(self) -> list[PaginaExtraida]:
        """Extrai o texto de todas as páginas do documento.

        Returns:
            Lista de :class:`PaginaExtraida`, uma por página, na ordem do
            documento. Páginas sem texto (ex.: digitalizações/imagens)
            aparecem com texto vazio — cabe ao chamador decidir avisar.
        """
        try:
            leitor = PdfReader(str(self.caminho))
        except PdfReadError as exc:
            raise ErroDeExtracao(f"PDF inválido ou corrompido: {exc}") from exc

        if leitor.is_encrypted:
            # Tenta senha vazia (PDFs "protegidos" apenas contra edição).
            try:
                leitor.decrypt("")
            except Exception as exc:  # noqa: BLE001
                raise ErroDeExtracao(
                    "O PDF está protegido por senha e não pôde ser aberto."
                ) from exc

        paginas: list[PaginaExtraida] = []
        for indice, pagina in enumerate(leitor.pages, start=1):
            texto_bruto = pagina.extract_text() or ""
            paginas.append(PaginaExtraida(numero=indice, texto=self._limpar(texto_bruto)))
        return paginas

    @staticmethod
    def _limpar(texto: str) -> str:
        """Normaliza o texto extraído para melhorar a qualidade da tradução.

        - Remove hifenização de quebra de linha ("transla-\\ntion" -> "translation")
        - Junta linhas quebradas no meio de frases em parágrafos contínuos
        - Preserva quebras duplas (separação real de parágrafos)
        """
        # Hífen no fim da linha: junta as duas metades da palavra.
        texto = re.sub(r"(\w)-\n(\w)", r"\1\2", texto)
        # Preserva parágrafos reais marcando-os temporariamente.
        texto = re.sub(r"\n\s*\n", "\x00", texto)
        # Quebras simples viram espaço (linhas quebradas pelo layout do PDF).
        texto = re.sub(r"\s*\n\s*", " ", texto)
        # Restaura os parágrafos e remove espaços duplicados.
        texto = texto.replace("\x00", "\n\n")
        texto = re.sub(r"[ \t]{2,}", " ", texto)
        return texto.strip()
