# Victor Labz - Árvore de Natal no terminal, letra sincronizada por timestamp
import os, time, random, shutil, sys, re
from pathlib import Path
try:
    from colorama import init; init()
except ImportError:
    os.system("")

R="\033[0m"; V="\033[92m"; VE="\033[32m"; AM="\033[93m"; VM="\033[91m"
CI="\033[96m"; MG="\033[95m"; AZ="\033[94m"; BR="\033[97m"
MARROM="\033[38;2;139;69;19m"
CORES=[VM,AM,CI,MG,AZ]
ALTURA=13

# Sincronização: tempos em segundos desde o início do MP3
AJUSTE_LEGENDA_SEGUNDOS=0.0   # positivo atrasa as legendas, negativo adianta
COOLDOWN_SEGUNDOS=0.35        # respiro entre uma frase e outra
COMECAR_EM_SEGUNDOS=0.0       # 0 = música do início; p/ Stories no refrão, use 17.41
                              # e inicie o trecho da música exatamente nesse ponto
LETRA=[  # reserva, usada só se não houver letra.lrc ao lado deste arquivo
    (17.41, "Last Christmas, I gave you my heart"),
    (22.22, "But the very next day, you gave it away"),
]

def carregar_lrc():
    """Lê letra.lrc (formato [mm:ss.xx]frase) da mesma pasta, se existir.

    Assim a letra completa fica no arquivo local do Victor, com os
    timestamps da cópia dele, sem precisar editar este código.
    Linhas de metadado ([ti:...], [ar:...]) e comentários (#) são ignorados.
    Uma linha pode ter vários timestamps: [00:17.41][01:02.00]frase
    """
    caminho=Path(__file__).with_name("letra.lrc")
    if not caminho.exists():
        return None
    padrao=re.compile(r"\[(\d+):(\d+(?:[.:]\d+)?)\]")
    linhas=[]
    for bruta in caminho.read_text(encoding="utf-8", errors="ignore").splitlines():
        bruta=bruta.strip()
        if not bruta or bruta.startswith("#"):
            continue
        marcas=list(padrao.finditer(bruta))
        if not marcas:
            continue
        texto=padrao.sub("", bruta).strip()
        if not texto:
            continue
        for m in marcas:
            segundos=int(m.group(1))*60+float(m.group(2).replace(":", "."))
            linhas.append((segundos, texto))
    return sorted(linhas) or None

LETRA=carregar_lrc() or LETRA

random.seed(2026)
DECOR={}
for i in range(ALTURA):
    for j in range(2*i+1):
        r=random.random()
        if (j-i)%8==0: DECOR[(i,j)]="festao"
        elif r<0.10: DECOR[(i,j)]="bolinha"
        elif r<0.5: DECOR[(i,j)]="claro"
        else: DECOR[(i,j)]="escuro"
NEVE=[(random.randrange(22), random.randrange(90)) for _ in range(45)]

def quadro(texto, passo):
    larg=min(shutil.get_terminal_size().columns,100)
    margem=max(0,(larg-(2*ALTURA+1))//2)
    flocos={}
    for (ln,col) in NEVE:
        y=(ln+passo)%22
        x=(col+((passo//3)%3)-1)%larg
        flocos.setdefault(y,set()).add(x)
    def com_neve(texto_linha, y):
        chars=list(texto_linha)
        for x in flocos.get(y,[]):
            if x<len(chars) and chars[x]==" ":
                chars[x]="."
        return BR+"".join(chars)+R if "." in chars else texto_linha
    linhas=[com_neve(" "*larg,0), com_neve(" "*larg,1)]
    linhas.append(com_neve(" "*(margem+ALTURA),2)+AM+"*"+R)
    for i in range(ALTURA):
        s=""
        for j in range(2*i+1):
            tipo=DECOR[(i,j)]
            if (j-i+passo)%6==0:
                s+=CORES[(i+j+passo)%len(CORES)]+"O"+R
            elif tipo=="festao": s+=CI+"~"+R
            elif tipo=="bolinha": s+=CORES[(i*3+j)%len(CORES)]+"o"+R
            elif tipo=="claro": s+=V+"*"+R
            else: s+=VE+"#"+R
        esquerda=com_neve(" "*(margem+ALTURA-i),3+i)
        direita=com_neve(" "*(margem+ALTURA-i),3+i)
        linhas.append(esquerda+s+direita)
    linhas.append(" "*(margem+ALTURA-1)+MARROM+"###"+R)
    linhas.append(" "*(margem+ALTURA-1)+MARROM+"###"+R)
    linhas.append(" "*(margem+ALTURA-7)+VM+"[##]"+R+" "+CI+"[##]"+R+" "+AM+"[##]"+R)
    linhas.append("")
    linhas.append(" "*max(0,(larg-len(texto))//2)+AM+texto+R)
    return "\n".join(linhas)

os.system("cls" if os.name=="nt" else "clear")
print("\033[?25l", end="")
passo=0
for n in [3,2,1]:
    sys.stdout.write("\033[H"+quadro(f"Solta a musica em {n}...", passo)+"\033[J")
    sys.stdout.flush(); passo+=1; time.sleep(1)
try:
    # O relógio já nasce adiantado se COMECAR_EM_SEGUNDOS > 0 (corte do refrão)
    inicio_musica=time.time()-COMECAR_EM_SEGUNDOS
    for idx,(inicio_frase,texto) in enumerate(LETRA):
        fim_frase=(LETRA[idx+1][0] if idx+1<len(LETRA) else inicio_frase+4.0)
        if fim_frase<=COMECAR_EM_SEGUNDOS:
            continue  # frase já passou no ponto onde a gravação começa
        dur=max(0.5,(fim_frase-inicio_frase)-COOLDOWN_SEGUNDOS)
        while time.time()-inicio_musica < inicio_frase+AJUSTE_LEGENDA_SEGUNDOS:
            sys.stdout.write("\033[H"+quadro("", passo)+"\033[J")
            sys.stdout.flush(); passo+=1; time.sleep(0.15)
        inicio=time.time()-max(0.0, COMECAR_EM_SEGUNDOS-inicio_frase)
        while time.time()-inicio<dur:
            frac=min(1,(time.time()-inicio)/(dur*0.9))
            visivel=texto[:int(len(texto)*frac)]
            sys.stdout.write("\033[H"+quadro(visivel, passo)+"\033[J")
            sys.stdout.flush(); passo+=1; time.sleep(0.12)
    inicio=time.time()
    while time.time()-inicio<3:
        sys.stdout.write("\033[H"+quadro("FELIZ NATAL DO CALANGO! @victor.labz", passo)+"\033[J")
        sys.stdout.flush(); passo+=1; time.sleep(0.15)
finally:
    print("\033[?25h")
