"""Ponto de entrada da aplicação Tradutor de Documentos.

Uso:
    python main.py <arquivo.pdf> [-o diretorio_saida]
"""

from tradutor_documentos.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
