"""Render local narrado de Volta Redonda. Sem publicação ou credenciais."""
import argparse
import json
import subprocess
import sys
import wave
from pathlib import Path

INK = "#122E43"
TEAL = "#007F87"
APRESENTADOR = {
    "bira": {"pele": "#A96D49", "camisa": TEAL, "logo": "#ffffff"},
    "bia": {"pele": "#C78359", "camisa": "#F0B94D", "logo": INK},
}
VOZES = {"bira": ("pm_alex:0.82+pm_santa:0.18", "1.04"),
         "bia": ("pf_dora:0.85+af_heart:0.15", "1.02")}

def apresentador_svg(nome):
    """Bira / Bia redesenhados em SVG a partir do elenco.py
    (Manim): 1 unidade = 150 px, cabeça centrada em (260, 230)."""
    c = APRESENTADOR[nome]
    bia = nome == 'bia'
    u, cx, cy = 150, 260, 230
    pele, camisa, cabelo = c['pele'], c['camisa'], '#392D32'
    sw = 8

    def X(x):
        return cx + u * x

    def Y(y):
        return cy - u * (y - 1.5)

    def rect(xc, yc, w, h, r, fill, extra=""):
        return (f'<rect x="{X(xc - w / 2):.1f}" y="{Y(yc + h / 2):.1f}" width="{u * w:.1f}" '
                f'height="{u * h:.1f}" rx="{u * r:.1f}" fill="{fill}" stroke="{INK}" '
                f'stroke-width="{sw}" {extra}/>')

    def circ(x, y, r, fill, extra=""):
        return (f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{u * r:.1f}" fill="{fill}" '
                f'stroke="{INK}" stroke-width="{sw}" {extra}/>')

    cabelo_tras = rect(0, 1.2, 1.95, 2.1, .65, cabelo) if bia else ''
    fios = [(-.57, 2.27, .34), (-.2, 2.42, .4), (.23, 2.41, .37), (.57, 2.22, .3)]
    if bia:
        fios.append((.85, 2.33, .45))
    cab = ''.join(circ(x, y, r, cabelo) for x, y, r in fios)
    if bia:
        cab += (f'<line x1="{X(.61):.1f}" y1="{Y(2.44):.1f}" x2="{X(.88):.1f}" y2="{Y(2.57):.1f}" '
                f'stroke="{TEAL}" stroke-width="14" stroke-linecap="round"/>')
    olhos = ''
    for x in (-.34, .34):
        olhos += (f'<ellipse cx="{X(x):.1f}" cy="{Y(1.55):.1f}" rx="{u * .175:.1f}" ry="{u * .215:.1f}" '
                  f'fill="#ffffff" stroke="{INK}" stroke-width="{sw}"/>')
    pupilas = ''.join(
        f'<g class="pupila"><circle cx="{X(x + .025):.1f}" cy="{Y(1.54):.1f}" r="{u * .085:.1f}" fill="{INK}"/>'
        f'<circle cx="{X(x + .05):.1f}" cy="{Y(1.58):.1f}" r="{u * .025:.1f}" fill="#ffffff"/></g>'
        for x in (-.34, .34))
    palp = ''.join(
        f'<ellipse cx="{X(x):.1f}" cy="{Y(1.55):.1f}" rx="{u * .19:.1f}" ry="{u * .23:.1f}" fill="{pele}"/>'
        f'<line x1="{X(x - .15):.1f}" y1="{Y(1.52):.1f}" x2="{X(x + .15):.1f}" y2="{Y(1.52):.1f}" '
        f'stroke="{INK}" stroke-width="7" stroke-linecap="round"/>' for x in (-.34, .34))
    sob = ''.join(
        f'<line id="ap-sob{lado}" x1="{X(x - .16):.1f}" y1="{Y(1.92):.1f}" x2="{X(x + .16):.1f}" '
        f'y2="{Y(1.95):.1f}" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>'
        for lado, x in (('E', -.34), ('D', .34)))
    # braços: ombro -> mão (o direito da tela é o que aponta pro telão)
    braco = {}
    for lado, s in (('E', -1), ('D', 1)):
        ox, oy, mx, my = X(s * .62), Y(.18), X(s * 1.05), Y(-.73)
        braco[lado] = (f'<g id="ap-braco{lado}"><line x1="{ox:.1f}" y1="{oy:.1f}" x2="{mx:.1f}" y2="{my:.1f}" '
                       f'stroke="{INK}" stroke-width="44" stroke-linecap="round"/>'
                       f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{mx:.1f}" y2="{my:.1f}" '
                       f'stroke="{camisa}" stroke-width="30" stroke-linecap="round"/>'
                       f'{circ(s * 1.05, -.73, .22, pele)}</g>')
    ombro_d = f'{X(.62):.1f} {Y(.18):.1f}'
    mx, my = X(0), Y(1.04)
    return f'''
<svg id="ap-svg" viewBox="0 0 520 700" width="520" height="700" style="overflow:visible" xmlns="http://www.w3.org/2000/svg" data-ombro="{ombro_d}" data-ombro-e="{X(-.62):.1f} {Y(.18):.1f}">
 <g id="ap-corpo">
  {cabelo_tras}
  {braco["E"]}
  {rect(0, -.38, 1.55, 1.65, .32, camisa)}
  <path d="M{X(-.26):.1f} {Y(.42):.1f} L{X(0):.1f} {Y(.12):.1f} L{X(.26):.1f} {Y(.42):.1f}" fill="none" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>
  <text x="{X(.36):.1f}" y="{Y(-.24):.1f}" text-anchor="middle" font-family="BarlowC" font-size="44" fill="{c["logo"]}">{"VR"}</text>
  {braco["D"]}
 </g>
 <g id="ap-cabeca">
  {rect(0, .55, .47, .58, .16, pele)}
  {circ(-.86, 1.45, .18, pele)}{circ(.86, 1.45, .18, pele)}
  {rect(0, 1.5, 1.72, 1.9, .67, pele)}
  {cab}
  {olhos}
  <g id="ap-pupilas">{pupilas}</g>
  <g id="ap-palp" opacity="0">{palp}</g>
  {sob}
  <path d="M{X(.01):.1f} {Y(1.42):.1f} Q{X(.16):.1f} {Y(1.32):.1f} {X(.13):.1f} {Y(1.22):.1f}" fill="none" stroke="#754A38" stroke-width="6" stroke-linecap="round"/>
  <path d="M{mx - 33:.1f} {my - 4:.1f} Q{mx:.1f} {my + 22:.1f} {mx + 33:.1f} {my - 4:.1f}" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>
  <g id="ap-boca" transform="translate({mx:.1f},{my + 4:.1f})">
   <g id="ap-boca-abre"><ellipse cx="0" cy="0" rx="32" ry="26" fill="#5b1f1f" stroke="{INK}" stroke-width="7"/>
    <ellipse cx="0" cy="12" rx="17" ry="8" fill="#c0504d"/></g>
  </g>
 </g>
</svg>'''



def icone_tempo(tema, tamanho=200):
    # SVG vetorial local: não depende de emojis, fontes ou serviços externos.
    nuvem = '<path d="M25 60 Q13 47 30 38 Q35 18 56 28 Q72 10 84 33 Q105 32 103 53 Q101 65 87 65 H35 Q25 65 25 60Z" fill="#dbeafe" stroke="#10263b" stroke-width="4"/>'
    sol = '<g stroke="#facc15" stroke-width="5" stroke-linecap="round"><path d="M60 4v12M60 104v12M4 60h12M104 60h12M20 20l9 9M91 91l9 9M20 100l9-9M91 29l9-9"/></g><circle cx="60" cy="60" r="29" fill="#facc15" stroke="#f59e0b" stroke-width="4"/>'
    term = '<rect x="49" y="12" width="22" height="71" rx="11" fill="white" stroke="#10263b" stroke-width="4"/><circle cx="60" cy="90" r="20" fill="{cor}" stroke="#10263b" stroke-width="4"/><path d="M60 32V91" stroke="{cor}" stroke-width="11" stroke-linecap="round"/><path d="M77 25h10M77 43h10M77 61h10" stroke="white" stroke-width="4" stroke-linecap="round"/>'
    if tema in ("chuva", "temporal", "granizo"):
        desenho = nuvem + '<g class="nu-gotas" stroke="#60a5fa" stroke-width="6" stroke-linecap="round"><path d="M35 78l-7 16M57 78l-7 16M82 78l-7 16M100 78l-7 16"/></g>'
        if tema == "granizo":
            desenho = nuvem + '<g fill="#dbeafe" stroke="#60a5fa" stroke-width="3"><circle cx="32" cy="80" r="6"/><circle cx="55" cy="94" r="7"/><circle cx="78" cy="80" r="6"/><circle cx="97" cy="98" r="5"/></g>'
        if tema == "temporal":
            desenho += '<path d="M61 63L48 87h15L51 111l30-34H65l12-14Z" fill="#facc15" stroke="#10263b" stroke-width="2"/>'
    elif tema == "ciclone":
        desenho = '<g fill="none" stroke="#dbeafe" stroke-width="7" stroke-linecap="round"><path d="M20 38C45 1 101 12 99 51S55 95 42 65S77 37 76 57"/><path d="M100 82C75 119 19 108 21 69S65 25 78 55"/></g>'
    elif tema == "vento":
        desenho = '<g fill="none" stroke="#93c5fd" stroke-width="7" stroke-linecap="round"><path d="M10 37H83q23 0 16-15q-7-12-20-3M10 60h98M10 82h62q22 0 16 15q-7 12-20 4"/></g>'
    elif tema == "umidade":
        desenho = '<path d="M60 8Q25 48 25 73a35 35 0 0 0 70 0Q95 48 60 8Z" fill="#60a5fa" stroke="#dbeafe" stroke-width="4"/><g stroke="white" stroke-width="5"><path d="M45 83l30-30"/><circle cx="47" cy="57" r="7" fill="none"/><circle cx="73" cy="81" r="7" fill="none"/></g>'
    elif tema in ("temperatura", "calor", "frio"):
        desenho = term.format(cor="#60a5fa" if tema == "frio" else "#ef4444" if tema == "calor" else "#f59e0b")
    elif tema == "sol":
        desenho = sol
    elif tema == "seco":
        desenho = nuvem + '<path d="M30 105L92 73" stroke="#facc15" stroke-width="7" stroke-linecap="round"/>'
    else:
        desenho = nuvem
    return f'<svg viewBox="0 0 120 120" width="{tamanho}" height="{tamanho}" style="vertical-align:middle" aria-hidden="true">{desenho}</svg>'




def renderizar(card, mp4, evento, personagem="bia"):
    import re
    import numpy as np
    import cairosvg
    from PIL import Image, ImageDraw, ImageFont
    card, mp4 = Path(card).resolve(), Path(mp4).resolve()
    mp4.parent.mkdir(parents=True, exist_ok=True)
    work = mp4.parent / (mp4.stem + "_estudio")
    work.mkdir(parents=True, exist_ok=True)
    tipo = evento.get("tipo")
    if tipo not in ("chuva", "vento", "calor", "frio"):
        raise ValueError("Fenômeno não identificado")
    cidade = str(evento["cidade_nome"]).split(" - ")[0]
    desc = str(evento["descricao"])
    principal = cidade + ": " + desc
    principal = re.sub(r"(?<=\d)\s*km/h\b", " quilômetros por hora", principal)
    principal = re.sub(r"(?<=\d)\s*mm\b", " milímetros", principal)
    dica = {"chuva": "Não atravesse áreas alagadas.", "vento": "Evite áreas expostas e árvores.",
            "calor": "Hidrate-se.", "frio": "Proteja-se do frio."}[tipo]
    outro="bira" if personagem=="bia" else "bia"
    segunda=dica+" Acompanhe a Defesa Civil. Confira os detalhes na descrição."
    falas=[(personagem,principal),(outro,segunda)]
    fala=" ".join(t for _,t in falas)
    (work/"roteiro.txt").write_text(fala,encoding="utf-8")
    faixas=[]
    sr=None
    for indice,(quem,texto) in enumerate(falas):
        roteiro=work/f"fala_{indice}.txt"; roteiro.write_text(texto,encoding="utf-8")
        voz,speed=VOZES[quem]; arquivo=work/f"voz_{indice}.wav"
        subprocess.run([sys.executable,str(Path(__file__).with_name("voz_kokoro.py")),str(roteiro),
                        "--voz",voz,"--speed",speed,"--gap","0.15","--out",str(arquivo)],check=True)
        with wave.open(str(arquivo)) as w:
            if sr is None: sr=w.getframerate()
            if w.getframerate()!=sr or w.getnchannels()!=1 or w.getsampwidth()!=2:
                raise ValueError("Formatos de voz incompatíveis")
            faixas.append(np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).copy())
    pausa=np.zeros(int(sr*.25),dtype=np.int16)
    troca=(len(faixas[0])+len(pausa))/sr
    samples=np.concatenate([faixas[0],pausa,faixas[1]])
    wav=work/"voz.wav"
    with wave.open(str(wav),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(samples.tobytes())
    samples=samples.astype(float)
    dur=max(15,len(samples)/sr+0.7)
    base=Image.open(card).convert("RGBA").resize((1080,1920))
    icon_svg=icone_tempo(tipo,140).replace("<svg ",'<svg xmlns="http://www.w3.org/2000/svg" ',1)
    icon=Image.open(__import__("io").BytesIO(cairosvg.svg2png(bytestring=icon_svg.encode()))).convert("RGBA")
    base.alpha_composite(icon,(470,1190))
    def quadro(ativo,aberto):
        img=base.copy()
        for quem,x in (("bia",220),("bira",650)):
            svg=apresentador_svg(quem)
            if not aberto or quem!=ativo:
                svg=svg.replace('id="ap-boca-abre"','id="ap-boca-abre" opacity="0"')
            fig=Image.open(__import__("io").BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=210,output_height=283))).convert("RGBA")
            img.alpha_composite(fig,(x,1330))
            ImageDraw.Draw(img).text((x+105,1612),quem.capitalize(),font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",28),fill="white",anchor="mm")
        return img.convert("RGB")
    fechado=quadro(personagem,False)
    fechado.save(work/"fechado.png")
    for quem in ("bia","bira"):
        quadro(quem,True).save(work/f"{quem}_aberto.png")
    # Alterna a boca com a energia do áudio real em blocos de 1/12s.
    # A voz inteira é preservada, inclusive orientações de segurança.
    passos = int(dur*12)
    janela = max(1, sr//12)
    rms = [float(np.sqrt(np.mean(samples[i:i+janela]**2))) for i in range(0,len(samples),janela)]
    limiar = max(300, max(rms,default=0)*0.12)
    seq = work/"frames.txt"
    linhas = []
    for i in range(passos):
        ativo=personagem if i/12<troca else outro
        imagem = f"{ativo}_aberto.png" if i < len(rms) and rms[i] >= limiar else "fechado.png"
        linhas += [f"file '{imagem}'", "duration 0.083333333"]
    linhas.append("file 'fechado.png'")
    seq.write_text("\n".join(linhas)+"\n",encoding="utf-8")
    subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",str(seq),
                    "-i",str(wav),"-map","0:v","-map","1:a","-vf","fps=30,format=yuv420p",
                    "-af","apad","-t",f"{dur:.3f}","-c:v","libx264","-preset","veryfast",
                    "-c:a","aac","-b:a","128k","-movflags","+faststart",str(mp4)],check=True)
    fechado.save(mp4.with_name(mp4.stem+"_CAPA.jpg"),quality=92)
    mp4.with_suffix(".json").write_text(json.dumps({"gancho": fala,"tema": tipo,"personagem": personagem,"personagens":["bia","bira"],
        "duracao_s":round(dur,2),"publication":False},ensure_ascii=False,indent=2),encoding="utf-8")
    return mp4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", required=True)
    ap.add_argument("--personagem", choices=("bira","bia"), default="bia")
    ap.add_argument("--out", default="output/VR_PILOTO.mp4")
    a = ap.parse_args()
    from alerta import card_alerta, CIDADES
    cidade = CIDADES[0]
    e = {"tipo":"chuva","nivel":2,"titulo":"SIMULAÇÃO: CHUVA","descricao":"Exemplo ilustrativo: chuva prevista. Não é um aviso real.",
         "cidade_nome":cidade["nome"]}
    out = Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
    png = out.with_suffix(".png")
    card_alerta(cidade,e,png)
    renderizar(png,out,e,a.personagem)

if __name__ == "__main__":
    main()
