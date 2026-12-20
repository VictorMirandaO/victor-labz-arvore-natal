# 🎄 Árvore de Natal em Python — Victor Labz

![Capa da árvore de Natal em Python](capa-arvore-natal-python.jpg)

Uma árvore de Natal animada rodando só no terminal, feita em Python:
neve caindo dos dois lados, bolinhas brilhando, LEDs correndo em espiral,
tronco marrom e a letra da música aparecendo aos poucos, sincronizada
por timestamp.

Projeto do **Victor Labz** ([@victor.labz](https://www.instagram.com/victor.labz)) —
tech, maker e cibersegurança, com projetos reais de bancada. 🦎

## Como rodar

1. Instale o [Python 3](https://www.python.org/downloads/).
2. (Opcional, recomendado no Windows) instale o colorama:

   ```bash
   pip install colorama
   ```

3. Baixe `arvore_com_musica.py` e `letra.lrc` e deixe os dois na mesma pasta.
4. Rode no terminal (maximizado fica mais bonito):

   ```bash
   python arvore_com_musica.py
   ```

## Sincronizando com a sua música

A música **não acompanha** este repositório — cada pessoa usa a própria cópia.

- Edite o arquivo `letra.lrc` e cole as linhas da sua cópia no formato
  `[mm:ss.xx]frase`, uma por linha. O script lê o arquivo sozinho e
  sincroniza a digitação de cada frase com o timestamp, respeitando um
  respiro (cooldown) de 0,35s entre frases.
- No topo do `arvore_com_musica.py` dá pra ajustar:
  - `COMECAR_EM_SEGUNDOS` — `0` toca do início; use o segundo do refrão
    (ex.: `17.41`) pra começar direto nele, ideal pra gravar Stories.
  - `AJUSTE_LEGENDA_SEGUNDOS` — positivo atrasa as legendas, negativo
    adianta. Útil se o seu arquivo de música tiver silêncio extra no começo.
  - `COOLDOWN_SEGUNDOS` — respiro entre uma frase e outra.

Ao rodar, o script faz uma contagem 3, 2, 1: solte a música no zero e a
letra entra junto.

## Crédito

Código feito pelo Victor Labz. Compartilhe à vontade, mantendo o crédito.
Feliz Natal! 🎅


## Por que a música não vem junto?

A música usada no vídeo é "Last Christmas", do Wham!, e ela tem direitos autorais — por isso o MP3 e a letra completa **não** acompanham este repositório. Aqui fica só o código, que é meu. Para rodar igual ao vídeo, coloque sua própria cópia da música e monte seu arquivo de letra sincronizada a partir do modelo `letra.lrc`. No Instagram/TikTok, use a música pela biblioteca da própria plataforma.
