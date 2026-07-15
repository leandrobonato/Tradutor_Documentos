"""Tradutor de Documentos — tradução de PDFs do inglês para o português (PT-BR).

Pacote principal da aplicação. Expõe as classes de alto nível para uso
programático:

    from tradutor_documentos import ExtratorPDF, TradutorTexto, GeradorDeSaida
"""

from tradutor_documentos.extrator import ExtratorPDF, PaginaExtraida
from tradutor_documentos.tradutor import TradutorTexto, PaginaTraduzida, ErroDeTraducao
from tradutor_documentos.saida import GeradorDeSaida

__version__ = "1.0.0"

__all__ = [
    "ExtratorPDF",
    "PaginaExtraida",
    "TradutorTexto",
    "PaginaTraduzida",
    "ErroDeTraducao",
    "GeradorDeSaida",
    "__version__",
]
