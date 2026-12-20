VICTOR LABZ — CHRISTMAS EDITION V4
===================================

O QUE ESTA VERSÃO FAZ
- A árvore, as luzes, a neve e os fogos continuam animados durante a música.
- Quando a última palavra da letra termina, a legenda é substituída automaticamente
  por uma saudação grande: FELIZ NATAL! VICTOR LABZ DESEJA BOAS FESTAS.
- Os fogos ficam mais intensos a partir desse momento e continuam no encerramento.
- As palavras mantêm as cores semânticas; a palavra sincronizada no instante atual
  também ganha destaque em negrito.

ARQUIVOS
- victor_labz_christmas.py  : apresentação principal.
- last_christmas.mp3        : áudio usado nesta versão.
- last_christmas.lrc        : sincronização por frase (fallback).
- sincronizar_palavras.py   : ferramenta para marcar cada palavra ouvindo a música.
- last_christmas_words.lrc  : será criado pela ferramenta acima; não vem pré-gerado
                              porque os tempos de cada palavra precisam ser marcados
                              na sua audição, não estimados automaticamente.

INSTALAÇÃO (WINDOWS / VS CODE)
1. Extraia o ZIP e abra a pasta no VS Code.
2. No terminal integrado, execute:
       python -m pip install pygame
3. Para sincronizar palavra por palavra, execute primeiro:
       python sincronizar_palavras.py
4. Ouça a música e pressione ESPAÇO exatamente quando cada palavra começar.
   - BACKSPACE desfaz a última marcação.
   - ESC cancela sem substituir arquivos.
   - Ao terminar todas as palavras, o programa cria last_christmas_words.lrc.
5. Depois rode a apresentação:
       python victor_labz_christmas.py

COMO FUNCIONA A SINCRONIZAÇÃO POR PALAVRA
A ferramenta toca last_christmas.mp3 e mostra a próxima palavra da letra.
Cada toque na barra de espaço grava o tempo atual do áudio para aquela palavra.
O resultado usa o formato Enhanced LRC, por exemplo:

[00:17.41]<00:17.41>Last <00:17.95>Christmas, <00:18.40>I <00:18.70>gave

Os tempos acima são apenas um exemplo de formato, não uma transcrição sincronizada.
O arquivo real é criado pelos seus toques durante a reprodução.

DICA DE PRECISÃO
Se você costuma pressionar espaço um pouco depois de ouvir a palavra, edite no
começo de sincronizar_palavras.py:
       COMPENSAR_REACAO_SEGUNDOS = 0.0
Experimente 0.10 ou 0.15 para subtrair esse atraso de reação. Comece com 0.0 e
compare o resultado antes de alterar.

AJUSTE FINO NA APRESENTAÇÃO
No arquivo principal:
       AJUSTE_LEGENDA_SEGUNDOS = 0.0
Positivo atrasa as palavras; negativo adianta. O valor também desloca o momento
em que a saudação final aparece.

FELIZ NATAL AUTOMÁTICO
A saudação aparece assim que acaba a última palavra sincronizada, acrescida de
DURACAO_ULTIMA_PALAVRA (padrão 0.75 s). Se usar somente o LRC tradicional, a
transição é estimada pela duração da animação progressiva da última frase.
A música não é interrompida: a árvore e os fogos continuam até o áudio terminar,
seguindo depois com a sequência final.

OBSERVAÇÃO
Para sincronização mais precisa, use o mesmo MP3 que acompanha o pacote. Se trocar
a gravação, os timestamps da letra e os pontos dos fogos podem não coincidir.
