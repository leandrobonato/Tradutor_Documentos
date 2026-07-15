"""Tradução de texto usando googletrans (Google Translate não oficial).

Divide o texto em blocos seguros (a API pública limita o tamanho de cada
requisição), traduz cada bloco com retentativas e devolve o texto por página,
preservando a correspondência com o original.

A partir do googletrans 4.x a API é assíncrona; este módulo encapsula o
``asyncio`` para que o restante da aplicação use uma interface síncrona
simples. Também há compatibilidade com versões antigas (3.x), cujo
``translate`` é síncrono.
"""

from __future__ import annotations

import asyncio
import inspect
import re
from dataclasses import dataclass
from typing import Callable

from googletrans import Translator

from tradutor_documentos.extrator import PaginaExtraida

# Limite conservador por requisição — a API aceita mais, mas blocos menores
# reduzem erros e melhoram a qualidade da tradução.
TAMANHO_MAXIMO_BLOCO = 4000


@dataclass
class PaginaTraduzida:
    """Par original/tradução de uma página do documento."""

    numero: int
    texto_original: str
    texto_traduzido: str


class ErroDeTraducao(Exception):
    """Falha definitiva ao traduzir (após esgotar as retentativas)."""


class TradutorTexto:
    """Traduz páginas de texto do idioma de origem para o de destino."""

    def __init__(
        self,
        idioma_origem: str = "en",
        idioma_destino: str = "pt",
        tentativas: int = 3,
        pausa_entre_blocos: float = 0.5,
    ) -> None:
        self.idioma_origem = idioma_origem
        self.idioma_destino = idioma_destino
        self.tentativas = tentativas
        self.pausa_entre_blocos = pausa_entre_blocos

    def traduzir_paginas(
        self,
        paginas: list[PaginaExtraida],
        ao_progredir: Callable[[int, int], None] | None = None,
    ) -> list[PaginaTraduzida]:
        """Traduz todas as páginas, preservando o texto original.

        Args:
            paginas: páginas extraídas do PDF.
            ao_progredir: callback opcional ``(pagina_atual, total)`` chamado
                ao concluir cada página — usado pela CLI para exibir progresso.
        """
        return asyncio.run(self._traduzir_tudo(paginas, ao_progredir))

    async def _traduzir_tudo(
        self,
        paginas: list[PaginaExtraida],
        ao_progredir: Callable[[int, int], None] | None,
    ) -> list[PaginaTraduzida]:
        resultado: list[PaginaTraduzida] = []
        total = len(paginas)
        async with Translator() as tradutor:
            for pagina in paginas:
                if pagina.vazia:
                    # Página sem texto (provável digitalização) — mantém vazia.
                    traduzido = ""
                else:
                    blocos = self._dividir_em_blocos(pagina.texto)
                    traduzidos = []
                    for bloco in blocos:
                        traduzidos.append(await self._traduzir_bloco(tradutor, bloco))
                        await asyncio.sleep(self.pausa_entre_blocos)
                    traduzido = "\n\n".join(traduzidos)
                resultado.append(
                    PaginaTraduzida(
                        numero=pagina.numero,
                        texto_original=pagina.texto,
                        texto_traduzido=traduzido,
                    )
                )
                if ao_progredir:
                    ao_progredir(pagina.numero, total)
        return resultado

    async def _traduzir_bloco(self, tradutor: Translator, texto: str) -> str:
        """Traduz um bloco com retentativas e backoff exponencial."""
        ultimo_erro: Exception | None = None
        for tentativa in range(1, self.tentativas + 1):
            try:
                retorno = tradutor.translate(
                    texto, src=self.idioma_origem, dest=self.idioma_destino
                )
                # googletrans 4.x devolve corrotina; 3.x devolve o objeto direto.
                if inspect.isawaitable(retorno):
                    retorno = await retorno
                return retorno.text
            except Exception as exc:  # noqa: BLE001 — a lib lança tipos variados
                ultimo_erro = exc
                if tentativa < self.tentativas:
                    await asyncio.sleep(2**tentativa)  # 2s, 4s, ...
        raise ErroDeTraducao(
            f"Falha ao traduzir após {self.tentativas} tentativas: {ultimo_erro}"
        ) from ultimo_erro

    @staticmethod
    def _dividir_em_blocos(texto: str, limite: int = TAMANHO_MAXIMO_BLOCO) -> list[str]:
        """Divide o texto em blocos de até ``limite`` caracteres.

        A divisão respeita parágrafos; parágrafos maiores que o limite são
        divididos por sentença, para nunca cortar no meio de uma palavra.
        """
        blocos: list[str] = []
        atual = ""

        def fechar_bloco() -> None:
            nonlocal atual
            if atual.strip():
                blocos.append(atual.strip())
            atual = ""

        for paragrafo in texto.split("\n\n"):
            partes = [paragrafo]
            if len(paragrafo) > limite:
                # Divide por fim de sentença (. ! ?) seguido de espaço.
                partes = re.split(r"(?<=[.!?])\s+", paragrafo)
            for parte in partes:
                if len(atual) + len(parte) + 2 > limite:
                    fechar_bloco()
                atual = f"{atual}\n\n{parte}" if atual else parte
        fechar_bloco()
        return blocos or [""]
