"""Interface de linha de comando do Tradutor de Documentos.

Dois modos de uso:

    python main.py traduzir documento.pdf -o resultados/
    python main.py perguntar documento.pdf -p "Qual o objetivo do contrato?"
    python main.py perguntar documento.pdf --interativo
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from tradutor_documentos import __version__
from tradutor_documentos.extrator import ErroDeExtracao, ExtratorPDF
from tradutor_documentos.leitor_ia import ErroDeLeituraIA, LeitorPDFComIA
from tradutor_documentos.saida import GeradorDeSaida
from tradutor_documentos.tradutor import ErroDeTraducao, TradutorTexto


def montar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tradutor-documentos",
        description=(
            "Traduz PDFs do inglês para o português (PT-BR) e responde "
            "perguntas sobre o conteúdo de qualquer PDF usando IA."
        ),
    )
    parser.add_argument(
        "--versao", action="version", version=f"%(prog)s {__version__}"
    )
    subcomandos = parser.add_subparsers(dest="comando", required=True)

    # --- traduzir ---------------------------------------------------------
    p_traduzir = subcomandos.add_parser(
        "traduzir",
        help="Traduz um PDF inteiro do inglês para o português, mantendo o original",
    )
    p_traduzir.add_argument("pdf", help="Caminho do arquivo PDF a traduzir")
    p_traduzir.add_argument(
        "-o", "--saida", default="saida",
        help="Diretório onde os arquivos traduzidos serão gravados (padrão: ./saida)",
    )
    p_traduzir.add_argument("--origem", default="en", help="Idioma de origem (padrão: en)")
    p_traduzir.add_argument("--destino", default="pt", help="Idioma de destino (padrão: pt)")
    p_traduzir.set_defaults(funcao=_executar_traducao)

    # --- perguntar ----------------------------------------------------------
    p_perguntar = subcomandos.add_parser(
        "perguntar",
        help="Lê qualquer PDF (até centenas de páginas) e responde perguntas sobre o conteúdo",
    )
    p_perguntar.add_argument("pdf", help="Caminho do arquivo PDF a analisar")
    p_perguntar.add_argument(
        "-p", "--pergunta", help="Pergunta única sobre o conteúdo do PDF"
    )
    p_perguntar.add_argument(
        "--interativo", action="store_true",
        help="Abre um modo de perguntas contínuo no terminal (Ctrl+C para sair)",
    )
    p_perguntar.add_argument(
        "--indice", default=None,
        help="Diretório para salvar/reaproveitar o índice de embeddings do PDF "
        "(evita reprocessar o documento a cada execução)",
    )
    p_perguntar.add_argument(
        "--modelo", default="gpt-4o-mini",
        help="Modelo de chat da OpenAI usado para responder (padrão: gpt-4o-mini)",
    )
    p_perguntar.set_defaults(funcao=_executar_perguntas)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = montar_parser().parse_args(argv)
    return args.funcao(args)


# ---------------------------------------------------------------------------
# Comando: traduzir
# ---------------------------------------------------------------------------
def _executar_traducao(args: argparse.Namespace) -> int:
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

    tradutor = TradutorTexto(idioma_origem=args.origem, idioma_destino=args.destino)
    print(f"🌐 Traduzindo ({args.origem} → {args.destino})...")

    def progresso(atual: int, total: int) -> None:
        print(f"   Página {atual}/{total} traduzida.")

    try:
        traduzidas = tradutor.traduzir_paginas(paginas, ao_progredir=progresso)
    except ErroDeTraducao as exc:
        print(f"❌ Erro na tradução: {exc}", file=sys.stderr)
        print("   Verifique sua conexão com a internet e tente novamente.", file=sys.stderr)
        return 2

    gerador = GeradorDeSaida(args.saida, nome_base=Path(args.pdf).stem)
    arquivos = gerador.gerar_todos(traduzidas)
    print("✅ Tradução concluída! Arquivos gerados:")
    for arquivo in arquivos:
        print(f"   • {arquivo}")
    return 0


# ---------------------------------------------------------------------------
# Comando: perguntar
# ---------------------------------------------------------------------------
def _executar_perguntas(args: argparse.Namespace) -> int:
    if not os.environ.get("OPENAI_API_KEY"):
        print(
            "❌ Variável de ambiente OPENAI_API_KEY não definida.\n"
            "   Defina sua chave da OpenAI antes de usar o modo 'perguntar':\n"
            "   PowerShell:  $env:OPENAI_API_KEY = 'sk-...'\n"
            "   Bash:        export OPENAI_API_KEY='sk-...'",
            file=sys.stderr,
        )
        return 3

    leitor = LeitorPDFComIA(modelo_chat=args.modelo)

    try:
        if args.indice and Path(args.indice).exists():
            print(f"📂 Carregando índice existente: {args.indice}")
            leitor.carregar_indice(args.indice)
            leitor.caminho_pdf = Path(args.pdf)
        else:
            print(f"📄 Lendo e indexando PDF: {Path(args.pdf).name}")
            num_chunks = leitor.carregar_pdf(args.pdf)
            print(f"   {num_chunks} trecho(s) indexado(s) para busca.")
            if args.indice:
                caminho = leitor.persistir(args.indice)
                print(f"💾 Índice salvo em: {caminho} (reutilizável em próximas execuções)")
    except ErroDeLeituraIA as exc:
        print(f"❌ Erro ao processar o PDF: {exc}", file=sys.stderr)
        return 1

    if args.interativo:
        return _modo_interativo(leitor)

    if not args.pergunta:
        print(
            "❌ Informe uma pergunta com -p \"...\" ou use --interativo.",
            file=sys.stderr,
        )
        return 4

    return _responder_uma_pergunta(leitor, args.pergunta)


def _responder_uma_pergunta(leitor: LeitorPDFComIA, pergunta: str) -> int:
    print(f"\n❓ Pergunta: {pergunta}")
    try:
        resposta = leitor.perguntar(pergunta)
    except ErroDeLeituraIA as exc:
        print(f"❌ Erro ao consultar a IA: {exc}", file=sys.stderr)
        return 2
    print(f"💬 Resposta: {resposta.resposta}")
    if resposta.paginas_fonte:
        paginas = ", ".join(str(p) for p in resposta.paginas_fonte)
        print(f"📎 Fonte(s): página(s) {paginas}")
    return 0


def _modo_interativo(leitor: LeitorPDFComIA) -> int:
    print("\n💬 Modo interativo — digite sua pergunta (ou 'sair' para encerrar).")
    while True:
        try:
            pergunta = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 Até logo!")
            return 0
        if not pergunta:
            continue
        if pergunta.lower() in {"sair", "exit", "quit"}:
            print("👋 Até logo!")
            return 0
        _responder_uma_pergunta(leitor, pergunta)


if __name__ == "__main__":
    raise SystemExit(main())
