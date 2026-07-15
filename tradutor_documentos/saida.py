"""Geração dos arquivos de saída da tradução.

Produz três artefatos, sempre preservando o texto original:

1. ``<nome>_bilingue.md``  — documento lado a lado (original + tradução, por página)
2. ``<nome>_original.txt`` — somente o texto original extraído
3. ``<nome>_traduzido.txt`` — somente a tradução em PT-BR
"""

from __future__ import annotations

from pathlib import Path

from tradutor_documentos.tradutor import PaginaTraduzida


class GeradorDeSaida:
    """Escreve os resultados da tradução em disco."""

    def __init__(self, diretorio_saida: str | Path, nome_base: str) -> None:
        self.diretorio = Path(diretorio_saida)
        self.diretorio.mkdir(parents=True, exist_ok=True)
        self.nome_base = nome_base

    def gerar_todos(self, paginas: list[PaginaTraduzida]) -> list[Path]:
        """Gera os três arquivos de saída e devolve os caminhos criados."""
        return [
            self.gerar_bilingue(paginas),
            self.gerar_texto(paginas, "original"),
            self.gerar_texto(paginas, "traduzido"),
        ]

    def gerar_bilingue(self, paginas: list[PaginaTraduzida]) -> Path:
        """Gera o documento Markdown bilíngue, página a página."""
        caminho = self.diretorio / f"{self.nome_base}_bilingue.md"
        linhas: list[str] = [
            f"# {self.nome_base} — Documento Bilíngue (EN → PT-BR)",
            "",
            f"> Gerado pelo **Tradutor de Documentos**. Total de páginas: {len(paginas)}.",
            "",
        ]
        for pagina in paginas:
            linhas += [f"## Página {pagina.numero}", ""]
            if not pagina.texto_original.strip():
                linhas += ["_(Página sem texto extraível — possivelmente digitalizada.)_", ""]
                continue
            linhas += [
                "### 🇺🇸 Original",
                "",
                pagina.texto_original,
                "",
                "### 🇧🇷 Tradução (PT-BR)",
                "",
                pagina.texto_traduzido,
                "",
                "---",
                "",
            ]
        caminho.write_text("\n".join(linhas), encoding="utf-8")
        return caminho

    def gerar_texto(self, paginas: list[PaginaTraduzida], tipo: str) -> Path:
        """Gera um .txt contendo apenas o original ou apenas a tradução.

        Args:
            tipo: ``"original"`` ou ``"traduzido"``.
        """
        if tipo not in ("original", "traduzido"):
            raise ValueError(f"Tipo de saída desconhecido: {tipo}")
        caminho = self.diretorio / f"{self.nome_base}_{tipo}.txt"
        blocos = []
        for pagina in paginas:
            texto = pagina.texto_original if tipo == "original" else pagina.texto_traduzido
            blocos.append(f"===== Página {pagina.numero} =====\n\n{texto}".strip())
        caminho.write_text("\n\n\n".join(blocos) + "\n", encoding="utf-8")
        return caminho
