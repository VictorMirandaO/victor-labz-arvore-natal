# -*- coding: utf-8 -*-
"""Gravador manual de timestamps palavra por palavra para o Victor Labz Christmas.

No Windows/VS Code:
  1) Deixe last_christmas.mp3 e last_christmas.lrc nesta pasta.
  2) Execute: python sincronizar_palavras.py
  3) Ouça a música e pressione ESPAÇO quando cada palavra começar.
     BACKSPACE desfaz a última marcação; ESC cancela sem substituir o arquivo.
  4) Ao terminar, o script cria last_christmas_words.lrc.
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ARQUIVO_AUDIO = PASTA / "last_christmas.mp3"
ARQUIVO_LETRA = PASTA / "last_christmas.lrc"
ARQUIVO_SAIDA = PASTA / "last_christmas_words.lrc"

# Se você costuma apertar espaço um pouco depois de ouvir a palavra,
# experimente 0.10 ou 0.15. Deixe 0.0 para não aplicar compensação.
COMPENSAR_REACAO_SEGUNDOS = 0.0

TIMESTAMP = re.compile(r"\[(\d{1,2}):(\d{2})(?:[.:](\d{1,3}))?\]")


def tempo_segundos(m: str, s: str, fracao: str | None) -> float:
    fracao = fracao or "0"
    return int(m) * 60 + int(s) + int(fracao) / (10 ** len(fracao))


def carregar_frases() -> list[list[str]]:
    if not ARQUIVO_LETRA.exists():
        raise FileNotFoundError("Não encontrei last_christmas.lrc nesta pasta.")

    frases: list[list[str]] = []
    for linha in ARQUIVO_LETRA.read_text(encoding="utf-8-sig").splitlines():
        marca = TIMESTAMP.search(linha)
        if not marca:
            continue
        texto = TIMESTAMP.sub("", linha).strip()
        if not texto:
            continue
        palavras = re.findall(r"\S+", texto)
        if palavras:
            frases.append(palavras)

    if not frases:
        raise ValueError("O arquivo LRC não contém frases com palavras.")
    return frases


def formatar_tempo(segundos: float) -> str:
    total_cent = max(0, round(segundos * 100))
    minutos, resto = divmod(total_cent, 6000)
    segundos_int, centesimos = divmod(resto, 100)
    return f"{minutos:02d}:{segundos_int:02d}.{centesimos:02d}"


class Teclado:
    """Leitura de tecla sem Enter, tanto no Windows quanto em terminais POSIX."""

    def __enter__(self):
        self.windows = os.name == "nt"
        if self.windows:
            import msvcrt
            self._msvcrt = msvcrt
        else:
            import select
            import termios
            import tty
            self._select = select
            self._termios = termios
            self.fd = sys.stdin.fileno()
            self.antigo = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        return self

    def ler(self):
        if self.windows:
            if self._msvcrt.kbhit():
                return self._msvcrt.getwch()
            return None
        pronto, _, _ = self._select.select([sys.stdin], [], [], 0)
        return sys.stdin.read(1) if pronto else None

    def __exit__(self, *_args):
        if not self.windows:
            self._termios.tcsetattr(self.fd, self._termios.TCSADRAIN, self.antigo)


def escrever_arquivo(frases: list[list[str]], tempos: list[list[float]]) -> None:
    linhas = []
    for palavras, marcas in zip(frases, tempos):
        inicio = marcas[0]
        partes = [f"[{formatar_tempo(inicio)}]"]
        for instante, palavra in zip(marcas, palavras):
            partes.append(f"<{formatar_tempo(instante)}>{palavra}")
        linhas.append("".join(partes))

    ARQUIVO_SAIDA.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main() -> int:
    try:
        frases = carregar_frases()
    except (OSError, ValueError) as erro:
        print(f"Erro: {erro}")
        return 1

    if not ARQUIVO_AUDIO.exists():
        print("Não encontrei last_christmas.mp3 nesta pasta.")
        return 1

    total_palavras = sum(len(frase) for frase in frases)
    print("\nVICTOR LABZ | SINCRONIZADOR PALAVRA POR PALAVRA")
    print("=" * 54)
    print(f"Serão marcadas {total_palavras} palavras em {len(frases)} frases.")
    print("\nCONTROLES")
    print("  ESPAÇO    marca o início da palavra exibida")
    print("  BACKSPACE desfaz a última marcação")
    print("  ESC       cancela sem salvar")
    print("\nDica: pressione espaço exatamente quando ouvir o começo da palavra.")
    input("\nPressione ENTER para iniciar a música...")

    try:
        import pygame
    except ImportError:
        print("\nInstale o pygame primeiro: python -m pip install pygame")
        return 1

    pygame.mixer.init()
    pygame.mixer.music.load(str(ARQUIVO_AUDIO))
    pygame.mixer.music.play()

    marcacoes: list[list[float]] = [[] for _ in frases]
    frase_idx = 0
    palavra_idx = 0
    total_marcado = 0
    cancelado = False
    inicio_reproducao = time.perf_counter()
    ultima_atualizacao = 0.0

    try:
        with Teclado() as teclado:
            while pygame.mixer.music.get_busy() and frase_idx < len(frases):
                agora = time.perf_counter()
                tecla = teclado.ler()

                if tecla == "\x1b":  # ESC
                    cancelado = True
                    break

                if tecla in ("\x08", "\x7f"):  # Backspace
                    if total_marcado > 0:
                        # Localiza a última frase/palavra que recebeu timestamp.
                        for fi in range(len(marcacoes) - 1, -1, -1):
                            if marcacoes[fi]:
                                marcacoes[fi].pop()
                                total_marcado -= 1
                                frase_idx, palavra_idx = fi, len(marcacoes[fi])
                                break

                elif tecla == " ":
                    pos_ms = pygame.mixer.music.get_pos()
                    if pos_ms >= 0:
                        instante = max(
                            0.0,
                            pos_ms / 1000.0 - COMPENSAR_REACAO_SEGUNDOS,
                        )
                    else:
                        instante = max(0.0, agora - inicio_reproducao - COMPENSAR_REACAO_SEGUNDOS)

                    # Mantém timestamps estritamente crescentes, evitando duplicatas.
                    anterior = None
                    if total_marcado:
                        for grupo in reversed(marcacoes):
                            if grupo:
                                anterior = grupo[-1]
                                break
                    if anterior is not None:
                        instante = max(instante, anterior + 0.01)

                    marcacoes[frase_idx].append(instante)
                    total_marcado += 1
                    palavra_idx += 1
                    if palavra_idx >= len(frases[frase_idx]):
                        frase_idx += 1
                        palavra_idx = 0

                if agora - ultima_atualizacao >= 0.08:
                    ultima_atualizacao = agora
                    pos_ms = pygame.mixer.music.get_pos()
                    tempo_atual = max(0.0, pos_ms / 1000.0) if pos_ms >= 0 else 0.0
                    if frase_idx < len(frases):
                        frase = " ".join(frases[frase_idx])
                        palavra = frases[frase_idx][palavra_idx]
                        status = f"Frase {frase_idx + 1}/{len(frases)} | Palavra {palavra_idx + 1}/{len(frases[frase_idx])}"
                        linha_atual = f"\n{frase}\n\n>>> {palavra} <<<"
                    else:
                        status = "Todas as palavras foram marcadas."
                        linha_atual = "\nConcluído!"

                    sys.stdout.write("\033[2J\033[H")
                    print("VICTOR LABZ | MARCAÇÃO DE PALAVRAS")
                    print(status)
                    print(f"Progresso: {total_marcado}/{total_palavras} palavras")
                    print(f"Tempo do áudio: {tempo_atual:06.2f}s")
                    print(linha_atual)
                    print("\nESPACO = marcar | BACKSPACE = desfazer | ESC = cancelar")
                    sys.stdout.flush()

                time.sleep(0.005)

        if cancelado:
            print("\nMarcação cancelada. O arquivo anterior foi preservado.")
            return 0

        if total_marcado != total_palavras:
            print("\nO áudio terminou antes de todas as palavras serem marcadas.")
            print("Nenhum arquivo foi gravado. Rode novamente para completar a marcação.")
            return 1

        escrever_arquivo(frases, marcacoes)
        print(f"\nConcluído! Arquivo criado: {ARQUIVO_SAIDA.name}")
        print("Agora execute victor_labz_christmas.py. O programa usará a sincronização por palavra automaticamente.")
        return 0

    finally:
        pygame.mixer.music.stop()
        pygame.mixer.quit()


if __name__ == "__main__":
    raise SystemExit(main())
