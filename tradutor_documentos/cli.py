"""Interface de linha de comando do Tradutor de Documentos."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tradutor_documentos import __version__
from tradutor_documentos.extrator import ErroDeExtracao, ExtratorPDF
from tradutor_documentos.saida import GeradorDeSaida
from tradutor_documentos.tradutor import ErroDeTraducao, TradutorTexto


def montar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tradutor-documentos",
        description=(
            "Traduz um PDF inteiro do inglês para o português (PT-BR), "
            "mantendo o texto original lado a lado."
        ),
        epilog="Exemplo: python main.py contrato.pdf -o resultados/",
    )
    parser.add_argument("pdf", help="Caminho do arquivo PDF a traduzir")
    parser.add_argument(
        "-o",
        "--saida",
        default="saida",
        help="Diretório onde os arquivos traduzidos serão gravados (padrão: ./saida)",
    )
    parser.add_argument(
        "--origem",
        default="en",
        help="Idioma de origem no formato ISO-639 (padrão: en)",
    )
    parser.add_argument(
        "--destino",
        default="pt",
        help="Idioma de destino no formato ISO-639 (padrão: pt = PT-BR)",
    )
    parser.add_argument(
        "--versao", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = montar_parser().parse_args(argv)

    # 1) Extração ---------------------------------------------------------
    try:
        extrator = ExtratorPDF(args.pdf)
        print(f"📄 Lendo PDF: {extrator.caminho.name}")
        paginas = extrator.extrair()
    except ErroDeExtracao as exc:
        print(f"❌ Erro na leitura do PDF: {exc}", file=sys.stderr)
        return 1

    total = len(paginas)
    vazias = sum(1 for p in paginas if p.vazia)
    print(f"   {total} página(s) encontrada(s).")
    if vazias:
        print(
            f"⚠️  {vazias} página(s) sem texto extraível (PDF digitalizado?). "
            "Elas serão mantidas em branco na saída."
        )
    if vazias == total:
        print(
            "❌ Nenhuma página contém texto extraível. Para PDFs digitalizados "
            "é necessário OCR, que está fora do escopo desta ferramenta.",
            file=sys.stderr,
        )
        return 1

    # 2) Tradução ---------------------------------------------------------
    tradutor = TradutorTexto(idioma_origem=args.origem, idioma_destino=args.destino)
    print(f"🌐 Traduzindo ({args.origem} → {args.destino})...")

    def progresso(atual: int, total: int) -> None:
        print(f"   Página {atual}/{total} traduzida.")

    try:
        traduzidas = tradutor.traduzir_paginas(paginas, ao_progredir=progresso)
    except ErroDeTraducao as exc:
        print(f"❌ Erro na tradução: {exc}", file=sys.stderr)
        print(
            "   Verifique sua conexão com a internet e tente novamente.",
            file=sys.stderr,
        )
        return 2

    # 3) Saída ------------------------------------------------------------
    gerador = GeradorDeSaida(args.saida, nome_base=Path(args.pdf).stem)
    arquivos = gerador.gerar_todos(traduzidas)
    print("✅ Tradução concluída! Arquivos gerados:")
    for arquivo in arquivos:
        print(f"   • {arquivo}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
