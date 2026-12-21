#!/usr/bin/env python3
"""
Bot de previs\u00e3o do tempo para Instagram (@previsaovr).
API: Instagram Login (graph.instagram.com) \u2014 tokens gerados no painel
"Configura\u00e7\u00e3o da API com Login do Instagram".

Modos:
  python bot.py diario   -> card de HOJE (poshtar \u00e0s 8h)
  python bot.py amanha   -> card de AMANH\u00c3 (postar \u00e0s 20h da v\u00e9spera)
  python bot.py semanal  -> card da SEMANA (domingo de manh\u00e3)

Vari\u00e1veis de ambiente (Secrets do GitHub):
  IG_USER_ID      -> ID da conta (mostrado junto do token no painel)
  IG_ACCESS_TOKEN -> token de acesso (60 dias)
  REPO_RAW_BASE   -> ex.: https://raw.githubusercontent.com/SEUUSER/SEUREPO/main
"""
import os
import sys
import time
import datetime
import requests
from PIL import Image, ImageDraw, ImageFont

# ----------------- SUAS CIDADES -----------------
CIDADES = [
    {"nome": "Volta Redonda - RJ", "lat": -22.5202, "lon": -44.1043, "hashtag": "voltaredonda"},
    {"nome": "Porto Real - RJ", "lat": -22.4178, "lon": -44.2906, "hashtag": "portoreal"},
    {"nome": "Barra Mansa - RJ", "lat": -22.5446, "lon": -44.1717, "hashtag": "barramansa"},
    {"nome": "Resende - RJ", "lat": -22.4683, "lon": -44.4467, "hashtag": "resende"},
]
# ------------------------------------------------
# Cidade do post tematico de sexta a noite (previsao de sabado)
ANGRA = {"nome": "Angra dos Reis - RJ", "lat": -23.0067, "lon": -44.3181, "hashtag": "angradosreis"}

W, H = 1080, 1920
DIAS = ["SEG", "TER", "QUA", "QUI", "SEX", "S\u00c1B", "DOM"]
DIAS_LONGO = ["segunda-feira", "ter\u00e7a-feira", "quarta-feira", "quinta-feira",
              "sexta-feira", "s\u00e1bado", "domingo"]
MESES = ["janeiro", "fevereiro", "mar\u00e7o", "abril", "maio", "junho",
         "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def fonte(tam, bold=True):
    nome = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(os.path.join(FONT_DIR, nome), tam)


def tempo_info(code):
    if code == 0: return ("C\u00e9u limpo", (29, 111, 209), (95, 182, 242))
    if code <= 2: return ("Parcialmente nublado", (46, 124, 199), (127, 189, 232))
    if code == 3: return ("Nublado", (78, 100, 120), (142, 163, 181))
    if code <= 48: return ("N\u00e9voa", (93, 112, 127), (159, 178, 191))
    if code <= 57: return ("Chuvisco", (58, 99, 144), (123, 162, 196))
    if code <= 67: return ("Chuva", (44, 79, 116), (94, 133, 171))
    if code <= 77: return ("Neve", (106, 138, 165), (184, 205, 218))
    if code <= 82: return ("Pancadas de chuva", (39, 73, 107), (90, 128, 166))
    return ("Tempestade", (28, 47, 68), (70, 98, 127))


def gradiente(img, c1, c2):
    d = ImageDraw.Draw(img)
    for y in range(H):
        f = y / H
        cor = tuple(int(c1[i] + (c2[i] - c1[i]) * f) for i in range(3))
        d.line([(0, y), (W, y)], fill=cor)


def caixa(img, box, raio, alpha):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle(box, raio, fill=(255, 255, 255, alpha))
    img.alpha_composite(ov)


def centro(dr, texto, y, f, cor=(255, 255, 255)):
    w = dr.textlength(texto, font=f)
    dr.text(((W - w) / 2, y), texto, font=f, fill=cor)


def buscar_previsao(lat, lon):
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
           "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum"
           "&current=temperature_2m,relative_humidity_2m,weather_code"
           "&timezone=America%2FSao_Paulo&forecast_days=7")
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()


def blocos_info(img, dr, itens, y=1180):
    total = len(itens) * 250 - 40
    inicio = (W - total) // 2
    for i, (v, r) in enumerate(itens):
        x = inicio + i * 250
        caixa(img, [x, y, x + 210, y + 180], 22, 40)
        dr = ImageDraw.Draw(img)
        wv = dr.textlength(v, font=fonte(52))
        dr.text((x + (210 - wv) / 2, y + 40), v, font=fonte(52), fill=(255, 255, 255))
        wr = dr.textlength(r, font=fonte(28, False))
        dr.text((x + (210 - wr) / 2, y + 115), r, font=fonte(28, False), fill=(225, 235, 244))
    return ImageDraw.Draw(img)


def volume_diario(d, indice):
    from math import isfinite
    volumes = d.get("daily", {}).get("precipitation_sum") or []
    mm = volumes[indice] if len(volumes) > indice else None
    if isinstance(mm, (int, float)) and not isinstance(mm, bool) and isfinite(mm) and mm >= 50:
        return f"{mm:g}".replace(".", ",")
    return None


def faixa_chuva_24h(img, d, indice):
    mm = volume_diario(d, indice)
    if mm is not None:
        dr = ImageDraw.Draw(img)
        dr.rectangle((0, 60, W, 190), fill=(140, 20, 20))
        centro(dr, "GRANDE VOLUME DE CHUVA", 70, fonte(40))
        centro(dr, f"{mm} mm em 24h", 125, fonte(38))


def card_diario(cidade, d, caminho):
    """Card de HOJE \u2014 postado \u00e0s 8h, com temperatura atual."""
    img = Image.new("RGBA", (W, H))
    cond, c1, c2 = tempo_info(d["current"]["weather_code"])
    gradiente(img, c1, c2)
    dr = ImageDraw.Draw(img)
    hoje = datetime.date.today()
    centro(dr, "PREVIS\u00c3O DE HOJE", 200, fonte(40))
    centro(dr, cidade["nome"].upper(), 280, fonte(74))
    centro(dr, f"{DIAS[hoje.weekday()]}, {hoje.day} de {MESES[hoje.month-1]}", 375, fonte(40, False), (235, 242, 248))
    centro(dr, f"{round(d['current']['temperature_2m'])}\u00b0", 560, fonte(250))
    centro(dr, cond, 900, fonte(54, False))
    maxi = round(d["daily"]["temperature_2m_max"][0])
    mini = round(d["daily"]["temperature_2m_min"][0])
    chuva = d["daily"]["precipitation_probability_max"][0]
    umid = round(d["current"]["relative_humidity_2m"])
    dr = blocos_info(img, dr, [(f"{maxi}\u00b0", "M\u00e1xima"), (f"{mini}\u00b0", "M\u00ednima"),
                               (f"{chuva}%", "Chuva"), (f"{umid}%", "Umidade")])
    centro(dr, "Siga @previsaovr \u2022 todos os dias", 1800, fonte(36), (230, 238, 246))
    faixa_chuva_24h(img, d, 0)
    img.convert("RGB").save(caminho, "PNG")
    return cond, maxi, mini, chuva


def card_amanha(cidade, d, caminho):
    """Card de AMANH\u00c3 \u2014 postado \u00e0s 20h da v\u00e9spera, usa dados do dia seguinte."""
    img = Image.new("RGBA", (W, H))
    cond, c1, c2 = tempo_info(d["daily"]["weather_code"][1])
    # tom levemente mais escuro: clima de "noite anterior"
    c1 = tuple(max(0, c - 35) for c in c1)
    c2 = tuple(max(0, c - 25) for c in c2)
    gradiente(img, c1, c2)
    dr = ImageDraw.Draw(img)
    amanha = datetime.date.today() + datetime.timedelta(days=1)
    centro(dr, "COMO SER\u00c1 AMANH\u00c3?", 200, fonte(40))
    centro(dr, cidade["nome"].upper(), 280, fonte(74))
    centro(dr, f"{DIAS_LONGO[amanha.weekday()].capitalize()}, {amanha.day} de {MESES[amanha.month-1]}",
              375, fonte(40, False), (235, 242, 248))
    maxi = round(d["daily"]["temperature_2m_max"][1])
    mini = round(d["daily"]["temperature_2m_min"][1])
    chuva = d["daily"]["precipitation_probability_max"][1]
    centro(dr, f"{maxi}\u00b0", 540, fonte(230))
    centro(dr, "m\u00e1xima prevista", 850, fonte(40, False), (220, 230, 240))
    centro(dr, cond, 920, fonte(54, False))
    dr = blocos_info(img, dr, [(f"{maxi}\u00b0", "M\u00e1xima"), (f"{mini}\u00b0", "M\u00ednima"),
                               (f"{chuva}%", "Chuva")])
    centro(dr, "Amanh\u00e3 \u00e0s 8h tem atualiza\u00e7\u00e3o \u2022 @previsaovr", 1800, fonte(36), (230, 238, 246))
    faixa_chuva_24h(img, d, 1)
    img.convert("RGB").save(caminho, "PNG")
    return cond, maxi, mini, chuva


def card_semanal(cidade, d, caminho):
    img = Image.new("RGBA", (W, H))
    gradiente(img, (22, 50, 76), (61, 106, 147))
    dr = ImageDraw.Draw(img)
    centro(dr, "PREVIS\u00c3O DA SEMANA", 200, fonte(40))
    centro(dr, cidade["nome"].upper(), 280, fonte(74))
    linhas = []
    for i in range(7):
        dt = datetime.date.fromisoformat(d["daily"]["time"][i])
        cond, _, _ = tempo_info(d["daily"]["weather_code"][i])
        maxi = round(d["daily"]["temperature_2m_max"][i])
        mini = round(d["daily"]["temperature_2m_min"][i])
        chuva = d["daily"]["precipitation_probability_max"][i]
        y = 340 + i * 135
        caixa(img, [60, y, 1020, y + 115], 20, 55 if i == 0 else 25)
        dr = ImageDraw.Draw(img)
        rotulo = "HOJE" if i == 0 else DIAS[dt.weekday()]
        dr.text((95, y + 35), rotulo, font=fonte(42), fill=(255, 255, 255))
        dr.text((300, y + 40), cond, font=fonte(32, False), fill=(225, 235, 244))
        dr.text((800, y + 35), f"{maxi}\u00b0", font=fonte(44), fill=(255, 255, 255))
        dr.text((910, y + 35), f"{mini}\u00b0", font=fonte(44), fill=(180, 200, 216))
        linhas.append(f"{rotulo.title()}: {cond}, {mini}\u00b0\u2013{maxi}\u00b0 (chuva {chuva}%)")
    centro(dr, "Siga @previsaovr \u2022 previs\u00e3o di\u00e1ria", 1800, fonte(30), (230, 238, 246))
    img.convert("RGB").save(caminho, "PNG")
    return linhas


def card_carrossel(cidade, d, caminho, posicao, total):
    """Slide de uma cidade dentro do carrossel diario (postado as 6h30)."""
    img = Image.new("RGBA", (W, H))
    cond, c1, c2 = tempo_info(d["daily"]["weather_code"][0])
    gradiente(img, c1, c2)
    dr = ImageDraw.Draw(img)
    hoje = datetime.date.today()
    centro(dr, "PREVIS\u00c3O DE HOJE", 200, fonte(40))
    centro(dr, cidade["nome"].upper(), 280, fonte(70))
    centro(dr, f"{DIAS[hoje.weekday()]}, {hoje.day} de {MESES[hoje.month-1]}", 375, fonte(38, False), (235, 242, 248))
    maxi = round(d["daily"]["temperature_2m_max"][0])
    mini = round(d["daily"]["temperature_2m_min"][0])
    chuva = d["daily"]["precipitation_probability_max"][0]
    centro(dr, f"{maxi}\u00b0", 540, fonte(250))
    centro(dr, cond, 880, fonte(54, False))
    dr = blocos_info(img, dr, [(f"{maxi}\u00b0", "M\u00e1xima"), (f"{mini}\u00b0", "M\u00ednima"),
                               (f"{chuva}%", "Chuva")])
    centro(dr, f"{posicao}/{total}  \u2022  arrasta para o lado \u2192", 1700, fonte(34), (230, 238, 246))
    centro(dr, "Siga @previsaovr \u2022 todos os dias", 1800, fonte(36), (230, 238, 246))
    img.convert("RGB").save(caminho, "PNG")
    return cond, maxi, mini, chuva


def card_provocacao(caminho):
    """Ultimo slide do carrossel: chamada para engajamento."""
    img = Image.new("RGBA", (W, H))
    gradiente(img, (24, 47, 79), (52, 92, 140))
    dr = ImageDraw.Draw(img)
    centro(dr, "MOSTRE A SUA CIDADE!", 320, fonte(64))
    centro(dr, "Tem foto ou v\u00eddeo do tempo", 470, fonte(40, False), (225, 235, 244))
    centro(dr, "a\u00ed na sua cidade?", 525, fonte(40, False), (225, 235, 244))
    centro(dr, "A GENTE PUBLICA AQUI! \U0001F4F8", 600, fonte(42), (255, 209, 102))
    caixa(img, [140, 760, W - 140, 1120], 36, 45)
    centro(dr, "Manda no Direct \U0001F4E9", 830, fonte(50))
    centro(dr, "sua foto ou v\u00eddeo da", 910, fonte(50))
    centro(dr, "chuva, sol, c\u00e9u ou rua", 990, fonte(50))
    centro(dr, "e a gente compartilha! \U0001F64C", 1070, fonte(46), (255, 209, 102))
    centro(dr, "Salve este post \U0001F4CC", 1300, fonte(46, False), (235, 242, 248))
    centro(dr, "Marque algu\u00e9m da regi\u00e3o", 1380, fonte(46, False), (235, 242, 248))
    centro(dr, "Siga @previsaovr \u2022 todos os dias", 1800, fonte(36), (230, 238, 246))
    img.convert("RGB").save(caminho, "PNG")

def montar_panorama(d):
    """Analisa os proximos 5 dias e devolve (frase_informativa, resumo)."""
    daily = d["daily"]
    codes = daily["weather_code"]
    maxs = daily["temperature_2m_max"]
    mins = daily["temperature_2m_min"]
    chuvas = daily.get("precipitation_probability_max") or [0] * len(codes)
    fim = min(6, len(codes))
    idxs = list(range(1, fim))
    n_janela = len(idxs)
    def conta(cond):
        return sum(1 for i in idxs if cond(i))
    dias_frio = conta(lambda i: maxs[i] < 23 or mins[i] < 14)
    dias_chuva = conta(lambda i: chuvas[i] >= 60)
    dias_chuva_leve = conta(lambda i: 40 <= chuvas[i] < 60)
    dias_calor = conta(lambda i: maxs[i] >= 32)
    dias_sol = conta(lambda i: codes[i] <= 2 and chuvas[i] < 40)
    # Escolhe UMA unica frase informativa, por prioridade
    def plural(n):
        return "dia" if n == 1 else "dias"
    if dias_chuva >= 1:
        frase = f"Prepare o guarda-chuva: {dias_chuva} {plural(dias_chuva)} de chuva pela frente"
    elif dias_frio >= 1:
        frase = f"Ainda teremos mais {dias_frio} {plural(dias_frio)} de frio pela frente"
    elif dias_calor >= 1:
        frase = f"Calor forte chegando: {dias_calor} {plural(dias_calor)} acima de 32 graus"
    elif dias_chuva_leve >= 2:
        frase = f"Pode pintar chuva em {dias_chuva_leve} dias da semana"
    elif dias_sol >= 1:
        frase = f"Sol firme em {dias_sol} {plural(dias_sol)} para aproveitar"
    else:
        frase = "Tempo estavel e sem grandes mudancas nos proximos dias"
    return frase, {
        "frio": dias_frio, "chuva": dias_chuva, "calor": dias_calor,
        "sol": dias_sol, "janela": n_janela,
    }


def quebrar(texto, limite):
    """Quebra um texto em varias linhas com no maximo `limite` caracteres."""
    palavras = texto.split(" ")
    linhas, atual = [], ""
    for pal in palavras:
        teste = (atual + " " + pal).strip()
        if len(teste) <= limite:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = pal
    if atual:
        linhas.append(atual)
    return linhas


def card_panorama(d, frase, caminho):
    """Card do meio-dia: uma frase informativa + chamada para comentario."""
    img = Image.new("RGBA", (W, H))
    gradiente(img, (20, 33, 61), (58, 90, 134))
    dr = ImageDraw.Draw(img)
    centro(dr, "PANORAMA DA SEMANA", 280, fonte(58))
    centro(dr, "Sul Fluminense \u2022 pr\u00f3ximos 5 dias", 370, fonte(38, False), (200, 214, 230))
    # frase informativa em destaque (caixa central)
    caixa(img, [110, 620, W - 110, 1080], 36, 40)
    linhas = quebrar(frase, 24)
    total_alt = len(linhas) * 90
    y = 850 - total_alt // 2
    for ln in linhas:
        centro(dr, ln, y, fonte(64))
        y += 90
    # chamada para comentario
    centro(dr, "Voc\u00ea est\u00e1 gostando do frio", 1300, fonte(48), (255, 209, 102))
    centro(dr, "ou prefere o sol?", 1364, fonte(48), (255, 209, 102))
    cta = quebrar("Conta pra gente aqui nos comentarios!", 26)
    yc = 1440
    for ln in cta:
        centro(dr, ln, yc, fonte(46, False), (235, 242, 248))
        yc += 64
    centro(dr, "Siga @previsaovr \u2022 todos os dias", 1820, fonte(34), (210, 222, 238))
    img.convert("RGB").save(caminho, "PNG")


def card_angra(d, caminho):
    """Post de sexta \u00e0 noite: previs\u00e3o de S\u00c1BADO para Angra dos Reis."""
    img = Image.new("RGBA", (W, H))
    cond, c1, c2 = tempo_info(d["daily"]["weather_code"][1])
    # tom litoraneo: azul-mar mais vivo
    c1 = (8, 78, 110)
    c2 = (20, 140, 180)
    gradiente(img, c1, c2)
    dr = ImageDraw.Draw(img)
    amanha = datetime.date.today() + datetime.timedelta(days=1)
    centro(dr, "VAI PRA ANGRA AMANH\u00c3?", 150, fonte(64))
    centro(dr, "Veja a previs\u00e3o \U0001f440", 250, fonte(44, False), (255, 209, 102))
    centro(dr, "ANGRA DOS REIS", 420, fonte(70))
    centro(dr, f"{DIAS_LONGO[amanha.weekday()].capitalize()}, {amanha.day} de {MESES[amanha.month-1]}",
              510, fonte(38, False), (235, 242, 248))
    maxi = round(d["daily"]["temperature_2m_max"][1])
    mini = round(d["daily"]["temperature_2m_min"][1])
    chuva = d["daily"]["precipitation_probability_max"][1]
    centro(dr, f"{maxi}\u00b0", 640, fonte(230))
    centro(dr, cond, 950, fonte(54, False))
    dr = blocos_info(img, dr, [(f"{maxi}\u00b0", "M\u00e1xima"), (f"{mini}\u00b0", "M\u00ednima"),
                               (f"{chuva}%", "Chuva")])
    centro(dr, "Bom fim de semana! \U0001f3dd\ufe0f  @previsaovr", 1800, fonte(36), (230, 238, 246))
    img.convert("RGB").save(caminho, "PNG")
    return cond, maxi, mini, chuva

def _aguardar_imagem(url_imagem):
    """Aguarda a imagem ficar acessivel no raw.githubusercontent.
    Usa GET + cache-busting para evitar 404 negativo cacheado pelo CDN."""
    for tentativa in range(20):
        try:
            busting = f"{url_imagem}?v={int(time.time())}"
            r = requests.get(busting, timeout=20, allow_redirects=True)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
                return
            print(f"Tentativa {tentativa + 1}: status {r.status_code}")
        except requests.RequestException as e:
            print(f"Tentativa {tentativa + 1}: erro -> {e}")
        time.sleep(8)
    raise RuntimeError(f"Imagem nao ficou acessivel a tempo: {url_imagem}")


def _criar_e_publicar(base, token, dados_container, rotulo):
    """Cria um container de midia, aguarda o processamento e publica."""
    r = requests.post(f"{base}/media", data={**dados_container, "access_token": token},
                      timeout=60)
    if not r.ok:
        print(f"Resposta Instagram /media ({rotulo}):", r.status_code, r.text)
    r.raise_for_status()
    container = r.json()["id"]

    for _ in range(12):
        s = requests.get(f"https://graph.instagram.com/v21.0/{container}",
                         params={"fields": "status_code", "access_token": token},
                         timeout=30).json()
        if s.get("status_code") == "FINISHED":
            break
        time.sleep(5)

    r = requests.post(f"{base}/media_publish", data={
        "creation_id": container, "access_token": token
    }, timeout=60)
    if not r.ok:
        print(f"Resposta Instagram /media_publish ({rotulo}):", r.status_code, r.text)
    r.raise_for_status()
    print(f"Publicado ({rotulo})! ID:", r.json().get("id"))


def publicar_instagram(url_imagem, legenda):
    """Publica no feed via Instagram Login API (graph.instagram.com)."""
    ig_user = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    base = f"https://graph.instagram.com/v21.0/{ig_user}"
    _aguardar_imagem(url_imagem)
    _criar_e_publicar(base, token, {
        "image_url": url_imagem, "caption": legenda, "is_ai_generated": "true"
    }, "feed")


def publicar_story(url_imagem):
    """Publica a mesma imagem como Story (media_type=STORIES)."""
    ig_user = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    base = f"https://graph.instagram.com/v21.0/{ig_user}"
    _aguardar_imagem(url_imagem)
    _criar_e_publicar(base, token, {
        "image_url": url_imagem, "media_type": "STORIES"
    }, "story")


def publicar_carrossel(urls_imagens, legenda):
    """Publica um carrossel (varias imagens num unico post) via Graph API."""
    ig_user = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    base = f"https://graph.instagram.com/v21.0/{ig_user}"
    filhos = []
    for url in urls_imagens:
        _aguardar_imagem(url)
        r = requests.post(f"{base}/media", data={
            "image_url": url, "is_carousel_item": "true", "access_token": token
        }, timeout=60)
        if not r.ok:
            print("Resposta Instagram /media (item):", r.status_code, r.text)
        r.raise_for_status()
        filhos.append(r.json()["id"])
    r = requests.post(f"{base}/media", data={
        "media_type": "CAROUSEL", "is_ai_generated": "true",
        "children": ",".join(filhos),
        "caption": legenda,
        "access_token": token
    }, timeout=60)
    if not r.ok:
        print("Resposta Instagram /media (carrossel):", r.status_code, r.text)
    r.raise_for_status()
    container = r.json()["id"]
    for _ in range(12):
        s = requests.get(f"https://graph.instagram.com/v21.0/{container}",
                         params={"fields": "status_code", "access_token": token},
                         timeout=30).json()
        if s.get("status_code") == "FINISHED":
            break
        time.sleep(5)
    r = requests.post(f"{base}/media_publish", data={
        "creation_id": container, "access_token": token
    }, timeout=60)
    if not r.ok:
        print("Resposta Instagram /media_publish (carrossel):", r.status_code, r.text)
    r.raise_for_status()
    print("Carrossel publicado! ID:", r.json().get("id"))



def gancho_info(locs, data, quando, *, ancora=None, canal=""):
    """Seleciona fatos por impacto; calendário só varia alternativas igualmente úteis."""
    from datetime import date
    from math import isfinite
    def v(c, *keys):
        return next((c[k] for k in keys if isinstance(c.get(k), (int, float))
                     and not isinstance(c[k], bool) and isfinite(c[k])), None)
    def nome(c):
        return c.get("name") or c.get("nome") or c.get("point")
    def fmt(x):
        return f"{x:g}".replace(".", ",")
    try:
        alvo = date.fromisoformat(str(data)[:10]).toordinal()
        noite = int(quando == "amanhã")
        slot = (alvo - noite) * 2 + noite + sum(map(ord, canal))
    except (TypeError, ValueError):
        slot = 0
    fatos = []
    def add(score, c, texto, numero, tema, sub):
        fatos.append((score, c is ancora, {"fala": texto, "numero": numero,
                      "tema": tema, "sub": sub, "local": nome(c)}))
    for c in locs:
        n = nome(c)
        if not n:
            continue
        mx, mn = v(c, "max_c", "max"), v(c, "min_c", "min")
        mm = v(c, "rain_mm", "chuva_mm")
        prob = v(c, "rain_probability_pct", "rain_pct", "prob_chuva")
        raj = v(c, "wind_gust_max_kmh", "gust_kmh", "wind_gust_kmh", "rajada_kmh")
        um = v(c, "relative_humidity_min", "humidity_min_pct", "relative_humidity_min_pct", "umidade_min")
        # Em SP, volume de chuva comum permanece no final; risco tem prioridade.
        if mm is not None and mm >= 50:
            add(95, c, f"{n}: até {fmt(mm)} milímetros de chuva {quando}.", f"{fmt(mm)} mm", "chuva", "GRANDE VOLUME DE CHUVA")
        if raj is not None and raj >= 60 and canal != "sp":
            add(90, c, f"{n}: rajadas de até {fmt(raj)} quilômetros por hora {quando}.", f"{fmt(raj)} km/h", "vento", "RAJADAS PREVISTAS")
        if mm is not None and 10 < mm < 50 and canal != "sp":
            add(78, c, f"{n}: previsão de {fmt(mm)} milímetros de chuva {quando}.", f"{fmt(mm)} mm", "chuva", "CHUVA PREVISTA")
        if prob is not None and 70 <= prob <= 100 and canal != "sp":
            add(70, c, f"{n}: {fmt(prob)} por cento de chance de chuva {quando}.", f"{fmt(prob)}%", "chuva", "CHANCE DE CHUVA")
        if um is not None and 0 <= um <= 30 and canal != "sp":
            add(80, c, f"{n}: umidade pode cair a {fmt(um)} por cento {quando}.", f"{fmt(um)}%", "umidade", "UMIDADE MÍNIMA")
        if mx is not None and mx >= 35:
            add(75, c, f"{n}: máxima de {round(mx)} graus {quando}.", f"{round(mx)}°", "calor", "CALOR PREVISTO")
        if mn is not None and mn <= 8:
            add(76, c, f"{n}: mínima de {round(mn)} graus {quando}.", f"{round(mn)}°", "frio", "MÍNIMA PREVISTA")
        if mx is not None and mn is not None and mx - mn >= 12:
            lo, hi = round(mn), round(mx)
            faixas = (
                f"{n}: de {lo} a {hi} graus {quando}.",
                f"{n}, espere {lo} a {hi} graus {quando}.",
                f"Planeje {quando}: {n}, de {lo} a {hi} graus.",
                f"{n}, mínima de {lo} e máxima de {hi} graus {quando}.",
                f"{quando.capitalize()}: {n}, entre {lo} e {hi} graus.",
                f"{n}: {hi} graus de máxima {quando}; mínima de {lo}.",
                f"Vai sair em {n}? {lo} a {hi} graus {quando}.",
                f"{n}, faixa de {lo} a {hi} graus {quando}.",
                f"{n}: {lo} graus de mínima, {hi} de máxima {quando}.",
                f"Antes de sair: {n}, {lo} a {hi} graus {quando}.",
                f"{n}, temperatura prevista {quando}: {lo} a {hi} graus.",
                f"{n}: diferença de {hi-lo} graus entre mínima e máxima {quando}.",
                f"Organize {quando}: {n}, {lo} a {hi} graus.",
                f"Confira {n}: de {lo} a {hi} graus {quando}.",
                f"{n}, máxima de {hi} graus e mínima de {lo} {quando}.",
                f"Para {quando}, {n}: {lo} a {hi} graus.",
                f"{n}: temperatura entre {lo} e {hi} graus {quando}.",
                f"{n}, de {lo} graus até {hi} {quando}.",
                f"Em {n}, {quando}: de {lo} a {hi} graus.",
                f"{n}, previsão de {lo} a {hi} graus {quando}.",
            )
            add(65, c, faixas[slot % len(faixas)], f"{hi}°", "temperatura", "MÁXIMA PREVISTA")
        if mx is not None:
            hi = round(mx)
            frases = (
                f"{n}: máxima de {hi} graus {quando}.",
                f"{n}, prepare-se para {hi} graus {quando}.",
                f"Vai sair em {n}? Máxima de {hi} graus {quando}.",
                f"{n}: até {hi} graus {quando}.",
                f"Planeje {quando}: {n}, máxima de {hi} graus.",
                f"{quando.capitalize()}, {n} pode chegar a {hi} graus.",
                f"{n}, previsão de até {hi} graus {quando}.",
                f"Antes de sair: {n}, {hi} graus de máxima {quando}.",
                f"{n}: a máxima chega a {hi} graus {quando}.",
                f"Quanto faz em {n} {quando}? Até {hi} graus.",
                f"{n}, máxima prevista {quando}: {hi} graus.",
                f"Em {n}, {quando}, máxima de {hi} graus.",
                f"{n}: prepare o dia para até {hi} graus {quando}.",
                f"Confira {n}: {hi} graus de máxima {quando}.",
                f"{n}, o termômetro pode chegar a {hi} graus {quando}.",
                f"{n}: temperatura máxima prevista de {hi} graus {quando}.",
                f"Para {quando}, {n}: máxima de {hi} graus.",
                f"{n}, até {hi} graus na previsão de {quando}.",
                f"{n}: o dia pode chegar a {hi} graus {quando}.",
                f"Organize {quando}: {n}, até {hi} graus.",
            )
            add(40, c, frases[slot % len(frases)], f"{round(mx)}°", "temperatura", "MÁXIMA PREVISTA")
    if not fatos:
        return {"fala": f"Confira a previsão {quando}.", "tema": "tempo", "numero": "", "sub": "", "local": ""}
    melhor = max(f[0] for f in fatos)
    empatados = [f for f in fatos if f[0] == melhor]
    preferidos = [f for f in empatados if f[1]]
    escolhido = (preferidos or empatados)[(slot // 3) % len(preferidos or empatados)][2]
    return escolhido


def gancho_rotativo(locs, data, quando, *, ancora=None, canal=""):
    return gancho_info(locs, data, quando, ancora=ancora, canal=canal)["fala"]


def engajamento_rotativo(data, quando, local="", canal=""):
    """Um pedido útil por edição, com rodízio independente do gancho."""
    from datetime import date, timedelta
    try:
        dia = date.fromisoformat(str(data)[:10])
    except (ValueError, TypeError):
        dia = date.today()
    noite = quando == "amanhã"
    # Retenção: um CTA contextual; preserva o pedido de compartilhamento noturno.
    if noite:
        return "Manda pra quem vai sair amanhã."

    pub = dia - timedelta(days=int(noite))
    slot = pub.toordinal() * 2 + int(noite) + sum(ord(ch) for ch in canal)
    familias = (
        ("Envie a previsão a quem vai sair.", "Compartilhe com quem mora na região.", "Manda pra quem precisa dessa previsão.", "Envie para quem vai viajar."),
        ("Qual sua cidade? Comente aqui.", "Como está o tempo aí? Comente.", "De qual bairro você nos acompanha?", "Qual cidade quer ver por aqui?"),
        ("Salve para consultar antes de sair.", "Guarde esta previsão para seu dia.", "Salve o boletim para planejar.", "Salve para conferir mais tarde."),
        ("Siga para acompanhar a previsão diária.", "Siga e acompanhe o tempo na região.", "Acompanhe o perfil para novos boletins.", "Siga para conferir a próxima previsão."),
    )
    if local and slot % len(familias) == 0:
        return (f"Envie a previsão para alguém de {local}.",
                f"Manda pra quem mora em {local} conferir a previsão.",
                f"Compartilhe com quem vai sair em {local}.",
                f"Envie para quem conhece alguém de {local}.")[(slot // len(familias)) % 4]
    return familias[slot % len(familias)][(slot // len(familias)) % 4]


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "diario"
    raw_base = os.environ.get("REPO_RAW_BASE", "").rstrip("/")
    hoje = datetime.date.today()
    if modo == "carrossel":
        urls = []
        n = len(CIDADES)
        for i, cidade in enumerate(CIDADES, start=1):
            d = buscar_previsao(cidade["lat"], cidade["lon"])
            arquivo = f"imagens/{cidade['hashtag']}-carrossel-{hoje.isoformat()}.png"
            card_carrossel(cidade, d, arquivo, i, n + 1)
            print(f"Slide gerado: {arquivo}")
            if raw_base:
                urls.append(f"{raw_base}/{arquivo}")
        arquivo_prov = f"imagens/provocacao-carrossel-{hoje.isoformat()}.png"
        card_provocacao(arquivo_prov)
        print(f"Slide gerado: {arquivo_prov}")
        if raw_base:
            urls.append(f"{raw_base}/{arquivo_prov}")
        legenda = ("\u2600\ufe0f Bom dia, Sul Fluminense!\n\n"
                   f"A previs\u00e3o de hoje ({hoje.day}/{hoje.month}) para as principais cidades da regi\u00e3o:\n\n"
                   "\U0001F4CD Volta Redonda \u2022 Porto Real \u2022 Barra Mansa \u2022 Resende\n\n"
                   "Arrasta para o lado para ver a sua cidade \u2192\n"
                   "Faltou a sua cidade? Comenta aqui que a gente inclui! \U0001F447\n\n"
                   "\U0001F4F8 Manda no Direct sua foto ou v\u00eddeo do tempo a\u00ed na sua cidade que a gente publica no perfil! \U0001F64C\n\n"
                   "Siga @previsaovr para receber todos os dias \U0001F4F2\n\n"
                   "#previsaodotempo #sulfluminense #voltaredonda #barramansa #resende #angradosreis #barradopirai #tempovr #clima #rj #bomdia")
        if raw_base and os.environ.get("IG_ACCESS_TOKEN"):
            publicar_carrossel(urls, legenda)
        else:
            print("Sem credenciais \u2014 apenas os slides foram gerados.")
            print("Legenda:\n", legenda)
        return
    if modo == "panorama":
        ref = CIDADES[0]  # Volta Redonda como referencia regional
        d = buscar_previsao(ref["lat"], ref["lon"])
        frase, resumo = montar_panorama(d)
        arquivo = f"imagens/panorama-{hoje.isoformat()}.png"
        card_panorama(d, frase, arquivo)
        print(f"Card panorama gerado: {arquivo}")
        legenda = ("\U0001F4C5 Panorama da semana no Sul Fluminense!\n\n"
                   f"{frase}.\n\n"
                   "E a\u00ed, voc\u00ea est\u00e1 gostando do frio ou j\u00e1 prefere o sol? Comenta aqui pra gente! \U0001F447\n\n"
                   "Siga @previsaovr para o resumo todos os dias \U0001F4F2\n\n"
                   "#previsaodotempo #sulfluminense #voltaredonda #barramansa #resende #angradosreis #tempovr #clima #rj #tempo")
        if raw_base and os.environ.get("IG_ACCESS_TOKEN"):
            url_card = f"{raw_base}/{arquivo}"
            publicar_instagram(url_card, legenda)
        else:
            print("Sem credenciais \u2014 apenas a imagem foi gerada.")
            print("Legenda:\n", legenda)
        return
    for cidade in CIDADES:
        d = buscar_previsao(cidade["lat"], cidade["lon"])
        slug = cidade["hashtag"]
        nome_curto = cidade["nome"].split(" -")[0]
        arquivo = f"imagens/{slug}-{modo}-{hoje.isoformat()}.png"
        if modo == "amanha":
            cond, maxi, mini, chuva = card_amanha(cidade, d, arquivo)
            amanha = hoje + datetime.timedelta(days=1)
            dica = "J\u00e1 deixe o guarda-chuva separado! \u2614" if chuva >= 60 else "Pode planejar o dia tranquilo! \U0001f60e"
            legenda = (f"\U0001f319 Boa noite, {nome_curto}!\n\n"
                       f"Amanh\u00e3 ({DIAS_LONGO[amanha.weekday()]}, {amanha.day}/{amanha.month}):\n"
                       f"{cond} \u2022 M\u00e1x {maxi}\u00b0 / M\u00edn {mini}\u00b0 \u2022 {chuva}% de chance de chuva\n\n"
                       f"{dica}\n\n"
                       f"Amanh\u00e3 \u00e0s 8h tem atualiza\u00e7\u00e3o por aqui \U0001f4f2\n\n"
                       f"#previsaodotempo #{slug} #sulfluminense #tempovr #clima #boanoite")
        elif modo == "angra":
            d_angra = buscar_previsao(ANGRA["lat"], ANGRA["lon"])
            arquivo = f"imagens/{ANGRA['hashtag']}-angra-{hoje.isoformat()}.png"
            cond, maxi, mini, chuva = card_angra(d_angra, arquivo)
            dica = "Leve a capa de chuva! \u2614" if chuva >= 60 else "Bora pra praia! \U0001f30a"
            legenda = ("VAI PRA ANGRA AMANH\u00c3? \U0001f3dd\ufe0f\n\n"
                       "Confere a previs\u00e3o de s\u00e1bado em Angra dos Reis antes de pegar a estrada!\n\n"
                       f"{cond} \u2022 M\u00e1x {maxi}\u00b0 / M\u00edn {mini}\u00b0 \u2022 {chuva}% de chance de chuva\n"
                       f"{dica}\n\n"
                       "Marca a galera da viagem \U0001f447\n\n"
                       "#angradosreis #litoral #fimdesemana #previsaodotempo #sulfluminense #tempovr #rj")
            print(f"Card Angra gerado: {arquivo}")
            if raw_base and os.environ.get("IG_ACCESS_TOKEN"):
                url_card = f"{raw_base}/{arquivo}"
                publicar_instagram(url_card, legenda)
                publicar_story(url_card)
            else:
                print("Sem credenciais \u2014 apenas a imagem foi gerada.")
                print("Legenda:\n", legenda)
            continue
        elif modo == "semanal":
            linhas = card_semanal(cidade, d, arquivo)
            legenda = (f"\U0001f5d3\ufe0f Previs\u00e3o da semana em {cidade['nome']}!\n\n"
                       + "\n".join(linhas)
                       + "\n\nSalve este post e marque algu\u00e9m da cidade! \U0001f4cd"
                       + f"\n\n#previsaodotempo #{slug} #sulfluminense #tempovr #clima #tempo")
        else:
            cond, maxi, mini, chuva = card_diario(cidade, d, arquivo)
            dica = "Leve o guarda-chuva! \u2614" if chuva >= 60 else "Aproveite o dia! \U0001f60e"
            legenda = (f"\u2600\ufe0f Bom dia, {nome_curto}!\n\n"
                       f"Previs\u00e3o de hoje ({hoje.day}/{hoje.month}):\n"
                       f"{cond} \u2022 M\u00e1x {maxi}\u00b0 / M\u00edn {mini}\u00b0 \u2022 {chuva}% de chance de chuva\n\n"
                       f"Vai sair de casa? {dica}\n\n"
                       f"Siga @previsaovr para receber todos os dias \U0001f4f2\n\n"
                       f"#previsaodotempo #{slug} #sulfluminense #tempovr #clima #bomdia")
        if modo in ("diario", "amanha"):
            quando = "amanhã" if modo == "amanha" else "hoje"
            alvo = hoje + datetime.timedelta(days=int(modo == "amanha"))
            volumes = d.get("daily", {}).get("precipitation_sum") or []
            indice = int(modo == "amanha")
            ponto = {"nome": nome_curto, "min": float(mini), "max": float(maxi),
                     "rain_probability_pct": chuva,
                     "rain_mm": volumes[indice] if len(volumes) > indice else None}
            partes = legenda.split("\n\n")
            partes[0] = gancho_rotativo([ponto], alvo.isoformat(), quando, ancora=ponto, canal=slug)
            mm = volume_diario(d, int(modo == "amanha"))
            if mm is not None:
                partes[0] = (f"Se você mora em {nome_curto}, preste atenção! "
                             f"Grande volume de chuva previsto {quando}: até {mm} mm em 24 horas. "
                             "Evite áreas alagadas.")
            partes[-2] = engajamento_rotativo(alvo.isoformat(), quando, nome_curto, slug)
            legenda = "\n\n".join(partes)
        print(f"Card gerado: {arquivo}")
        if raw_base and os.environ.get("IG_ACCESS_TOKEN"):
            url_card = f"{raw_base}/{arquivo}"
            publicar_instagram(url_card, legenda)
            publicar_story(url_card)
        else:
            print("Sem credenciais \u2014 apenas a imagem foi gerada.")
            print("Legenda:\n", legenda)


if __name__ == "__main__":
    main()
