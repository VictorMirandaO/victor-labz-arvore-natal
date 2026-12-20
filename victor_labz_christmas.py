# -*- coding: utf-8 -*-
"""
VICTOR LABZ | CHRISTMAS EDITION
Árvore de Natal em ASCII com neve, letras coloridas e fogos sincronizados com a música.

Arquivos opcionais na mesma pasta:
  - last_christmas.mp3  : música de fundo (requer pygame)
  - last_christmas.lrc       : letras com timestamps por frase
  - last_christmas_words.lrc : timestamps individuais por palavra (gerado pelo sincronizador)

Instalação:
  python -m pip install pygame

Execução:
  python victor_labz_christmas.py

Sem MP3/LRC, o programa roda em modo demonstração com as duas linhas de
exemplo incluídas no arquivo.
"""

from __future__ import annotations

import math
import random
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Optional

# ============================================================
# CONFIGURAÇÕES
# ============================================================

PASTA = Path(__file__).resolve().parent
ARQUIVO_MUSICA = PASTA / "last_christmas.mp3"
ARQUIVO_LETRA = PASTA / "last_christmas.lrc"
ARQUIVO_LETRA_PALAVRAS = PASTA / "last_christmas_words.lrc"

TOCAR_MUSICA = True
FPS = 24
DURACAO_FINAL = 8.0
FPS_FRAME = 1.0 / FPS

# Correção fina da legenda em relação ao início do MP3.
# 0.0 = timestamps LRC são contados desde o início do arquivo.
# Valor positivo = atrasa as frases; negativo = adianta as frases.
# Ex.: 0.50 faz cada frase aparecer meio segundo mais tarde.
AJUSTE_LEGENDA_SEGUNDOS = 0.0

# Quanto tempo a última palavra permanece na tela antes do Feliz Natal.
# Ajuste entre 0.4 e 1.0 s conforme a gravação.
DURACAO_ULTIMA_PALAVRA = 0.75

# Nesta versão do clipe, há vocalizações antes da primeira frase completa.
# O padrão abaixo usa os tempos de referência do vídeo enviado.
# Para a sincronização mais precisa, edite last_christmas.lrc.
LETRA_DEMO = [
    (17.41, "Last Christmas, I gave you my heart"),
    (22.22, "But the very next day, you gave it away"),
]

# ============================================================
# CORES ANSI (RGB)
# ============================================================

RESET = "\033[0m"
CURSOR_HOME = "\033[H"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_REMAINDER = "\033[J"


def rgb(r: int, g: int, b: int) -> str:
    return f"\033[38;2;{r};{g};{b}m"


WHITE = rgb(245, 250, 255)
ICE = rgb(165, 220, 255)
GOLD = rgb(255, 210, 75)
GREEN = rgb(35, 170, 75)
LIGHT_GREEN = rgb(80, 225, 115)
DARK_GREEN = rgb(15, 105, 48)
BROWN = rgb(145, 88, 48)

LED_COLORS = [
    rgb(255, 65, 85),
    rgb(255, 205, 55),
    rgb(60, 210, 255),
    rgb(205, 85, 255),
    rgb(255, 115, 190),
    rgb(245, 250, 255),
]

FIREWORK_COLORS = [
    rgb(255, 65, 75),
    rgb(255, 150, 35),
    rgb(255, 225, 65),
    rgb(65, 220, 255),
    rgb(195, 85, 255),
    rgb(255, 105, 195),
    rgb(95, 255, 145),
]

FLAME_COLORS = [
    rgb(255, 65, 25),
    rgb(255, 120, 20),
    rgb(255, 190, 35),
    rgb(255, 235, 105),
]

# Batidas/compassos extraídos do MP3 enviado (≈107,7 BPM).
# Um lançamento é programado por compasso e os versos recebem acentos extras.
FOGO_CUES = [
    0.464, 2.694, 4.969, 7.198, 9.474, 11.703,
    13.932, 16.161, 18.437, 20.666, 22.941, 25.170,
    27.400, 29.675, 31.904, 34.133, 36.409, 38.638,
    40.867, 43.143, 45.372, 47.601, 49.876, 52.106,
    54.335, 56.610, 58.839, 61.068, 63.344, 65.573,
    67.802, 70.078, 72.307, 74.536, 76.812, 79.041,
    81.270, 83.545, 85.775, 88.004, 90.279, 92.508,
    94.784, 97.013, 99.289, 101.518, 103.747, 105.976,
    108.251, 110.481, 112.710, 114.985, 117.214, 119.490,
    121.719, 123.948, 126.224, 128.453, 130.682, 132.957,
    135.187, 137.462, 139.691, 141.920, 144.196, 146.425,
    148.654, 150.930, 153.159, 155.388, 157.663, 159.893,
    162.168, 164.397, 166.626, 168.902, 171.131, 173.360,
    175.636, 177.865, 180.140, 182.370, 184.599, 186.874,
    189.103, 191.332, 193.562, 195.837, 198.066, 200.342,
    202.571, 204.846, 207.076, 209.305, 211.580, 213.809,
    216.038, 218.314, 220.543, 222.819, 225.048, 227.277,
    229.552, 231.782, 234.057, 236.286, 238.515, 240.791,
    243.020, 245.249, 247.478, 249.754, 251.983, 254.259,
    256.488, 258.717, 260.992, 263.221, 265.451, 267.680,
    269.909, 272.138, 274.367, 276.596,
]


# ============================================================
# LETRA: LRC + EFEITO DE DIGITAÇÃO
# ============================================================

LRC_PATTERN = re.compile(r"\[(\d{1,2}):(\d{2})(?:[.:](\d{1,3}))?\]")
WORD_LRC_PATTERN = re.compile(r"<(\d{1,2}):(\d{2})(?:[.:](\d{1,3}))?>")


def converter_tempo(minutos: str, segundos: str, fracao_txt: str | None) -> float:
    fracao_txt = fracao_txt or "0"
    fracao = int(fracao_txt) / (10 ** len(fracao_txt))
    return int(minutos) * 60 + int(segundos) + fracao


def carregar_arquivo_lrc(caminho: Path) -> list[dict]:
    """Lê LRC comum ou Enhanced LRC com um timestamp por palavra."""
    linhas: list[dict] = []
    conteudo = caminho.read_text(encoding="utf-8-sig")

    for linha in conteudo.splitlines():
        marca_linha = LRC_PATTERN.search(linha)
        if not marca_linha:
            continue

        inicio_linha = converter_tempo(
            marca_linha.group(1), marca_linha.group(2), marca_linha.group(3)
        )
        restante = linha[marca_linha.end():]
        marcas_palavra = list(WORD_LRC_PATTERN.finditer(restante))

        if marcas_palavra:
            palavras: list[tuple[float, str]] = []
            for indice, marca in enumerate(marcas_palavra):
                fim = marcas_palavra[indice + 1].start() if indice + 1 < len(marcas_palavra) else len(restante)
                palavra = restante[marca.end():fim].strip()
                if not palavra:
                    continue
                timestamp = converter_tempo(marca.group(1), marca.group(2), marca.group(3))
                palavras.append((timestamp, palavra))

            if palavras:
                texto = " ".join(palavra for _tempo, palavra in palavras)
                linhas.append({
                    "inicio": inicio_linha,
                    "texto": texto,
                    "palavras": palavras,
                })
        else:
            texto = restante.strip()
            if texto:
                linhas.append({
                    "inicio": inicio_linha,
                    "texto": texto,
                    "palavras": [],
                })

    return sorted(linhas, key=lambda item: item["inicio"])


def carregar_letra() -> list[dict]:
    """Prioriza o arquivo palavra por palavra; usa LRC comum como fallback."""
    try:
        if ARQUIVO_LETRA_PALAVRAS.exists():
            linhas = carregar_arquivo_lrc(ARQUIVO_LETRA_PALAVRAS)
            if linhas:
                return linhas

        if ARQUIVO_LETRA.exists():
            linhas = carregar_arquivo_lrc(ARQUIVO_LETRA)
            if linhas:
                return linhas

    except (OSError, UnicodeError, ValueError) as erro:
        print(f"Não foi possível ler a letra: {erro}")
        time.sleep(1.2)

    return [
        {"inicio": inicio, "texto": texto, "palavras": []}
        for inicio, texto in LETRA_DEMO
    ]


def calcular_fim_da_letra(letra: list[dict]) -> float:
    """Instante em que a última frase termina e a saudação deve entrar."""
    if not letra:
        return 0.0

    ultima = letra[-1]
    palavras = ultima.get("palavras", [])
    if palavras:
        fim = palavras[-1][0] + DURACAO_ULTIMA_PALAVRA
    else:
        duracao_revelacao = max(2.5, len(ultima["texto"]) / 10.0)
        fim = ultima["inicio"] + duracao_revelacao

    return fim + AJUSTE_LEGENDA_SEGUNDOS


def dados_legenda(tempo_musica: float, letra: list[dict]) -> tuple[str, int | None]:
    """Retorna o texto visível e o índice da palavra atualmente cantada."""
    if not letra:
        return "A música está começando...", None

    tempo_legenda = tempo_musica - AJUSTE_LEGENDA_SEGUNDOS
    indice_atual = -1
    for indice, linha in enumerate(letra):
        if tempo_legenda >= linha["inicio"]:
            indice_atual = indice
        else:
            break

    if indice_atual < 0:
        return "A música está começando...", None

    linha = letra[indice_atual]
    palavras = linha.get("palavras", [])

    if palavras:
        visiveis = [palavra for instante, palavra in palavras if tempo_legenda >= instante]
        if not visiveis:
            return "", None
        return " ".join(visiveis), len(visiveis) - 1

    inicio = linha["inicio"]
    if indice_atual + 1 < len(letra):
        proximo_inicio = letra[indice_atual + 1]["inicio"]
        duracao = max(0.5, proximo_inicio - inicio - 0.08)
    else:
        duracao = max(2.5, len(linha["texto"]) / 10.0)

    progresso = max(0.0, min(1.0, (tempo_legenda - inicio) / duracao))
    quantidade = int(len(linha["texto"]) * progresso)
    return linha["texto"][:quantidade], None


# ============================================================
# ÁUDIO OPCIONAL
# ============================================================


def iniciar_audio():
    """Inicia o MP3, caso exista pygame e o arquivo esteja presente."""
    if not TOCAR_MUSICA or not ARQUIVO_MUSICA.exists():
        return None

    try:
        import pygame  # type: ignore

        pygame.mixer.init()
        pygame.mixer.music.load(str(ARQUIVO_MUSICA))
        pygame.mixer.music.play()
        return pygame
    except Exception as erro:
        print(f"Áudio indisponível; usando modo demonstração. ({erro})")
        time.sleep(1.2)
        return None

# ============================================================
# TELA / DESENHO
# ============================================================


def tamanho_terminal() -> tuple[int, int]:
    terminal = shutil.get_terminal_size((100, 32))
    # Uma coluna de margem evita a quebra automática no fim da linha.
    return max(30, terminal.columns - 1), max(20, terminal.lines)


def novo_canvas(largura: int, altura: int):
    caracteres = [[" " for _ in range(largura)] for _ in range(altura)]
    cores = [[None for _ in range(largura)] for _ in range(altura)]
    return caracteres, cores


def colocar(canvas, cores, x: int, y: int, caractere: str, cor: Optional[str],
            apenas_vazio: bool = False) -> None:
    altura = len(canvas)
    largura = len(canvas[0]) if altura else 0
    if not (0 <= x < largura and 0 <= y < altura):
        return
    if apenas_vazio and canvas[y][x] != " ":
        return
    canvas[y][x] = caractere
    cores[y][x] = cor


def texto_centralizado(canvas, cores, y: int, texto: str, cor: str) -> None:
    if not canvas:
        return
    largura = len(canvas[0])
    # Evita que frases longas provoquem quebra de linha no terminal.
    texto = texto[:max(1, largura - 4)]
    x_inicial = max(0, (largura - len(texto)) // 2)
    for deslocamento, caractere in enumerate(texto):
        colocar(canvas, cores, x_inicial + deslocamento, y, caractere, cor)



# Cores semânticas para destacar palavras sem deixar a legenda poluída.
LYRIC_WORD_COLORS = {
    "last": rgb(190, 160, 255),
    "christmas": LIGHT_GREEN,
    "heart": rgb(255, 85, 110),
    "give": GOLD,
    "gave": GOLD,
    "next": ICE,
    "day": ICE,
    "away": rgb(100, 165, 255),
    "year": LIGHT_GREEN,
    "save": GOLD,
    "tears": rgb(100, 205, 255),
    "someone": rgb(255, 125, 205),
    "special": rgb(255, 125, 205),
}


def texto_letra_colorido(canvas, cores, y: int, texto: str,
                         cor_padrao: str = WHITE,
                         palavra_ativa: Optional[int] = None) -> None:
    """Centraliza, aplica cores semânticas e realça a palavra sincronizada."""
    if not canvas or not texto:
        return

    largura = len(canvas[0])
    texto = texto[:max(1, largura - 4)]
    x_inicial = max(0, (largura - len(texto)) // 2)

    for indice, trecho in enumerate(re.finditer(r"\S+", texto)):
        palavra = trecho.group()
        chave = palavra.strip(".,!?;:()[]{}'\"").casefold()
        cor = LYRIC_WORD_COLORS.get(chave, cor_padrao)
        if palavra_ativa == indice:
            cor = "\033[1m" + cor

        for deslocamento, caractere in enumerate(palavra):
            x = x_inicial + trecho.start() + deslocamento
            colocar(canvas, cores, x, y, caractere, cor)


def cor_para_frase(frase: str) -> str:
    """Escolhe a cor do foguete de destaque conforme o sentido da frase."""
    texto = frase.casefold()

    if "heart" in texto:
        return rgb(255, 75, 100)
    if "tears" in texto:
        return rgb(85, 190, 255)
    if "special" in texto or "someone" in texto:
        return rgb(255, 100, 195)
    if "christmas" in texto:
        return LIGHT_GREEN
    if "away" in texto:
        return rgb(100, 150, 255)
    if "year" in texto:
        return rgb(120, 245, 155)
    return GOLD


def montar_linha(caracteres, cores) -> str:
    partes: list[str] = []
    cor_atual = None
    for caractere, cor in zip(caracteres, cores):
        if cor != cor_atual:
            if cor_atual is not None:
                partes.append(RESET)
            if cor is not None:
                partes.append(cor)
            cor_atual = cor
        partes.append(caractere)
    if cor_atual is not None:
        partes.append(RESET)
    return "".join(partes)

# ============================================================
# NEVE: CAI CONTINUAMENTE, INCLUSIVE DURANTE OS FOGOS
# ============================================================


def criar_neve(largura: int, altura: int) -> list[dict]:
    quantidade = max(45, min(100, largura // 2))
    return [
        {
            "x": random.uniform(0, largura - 1),
            "y": random.uniform(0, altura - 1),
            "velocidade": random.uniform(3.0, 8.0),
            "vento": random.uniform(-0.8, 0.8),
            "simbolo": random.choice([".", ".", "*", "+"]),
        }
        for _ in range(quantidade)
    ]


def atualizar_neve(flocos: list[dict], dt: float, largura: int, altura: int) -> None:
    for floco in flocos:
        floco["y"] += floco["velocidade"] * dt
        floco["x"] += floco["vento"] * dt

        if floco["y"] >= altura:
            floco["y"] = 0
            floco["x"] = random.uniform(0, largura - 1)

        if floco["x"] < 0:
            floco["x"] = largura - 1
        elif floco["x"] >= largura:
            floco["x"] = 0


def desenhar_neve(canvas, cores, flocos: list[dict]) -> None:
    for floco in flocos:
        colocar(canvas, cores, int(floco["x"]), int(floco["y"]),
                floco["simbolo"], ICE, apenas_vazio=True)

# ============================================================
# ÁRVORE DE NATAL
# ============================================================


def desenhar_presente(canvas, cores, x: int, y: int, largura: int, cor: str) -> None:
    for dx in range(largura):
        colocar(canvas, cores, x + dx, y, "=", cor)
        colocar(canvas, cores, x + dx, y + 1, "#", cor)
    meio = x + largura // 2
    colocar(canvas, cores, meio, y, "+", GOLD)
    colocar(canvas, cores, meio, y + 1, "|", GOLD)


def desenhar_arvore(canvas, cores, passo: int, tempo: float) -> tuple[int, int, int]:
    altura_tela = len(canvas)
    largura_tela = len(canvas[0])
    centro = largura_tela // 2

    altura_arvore = max(5, min(14, altura_tela - 17, (largura_tela - 12) // 2))
    topo = 4
    base = topo + altura_arvore

    # Estrela com brilho alternado.
    estrela = "*" if int(tempo * 4) % 2 == 0 else "+"
    colocar(canvas, cores, centro, topo - 1, estrela, GOLD)

    # Copa preenchida, com contorno de galhos e guirlandas onduladas.
    rng = random.Random(2026)
    enfeites = {}
    for linha in range(altura_arvore):
        for pos in range(-linha, linha + 1):
            sorteio = rng.random()
            if sorteio < 0.13:
                enfeites[(linha, pos)] = "bola"
            elif sorteio < 0.25:
                enfeites[(linha, pos)] = "luz"
            else:
                enfeites[(linha, pos)] = "folha"

    for linha in range(altura_arvore):
        for pos in range(-linha, linha + 1):
            x = centro + pos
            y = topo + linha
            tipo = enfeites[(linha, pos)]

            if pos == -linha and linha > 0:
                caractere, cor = "/", LIGHT_GREEN
            elif pos == linha and linha > 0:
                caractere, cor = "\\", LIGHT_GREEN
            elif tipo == "bola":
                caractere = "o"
                cor = LED_COLORS[(linha * 5 + pos * 3) % len(LED_COLORS)]
            elif tipo == "luz":
                caractere = "." if int(tempo * 7 + linha + pos) % 2 else "*"
                cor = LED_COLORS[(linha + pos + passo // 3) % len(LED_COLORS)]
            elif (linha * 2 + pos + int(tempo * 2)) % 7 == 0:
                caractere, cor = "~", rgb(50, 225, 220)
            else:
                caractere = ("*", "#", "+")[(linha * 3 + pos) % 3]
                cor = [GREEN, LIGHT_GREEN, DARK_GREEN][(linha + pos) % 3]

            colocar(canvas, cores, x, y, caractere, cor)

    # Tronco.
    for y in (base, base + 1):
        for x in range(centro - 1, centro + 2):
            colocar(canvas, cores, x, y, "#", BROWN)

    # Presentes, quando houver espaço.
    y_presentes = base + 2
    if y_presentes + 1 < altura_tela - 3 and largura_tela >= 42:
        desenhar_presente(canvas, cores, centro - 10, y_presentes, 6, rgb(255, 75, 90))
        desenhar_presente(canvas, cores, centro + 4, y_presentes, 6, rgb(65, 165, 255))

    meia_largura = altura_arvore - 1
    return centro, altura_arvore, meia_largura

# ============================================================
# FOGOS: FOGUETES SOBEM, DEIXAM RASTRO E EXPLODEM
# ============================================================


def novo_estado_fogos() -> dict:
    return {
        "foguetes": [],
        "particulas": [],
        "indice_compasso": 0,
        "indice_letra": 0,
        "proximo_lancamento_final": None,
    }


def escolher_x_lancamento(largura: int, centro: int, meia_arvore: int) -> int:
    """Prefere os corredores laterais da árvore para não esconder o desenho."""
    esquerda = (3, max(4, centro - meia_arvore - 3))
    direita = (min(largura - 5, centro + meia_arvore + 3), largura - 4)

    opcoes = []
    if esquerda[1] - esquerda[0] >= 2:
        opcoes.append(esquerda)
    if direita[1] - direita[0] >= 2:
        opcoes.append(direita)

    if opcoes:
        minimo, maximo = random.choice(opcoes)
    else:
        minimo, maximo = 3, max(4, largura - 4)

    return random.randint(minimo, maximo)


def lancar_foguete(estado: dict, largura: int, altura: int,
                    centro: int, meia_arvore: int,
                    cor: Optional[str] = None) -> None:
    x = escolher_x_lancamento(largura, centro, meia_arvore)
    cor = cor or random.choice(FIREWORK_COLORS)
    estado["foguetes"].append({
        "x": float(x),
        "y": float(altura - 3),
        "vx": random.uniform(-1.0, 1.0),
        "vy": random.uniform(-15.0, -19.0),
        "alvo_y": random.uniform(3.0, max(4.0, altura * 0.43)),
        "cor": cor,
        "tempo": 0.0,
    })


def criar_particula(estado: dict, x: float, y: float, vx: float, vy: float,
                    cor: str, vida: float, simbolo: str = "*") -> None:
    estado["particulas"].append({
        "x": x, "y": y, "vx": vx, "vy": vy,
        "vida": vida, "vida_total": vida,
        "cor": cor, "simbolo": simbolo,
    })


def explodir(estado: dict, x: float, y: float, cor_principal: str) -> None:
    formato = random.choice(("redonda", "brilho", "dupla"))
    quantidade = random.randint(42, 64)

    for indice in range(quantidade):
        angulo = (2 * math.pi * indice / quantidade) + random.uniform(-0.045, 0.045)
        velocidade = random.uniform(4.0, 9.0)
        cor = random.choice([cor_principal, cor_principal] + FIREWORK_COLORS)
        simbolo = random.choice(["*", "+", ".", "o"])
        if formato == "brilho":
            velocidade *= random.choice((0.65, 1.0, 1.25))
        criar_particula(
            estado, x, y,
            math.cos(angulo) * velocidade,
            math.sin(angulo) * velocidade,
            cor,
            random.uniform(0.8, 1.55),
            simbolo,
        )

    # Pequenos pontos dourados extras, como faíscas cintilantes.
    for _ in range(12):
        angulo = random.uniform(0, math.tau)
        velocidade = random.uniform(1.0, 5.0)
        criar_particula(
            estado, x, y,
            math.cos(angulo) * velocidade,
            math.sin(angulo) * velocidade,
            GOLD,
            random.uniform(0.7, 1.2),
            ".",
        )


def atualizar_fogos(estado: dict, dt: float, tempo_musica: float,
                    largura: int, altura: int, centro: int, meia_arvore: int,
                    letra: list[dict],
                    final: bool = False) -> None:
    """
    Atualiza fogos pelo relógio da música:
    - um foguete por compasso detectado no MP3;
    - foguetes extras nas entradas de cada frase;
    - no encerramento, uma sequência mais intensa.
    """
    # Compasso: a tabela foi extraída do MP3 anexado, então acompanha a música
    # real em vez de iniciar uma contagem independente depois que ela termina.
    while (estado["indice_compasso"] < len(FOGO_CUES)
           and tempo_musica >= FOGO_CUES[estado["indice_compasso"]]):
        indice = estado["indice_compasso"]

        if indice % 4 == 0:
            # A cada quatro compassos, dois foguetes em sequência.
            lancar_foguete(estado, largura, altura, centro, meia_arvore)
            lancar_foguete(
                estado, largura, altura, centro, meia_arvore,
                random.choice(FIREWORK_COLORS)
            )
        else:
            lancar_foguete(estado, largura, altura, centro, meia_arvore)

        estado["indice_compasso"] += 1

    # A entrada de cada verso também dispara um foguete colorido.
    while estado["indice_letra"] < len(letra):
        linha = letra[estado["indice_letra"]]
        inicio, frase = linha["inicio"], linha["texto"]
        if tempo_musica < inicio:
            break

        cor = cor_para_frase(frase)
        lancar_foguete(
            estado, largura, altura, centro, meia_arvore, cor=cor
        )

        # Versos de destaque recebem um segundo foguete complementar.
        if any(palavra in frase.casefold()
               for palavra in ("heart", "tears", "special", "christmas")):
            lancar_foguete(
                estado, largura, altura, centro, meia_arvore,
                cor=random.choice([cor, GOLD, WHITE])
            )

        estado["indice_letra"] += 1

    # Durante os últimos segundos, intensifica os lançamentos sem parar a neve.
    if final:
        if estado["proximo_lancamento_final"] is None:
            estado["proximo_lancamento_final"] = tempo_musica

        while tempo_musica >= estado["proximo_lancamento_final"]:
            cor = random.choice(FIREWORK_COLORS)
            lancar_foguete(
                estado, largura, altura, centro, meia_arvore, cor=cor
            )
            if random.random() < 0.65:
                lancar_foguete(
                    estado, largura, altura, centro, meia_arvore,
                    cor=random.choice(FIREWORK_COLORS)
                )
            estado["proximo_lancamento_final"] += 0.55

    # Move foguetes e deixa um rastro luminoso para mostrar claramente a subida.
    foguetes_ativos = []
    for foguete in estado["foguetes"]:
        foguete["tempo"] += dt
        foguete["x"] += foguete["vx"] * dt
        foguete["y"] += foguete["vy"] * dt

        criar_particula(
            estado,
            foguete["x"] + random.uniform(-0.25, 0.25),
            foguete["y"] + 0.5,
            random.uniform(-0.8, 0.8),
            random.uniform(1.0, 3.0),
            random.choice(FLAME_COLORS + [foguete["cor"]]),
            random.uniform(0.22, 0.48),
            random.choice([".", "*", "'"]),
        )

        if foguete["y"] <= foguete["alvo_y"]:
            explodir(estado, foguete["x"], foguete["y"], foguete["cor"])
        else:
            foguetes_ativos.append(foguete)

    estado["foguetes"] = foguetes_ativos

    particulas_ativas = []
    for particula in estado["particulas"]:
        particula["x"] += particula["vx"] * dt
        particula["y"] += particula["vy"] * dt
        particula["vy"] += 5.0 * dt
        particula["vx"] *= 0.992
        particula["vida"] -= dt

        if particula["vida"] > 0:
            particulas_ativas.append(particula)

    estado["particulas"] = particulas_ativas


def desenhar_fogos(canvas, cores, estado: dict) -> None:
    for foguete in estado["foguetes"]:
        colocar(canvas, cores, round(foguete["x"]), round(foguete["y"]),
                "|", foguete["cor"])

    for particula in estado["particulas"]:
        # Algumas partículas piscam ao perder vida, como faíscas.
        if particula["vida"] < 0.25 and random.random() < 0.45:
            continue
        colocar(canvas, cores, round(particula["x"]), round(particula["y"]),
                particula["simbolo"], particula["cor"])

# ============================================================
# QUADRO COMPLETO
# ============================================================


def renderizar(texto: str, passo: int, flocos: list[dict], tempo: float,
               estado_fogos: Optional[dict] = None,
               palavra_ativa: Optional[int] = None,
               feliz_natal: bool = False) -> str:
    largura, altura = tamanho_terminal()
    canvas, cores = novo_canvas(largura, altura)

    desenhar_neve(canvas, cores, flocos)

    texto_centralizado(canvas, cores, 0, "V I C T O R   L A B Z", GOLD)
    texto_centralizado(canvas, cores, 1, "C H R I S T M A S   E D I T I O N", LIGHT_GREEN)

    centro, altura_arvore, meia_arvore = desenhar_arvore(canvas, cores, passo, tempo)

    # Fogos por cima do céu, com a neve continuando a cair por trás.
    if estado_fogos is not None:
        desenhar_fogos(canvas, cores, estado_fogos)

    y_letra = min(altura - 5, 4 + altura_arvore + 5)
    if feliz_natal:
        texto_centralizado(canvas, cores, y_letra, "F E L I Z   N A T A L !", GOLD)
        if y_letra + 1 < altura - 2:
            texto_centralizado(canvas, cores, y_letra + 1,
                               "VICTOR LABZ DESEJA BOAS FESTAS", LIGHT_GREEN)
    else:
        texto_letra_colorido(canvas, cores, y_letra, texto,
                             WHITE if estado_fogos is not None else GOLD,
                             palavra_ativa)

    texto_centralizado(canvas, cores, altura - 2,
                       "FELIZ NATAL DO CALANGO!  @victor.labz", GOLD)

    return "\n".join(montar_linha(canvas[y], cores[y]) for y in range(altura))

# ============================================================
# EXECUÇÃO E LIMPEZA
# ============================================================


def desenhar_tela(tela: str) -> None:
    sys.stdout.write(CURSOR_HOME + tela + CLEAR_REMAINDER)
    sys.stdout.flush()


def esperar_proximo_frame(inicio_frame: float) -> None:
    restante = FPS_FRAME - (time.perf_counter() - inicio_frame)
    if restante > 0:
        time.sleep(restante)


def executar() -> None:
    random.seed()
    pygame_mod = None
    passo = 0
    tempo_inicio = time.perf_counter()
    largura, altura = tamanho_terminal()
    flocos = criar_neve(largura, altura)
    letra = carregar_letra()
    fim_da_letra = calcular_fim_da_letra(letra)

    sys.stdout.write(HIDE_CURSOR)
    sys.stdout.flush()

    try:
        # Contagem regressiva animada: a neve e as luzes continuam em movimento.
        for numero in (3, 2, 1):
            inicio_contagem = time.perf_counter()
            anterior = inicio_contagem
            while time.perf_counter() - inicio_contagem < 1.0:
                inicio_frame = time.perf_counter()
                agora = inicio_frame
                dt = min(0.08, max(0.0, agora - anterior))
                anterior = agora
                largura, altura = tamanho_terminal()
                atualizar_neve(flocos, dt, largura, altura)
                mensagem = f"A magia comeca em {numero}..."
                tela = renderizar(mensagem, passo, flocos,
                                  time.perf_counter() - tempo_inicio)
                desenhar_tela(tela)
                passo += 1
                esperar_proximo_frame(inicio_frame)

        # A música começa somente depois da contagem. O relógio das legendas
        # passa a acompanhar a reprodução do próprio pygame, não o relógio
        # da animação, reduzindo diferenças de inicialização/latência.
        pygame_mod = iniciar_audio()
        inicio_musica = time.perf_counter()
        estado_fogos = novo_estado_fogos()
        ultimo_tempo_musica = 0.0

        if pygame_mod is None:
            duracao_demo = max(10.0, fim_da_letra + 5.0)
        else:
            duracao_demo = float("inf")

        anterior = inicio_musica

        # Música/animação principal.
        while True:
            inicio_frame = time.perf_counter()
            agora = inicio_frame

            if pygame_mod is not None:
                if not pygame_mod.mixer.music.get_busy():
                    break
                posicao_audio_ms = pygame_mod.mixer.music.get_pos()
                if posicao_audio_ms >= 0:
                    tempo_musica = posicao_audio_ms / 1000.0
                else:
                    tempo_musica = max(0.0, agora - inicio_musica)
            else:
                tempo_musica = max(0.0, agora - inicio_musica)
                if tempo_musica >= duracao_demo:
                    break

            dt = min(0.08, max(0.0, agora - anterior))
            anterior = agora
            ultimo_tempo_musica = tempo_musica
            largura, altura = tamanho_terminal()
            atualizar_neve(flocos, dt, largura, altura)

            centro = largura // 2
            altura_arvore = max(5, min(14, altura - 17, (largura - 12) // 2))
            meia_arvore = altura_arvore - 1

            # Fogos agora acompanham os compassos e as entradas da letra
            # enquanto a música está tocando.
            feliz_natal = tempo_musica >= fim_da_letra
            atualizar_fogos(
                estado_fogos, dt, tempo_musica,
                largura, altura, centro, meia_arvore, letra,
                final=feliz_natal
            )

            if feliz_natal:
                frase, palavra_ativa = "FELIZ NATAL!", None
            else:
                frase, palavra_ativa = dados_legenda(tempo_musica, letra)

            tela = renderizar(
                frase, passo, flocos, tempo_musica, estado_fogos,
                palavra_ativa=palavra_ativa,
                feliz_natal=feliz_natal
            )
            desenhar_tela(tela)
            passo += 1
            esperar_proximo_frame(inicio_frame)

        # Grande final: continua a sequência de fogos já sincronizada com a música.
        inicio_final = time.perf_counter()
        anterior = inicio_final

        while True:
            inicio_frame = time.perf_counter()
            agora = time.perf_counter()
            tempo_final = agora - inicio_final
            dt = min(0.06, max(0.0, agora - anterior))
            anterior = agora

            largura, altura = tamanho_terminal()
            atualizar_neve(flocos, dt, largura, altura)
            centro = largura // 2
            altura_arvore = max(5, min(14, altura - 17, (largura - 12) // 2))
            meia_arvore = altura_arvore - 1

            tempo_eventos = ultimo_tempo_musica + tempo_final
            atualizar_fogos(
                estado_fogos, dt, tempo_eventos,
                largura, altura, centro, meia_arvore,
                letra, final=True
            )

            mensagem = "FELIZ NATAL!"
            tela = renderizar(mensagem, passo, flocos, tempo_final,
                              estado_fogos, feliz_natal=True)
            desenhar_tela(tela)
            passo += 1

            if tempo_final >= DURACAO_FINAL:
                break
            esperar_proximo_frame(inicio_frame)

        # Cartão final.
        tela = renderizar("VICTOR LABZ DESEJA UM FELIZ NATAL!", passo,
                          flocos, DURACAO_FINAL, feliz_natal=True)
        desenhar_tela(tela)
        time.sleep(2.0)

    except KeyboardInterrupt:
        pass
    finally:
        if pygame_mod is not None:
            try:
                pygame_mod.mixer.music.stop()
                pygame_mod.mixer.quit()
                pygame_mod.quit()
            except Exception:
                pass
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    executar()
