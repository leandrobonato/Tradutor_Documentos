"""Tradutor de Documentos — tradução de PDFs (EN → PT-BR) e leitor com IA.

Pacote principal da aplicação. Expõe as classes de alto nível para uso
programático:

    from tradutor_documentos import ExtratorPDF, TradutorTexto, GeradorDeSaida
    from tradutor_documentos import LeitorPDFComIA
"""

from tradutor_documentos.extrator import ExtratorPDF, PaginaExtraida
from tradutor_documentos.leitor_ia import ErroDeLeituraIA, LeitorPDFComIA, RespostaIA
from tradutor_documentos.saida import GeradorDeSaida
from tradutor_documentos.tradutor import TradutorTexto, PaginaTraduzida, ErroDeTraducao

__version__ = "2.0.0"

__all__ = [
    "ExtratorPDF",
    "PaginaExtraida",
    "TradutorTexto",
    "PaginaTraduzida",
    "ErroDeTraducao",
    "GeradorDeSaida",
    "LeitorPDFComIA",
    "RespostaIA",
    "ErroDeLeituraIA",
    "__version__",
]
