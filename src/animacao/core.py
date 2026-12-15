"""Núcleo do ARA 806 · Animação — keyframes, easing, amostragem e exportação.

Tudo determinístico e offline, só biblioteca padrão. Uma *cena* é um
dicionário JSON: {"nome", "duracao" (s), "largura", "altura", "trilhas"}.
Cada trilha tem keyframes com tempo ``t`` e propriedades ``x``, ``y``,
``rotacao`` (graus), ``escala`` e ``opacidade``; o ``easing`` de um
keyframe vale para o trecho até o keyframe seguinte.
"""
import math

PROPRIEDADES = ("x", "y", "rotacao", "escala", "opacidade")
PADROES = {"x": 0.0, "y": 0.0, "rotacao": 0.0, "escala": 1.0, "opacidade": 1.0}


class ErroAnimacao(ValueError):
    pass


# ---------------------------------------------------------------- easing
def _linear(u):
    return u


def _ease_in(u):
    return u * u


def _ease_out(u):
    return 1.0 - (1.0 - u) ** 2


def _ease_in_out(u):
    return 2 * u * u if u < 0.5 else 1.0 - ((-2 * u + 2) ** 2) / 2


def _bounce(u):
    """easeOutBounce clássico (a bola que quica e assenta)."""
    n1, d1 = 7.5625, 2.75
    if u < 1 / d1:
        return n1 * u * u
    if u < 2 / d1:
        u -= 1.5 / d1
        return n1 * u * u + 0.75
    if u < 2.5 / d1:
        u -= 2.25 / d1
        return n1 * u * u + 0.9375
    u -= 2.625 / d1
    return n1 * u * u + 0.984375


def _elastic(u):
    """easeOutElastic: passa do ponto e oscila até assentar."""
    if u in (0.0, 1.0):
        return u
    c4 = (2 * math.pi) / 3
    return 2 ** (-10 * u) * math.sin((u * 10 - 0.75) * c4) + 1.0


EASINGS = {
    "linear": _linear,
    "ease-in": _ease_in,
    "ease-out": _ease_out,
    "ease-in-out": _ease_in_out,
    "bounce": _bounce,
    "elastic": _elastic,
}


def easing(nome, u):
    if nome not in EASINGS:
        raise ErroAnimacao(
            f"easing desconhecido: {nome!r} (use {', '.join(EASINGS)})")
    u = min(1.0, max(0.0, float(u)))
    return EASINGS[nome](u)


# ---------------------------------------------------------------- cena
def validar_cena(cena):
    if not isinstance(cena, dict) or not cena.get("trilhas"):
        raise ErroAnimacao("cena precisa de ao menos uma trilha")
    duracao = float(cena.get("duracao") or 0)
    if duracao <= 0:
        raise ErroAnimacao("duracao da cena precisa ser positiva (segundos)")
    for trilha in cena["trilhas"]:
        kfs = trilha.get("keyframes") or []
        if not kfs:
            raise ErroAnimacao(f"trilha {trilha.get('nome')!r} sem keyframes")
        tempos = [float(k["t"]) for k in kfs]
        if tempos != sorted(tempos):
            raise ErroAnimacao(
                f"keyframes da trilha {trilha.get('nome')!r} fora de ordem")
        for k in kfs:
            if not 0 <= float(k["t"]) <= duracao:
                raise ErroAnimacao("keyframe fora da duração da cena")
            easing(k.get("easing", "linear"), 0.0)  # valida o nome
    return cena


def _props(kf, anterior=None):
    base = dict(anterior or PADROES)
    for p in PROPRIEDADES:
        if p in kf:
            base[p] = float(kf[p])
    return base


def interpolar(trilha, t):
    """Propriedades da trilha no instante t (segundos), com easing."""
    kfs = trilha["keyframes"]
    t = float(t)
    if t <= float(kfs[0]["t"]):
        return _props(kfs[0])
    # propriedades acumuladas: keyframe pode omitir o que não muda
    acumuladas = []
    atual = None
    for kf in kfs:
        atual = _props(kf, atual)
        acumuladas.append(atual)
    if t >= float(kfs[-1]["t"]):
        return dict(acumuladas[-1])
    for i in range(len(kfs) - 1):
        t0, t1 = float(kfs[i]["t"]), float(kfs[i + 1]["t"])
        if t0 <= t <= t1:
            u = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            e = easing(kfs[i].get("easing", "linear"), u)
            return {p: acumuladas[i][p] + (acumuladas[i + 1][p]
                                            - acumuladas[i][p]) * e
                    for p in PROPRIEDADES}
    return dict(acumuladas[-1])  # pragma: no cover


def amostrar(cena, fps):
    """Quadros da cena no fps dado (12 e 24 são os clássicos do desenho)."""
    validar_cena(cena)
    fps = int(fps)
    if not 1 <= fps <= 60:
        raise ErroAnimacao("fps precisa estar entre 1 e 60")
    total = int(round(float(cena["duracao"]) * fps))
    quadros = []
    for i in range(total + 1):
        t = i / fps
        quadros.append({
            "quadro": i + 1,
            "tempo": round(t, 4),
            "objetos": {tr["nome"]: {p: round(v, 3)
                                     for p, v in interpolar(tr, t).items()}
                        for tr in cena["trilhas"]},
        })
    return quadros


def folha_exposicao(cena, fps):
    """Folha de exposição (timing chart): ● keyframe, ○ interpolado, — hold."""
    quadros = amostrar(cena, fps)
    marcas_kf = {}
    for tr in cena["trilhas"]:
        marcas_kf[tr["nome"]] = {int(round(float(k["t"]) * fps)) + 1
                                 for k in tr["keyframes"]}
    linhas = []
    anterior = None
    for q in quadros:
        celulas = {}
        for nome, props in q["objetos"].items():
            if q["quadro"] in marcas_kf[nome]:
                celulas[nome] = "●"
            elif anterior and anterior[nome] == props:
                celulas[nome] = "—"
            else:
                celulas[nome] = "○"
        linhas.append({"quadro": q["quadro"], "tempo": q["tempo"],
                       "celulas": celulas})
        anterior = q["objetos"]
    return linhas


def onion_skin(cena, quadro, fps=12, antes=2, depois=2):
    """Quadros vizinhos (papel-cebola) ao redor de um quadro, p/ desenhar."""
    quadros = amostrar(cena, fps)
    if not 1 <= quadro <= len(quadros):
        raise ErroAnimacao(f"quadro {quadro} fora de 1..{len(quadros)}")
    saida = []
    for delta in range(-antes, depois + 1):
        idx = quadro - 1 + delta
        if 0 <= idx < len(quadros):
            q = dict(quadros[idx])
            q["delta"] = delta
            q["fantasma"] = round(1.0 - abs(delta) / (max(antes, depois) + 1), 3)
            saida.append(q)
    return saida


# ------------------------------------------------------- ciclo de caminhada
FASES_CAMINHADA = ("contato", "descida", "passagem", "subida")


def ciclo_caminhada(fase):
    """Personagem-palito procedural: articulações para a fase 0..1 do ciclo.

    Coordenadas numa caixa 100x140 (origem no topo-esquerda, y para baixo).
    Pernas e braços em oposição; quadril sobe e desce duas vezes por ciclo.
    """
    fase = float(fase) % 1.0
    ang = 2 * math.pi * fase
    balanco = math.sin(ang)              # perna direita à frente em fase .25
    sobe_desce = -3.0 * abs(math.cos(ang)) + 1.5
    quadril = (50.0, 78.0 + sobe_desce)
    ombro = (50.0 + 2.0 * math.sin(ang), 42.0 + sobe_desce)
    cabeca = (ombro[0] + 1.0, 28.0 + sobe_desce)

    def perna(sinal):
        # sinal +1: perna da frente no balanço; joelho dobra ao passar
        pe_x = 50.0 + sinal * 26.0 * balanco
        levanta = max(0.0, sinal * math.cos(ang)) * 10.0
        pe = (pe_x, 132.0 - levanta)
        joelho = ((quadril[0] + pe[0]) / 2 + 4.0 + levanta * 0.7,
                  (quadril[1] + pe[1]) / 2)
        return joelho, pe

    def braco(sinal):
        mao = (ombro[0] + sinal * 20.0 * balanco, 76.0 + sobe_desce)
        cotovelo = ((ombro[0] + mao[0]) / 2 - 3.0,
                    (ombro[1] + mao[1]) / 2 + 4.0)
        return cotovelo, mao

    joelho_d, pe_d = perna(+1)
    joelho_e, pe_e = perna(-1)
    cotovelo_d, mao_d = braco(-1)   # braço oposto à perna do mesmo lado
    cotovelo_e, mao_e = braco(+1)
    juntas = {
        "cabeca": cabeca, "ombro": ombro, "quadril": quadril,
        "cotovelo_d": cotovelo_d, "mao_d": mao_d,
        "cotovelo_e": cotovelo_e, "mao_e": mao_e,
        "joelho_d": joelho_d, "pe_d": pe_d,
        "joelho_e": joelho_e, "pe_e": pe_e,
    }
    return {
        "fase": round(fase, 4),
        "fase_nome": FASES_CAMINHADA[int(fase * 4) % 4],
        "juntas": {k: [round(x, 2), round(y, 2)] for k, (x, y) in juntas.items()},
    }


# ---------------------------------------------------------------- exportação
def _fmt(v):
    return f"{v:.3f}".rstrip("0").rstrip(".") or "0"


def exportar_svg(cena, fps=24):
    """SVG animado com SMIL: um círculo por trilha, valores amostrados."""
    validar_cena(cena)
    quadros = amostrar(cena, fps)
    larg = int(cena.get("largura", 400))
    alt = int(cena.get("altura", 240))
    dur = float(cena["duracao"])
    cores = ["#c0392b", "#2471a3", "#1e8449", "#7d3c98", "#b7950b"]
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larg} {alt}" '
        f'width="{larg}" height="{alt}">',
        f'<rect width="{larg}" height="{alt}" fill="#fdf6e3"/>',
    ]
    tempos = ";".join(_fmt(q["tempo"] / dur) for q in quadros)
    for i, tr in enumerate(cena["trilhas"]):
        nome = tr["nome"]
        cx = ";".join(_fmt(q["objetos"][nome]["x"]) for q in quadros)
        cy = ";".join(_fmt(q["objetos"][nome]["y"]) for q in quadros)
        op = ";".join(_fmt(q["objetos"][nome]["opacidade"]) for q in quadros)
        raio = ";".join(_fmt(14 * q["objetos"][nome]["escala"])
                        for q in quadros)
        rot = ";".join(_fmt(q["objetos"][nome]["rotacao"]) for q in quadros)
        cor = cores[i % len(cores)]
        partes.append(
            f'<g opacity="1"><circle r="14" fill="{cor}">'
            f'<animate attributeName="cx" values="{cx}" keyTimes="{tempos}" '
            f'dur="{_fmt(dur)}s" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{cy}" keyTimes="{tempos}" '
            f'dur="{_fmt(dur)}s" repeatCount="indefinite"/>'
            f'<animate attributeName="r" values="{raio}" keyTimes="{tempos}" '
            f'dur="{_fmt(dur)}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{op}" '
            f'keyTimes="{tempos}" dur="{_fmt(dur)}s" repeatCount="indefinite"/>'
            f'</circle>'
            f'<text font-family="monospace" font-size="11" fill="{cor}">'
            f'{nome}<animate attributeName="x" values="{cx}" '
            f'keyTimes="{tempos}" dur="{_fmt(dur)}s" '
            f'repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="{cy}" keyTimes="{tempos}" '
            f'dur="{_fmt(dur)}s" repeatCount="indefinite"/></text>'
            f'<!-- rotacao (graus): {rot} --></g>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"


def exportar_css(cena):
    """CSS @keyframes por trilha, direto dos keyframes (com easing nomeado)."""
    validar_cena(cena)
    dur = float(cena["duracao"])
    mapa = {"linear": "linear", "ease-in": "ease-in", "ease-out": "ease-out",
            "ease-in-out": "ease-in-out",
            "bounce": "cubic-bezier(.28,.84,.42,1)",
            "elastic": "cubic-bezier(.68,-.55,.27,1.55)"}
    linhas = [f"/* ARA 806 · {cena.get('nome', 'cena')} — {dur:g}s */"]
    for tr in cena["trilhas"]:
        nome = tr["nome"].replace(" ", "-")
        linhas.append(f"@keyframes ara806-{nome} {{")
        atual = None
        for kf in tr["keyframes"]:
            atual = _props(kf, atual)
            pct = float(kf["t"]) / dur * 100
            linhas.append(
                f"  {pct:.1f}% {{ transform: translate({_fmt(atual['x'])}px, "
                f"{_fmt(atual['y'])}px) rotate({_fmt(atual['rotacao'])}deg) "
                f"scale({_fmt(atual['escala'])}); "
                f"opacity: {_fmt(atual['opacidade'])}; "
                f"animation-timing-function: "
                f"{mapa[kf.get('easing', 'linear')]}; }}")
        linhas.append("}")
        linhas.append(f".ara806-{nome} {{ animation: ara806-{nome} "
                      f"{dur:g}s infinite; }}")
    return "\n".join(linhas) + "\n"


# ---------------------------------------------------------------- demo
def cena_demo():
    return {
        "nome": "A bola e a estrela",
        "duracao": 2.0, "largura": 400, "altura": 240,
        "trilhas": [
            {"nome": "bola", "keyframes": [
                {"t": 0.0, "x": 40, "y": 40, "rotacao": 0, "escala": 1,
                 "opacidade": 1, "easing": "bounce"},
                {"t": 1.0, "x": 200, "y": 190, "rotacao": 180,
                 "easing": "ease-in-out"},
                {"t": 2.0, "x": 360, "y": 190, "rotacao": 360, "escala": 1.2},
            ]},
            {"nome": "estrela", "keyframes": [
                {"t": 0.0, "x": 360, "y": 50, "rotacao": 0, "escala": 0.2,
                 "opacidade": 0, "easing": "elastic"},
                {"t": 1.0, "x": 320, "y": 60, "rotacao": 90, "escala": 1.4,
                 "opacidade": 1, "easing": "ease-out"},
                {"t": 2.0, "x": 320, "y": 60, "rotacao": 180, "escala": 1.0},
            ]},
        ],
    }


def demo():
    cena = cena_demo()
    q12 = amostrar(cena, 12)
    q24 = amostrar(cena, 24)
    folha = folha_exposicao(cena, 12)
    amostras = []
    for t in (0.0, 0.5, 1.0, 1.5, 2.0):
        bola = interpolar(cena["trilhas"][0], t)
        amostras.append({"t": t, "bola_x": round(bola["x"], 2),
                         "bola_y": round(bola["y"], 2),
                         "bola_rotacao": round(bola["rotacao"], 1)})
    return {
        "cena": cena["nome"],
        "duracao_s": cena["duracao"],
        "trilhas": [tr["nome"] for tr in cena["trilhas"]],
        "quadros_12fps": len(q12),
        "quadros_24fps": len(q24),
        "easing_no_meio": {nome: round(easing(nome, 0.5), 4)
                           for nome in EASINGS},
        "amostras_bola": amostras,
        "folha_exposicao_linhas": len(folha),
        "onion_skin_quadro_13": len(onion_skin(cena, 13, fps=12)),
        "caminhada": [ciclo_caminhada(f) for f in (0.0, 0.25, 0.5, 0.75)],
        "svg_bytes": len(exportar_svg(cena).encode("utf-8")),
        "css_bytes": len(exportar_css(cena).encode("utf-8")),
    }


# ---------------------------------------------------------------- gráfico
def grafico_svg():
    """Curvas de easing + trajetória da bola, gerado pelo próprio código."""
    larg, alt = 820, 460
    cores = {"linear": "#7f8c8d", "ease-in": "#2471a3", "ease-out": "#1e8449",
             "ease-in-out": "#7d3c98", "bounce": "#c0392b",
             "elastic": "#b7950b"}
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larg} {alt}" '
         f'width="{larg}" height="{alt}">',
         f'<rect width="{larg}" height="{alt}" fill="#fdf6e3"/>',
         '<text x="36" y="40" font-family="Georgia,serif" font-size="24" '
         'fill="#4a3220">ARA 806 · Animação — curvas de easing e trajetória</text>']
    # painel das curvas
    x0, y0, w, h = 50, 80, 330, 250
    p.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#fffdf5" '
             'stroke="#b08968"/>')
    for nome, cor in cores.items():
        pts = []
        for i in range(61):
            u = i / 60
            v = easing(nome, u)
            pts.append(f"{x0 + u * w:.1f},{y0 + h - min(max(v, -0.15), 1.2) / 1.2 * h:.1f}")
        p.append(f'<polyline points="{" ".join(pts)}" fill="none" '
                 f'stroke="{cor}" stroke-width="2.5"/>')
    for i, (nome, cor) in enumerate(cores.items()):
        y = y0 + h + 24 + i * 18
        p.append(f'<rect x="{x0}" y="{y - 10}" width="14" height="4" fill="{cor}"/>'
                 f'<text x="{x0 + 22}" y="{y}" font-family="monospace" '
                 f'font-size="13" fill="#4a3220">{nome} '
                 f'({easing(nome, 0.5):.3f} no meio)</text>')
    # painel da trajetória
    cena = cena_demo()
    x0, y0, w, h = 440, 80, 330, 250
    p.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#fffdf5" '
             'stroke="#b08968"/>')
    p.append(f'<text x="{x0}" y="{y0 - 10}" font-family="monospace" '
             'font-size="13" fill="#4a3220">trajetória da bola (24 fps)</text>')
    for q in amostrar(cena, 24):
        b = q["objetos"]["bola"]
        cx = x0 + b["x"] / 400 * w
        cy = y0 + b["y"] / 240 * h
        r = 4 + 5 * b["escala"] / 1.2
        p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" '
                 'fill="#c0392b" fill-opacity="0.45"/>')
    for nome in ("bola", "estrela"):
        for kf in next(tr for tr in cena["trilhas"]
                       if tr["nome"] == nome)["keyframes"]:
            cx = x0 + kf["x"] / 400 * w
            cy = y0 + kf["y"] / 240 * h
            p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5" fill="none" '
                     'stroke="#4a3220" stroke-width="2"/>')
    p.append(f'<text x="{x0}" y="{y0 + h + 24}" font-family="monospace" '
             'font-size="13" fill="#4a3220">○ keyframe · ● quadro amostrado</text>')
    p.append(f'<text x="36" y="{alt - 18}" font-family="monospace" '
             'font-size="12" fill="#8a6d4b">127.0.0.1:8060 · 100% local · '
             'demo: 2,0 s · 25 quadros a 12 fps · 49 a 24 fps</text>')
    p.append("</svg>")
    return "\n".join(p) + "\n"
