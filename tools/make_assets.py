#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Desenha o zoótropo da interface com os dados reais da demo: a bola com
easing bounce e o palito do ciclo de caminhada, quadro a quadro.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "src"))
from animacao import core  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def fonte(caminho, tamanho):
    return ImageFont.truetype(caminho, tamanho)


def palito(d, fase, cx, chao, cor, largura=5):
    j = core.ciclo_caminhada(fase)["juntas"]
    # caixa do núcleo é 100x140; escala p/ ~110px de altura no palco
    def p(nome):
        x, y = j[nome]
        return (cx + (x - 50) * 0.85, chao - (140 - y) * 0.85)
    for a, b in (("ombro", "quadril"), ("ombro", "cotovelo_d"),
                 ("cotovelo_d", "mao_d"), ("ombro", "cotovelo_e"),
                 ("cotovelo_e", "mao_e"), ("quadril", "joelho_d"),
                 ("joelho_d", "pe_d"), ("quadril", "joelho_e"),
                 ("joelho_e", "pe_e")):
        d.line([p(a), p(b)], fill=cor, width=largura)
    hx, hy = p("cabeca")
    d.ellipse([hx - 12, hy - 12, hx + 12, hy + 12], outline=cor, width=largura)


def quadro(i, total=12):
    img = Image.new("RGB", (820, 460), (46, 32, 24))
    d = ImageDraw.Draw(img, "RGBA")
    d.text((410, 26), "ARA 806 · ANIMAÇÃO", font=fonte(SERIF, 30),
           fill=(243, 229, 207), anchor="ma")
    d.text((410, 62), "o zoótropo da oficina — quadro a quadro, sem nuvem",
           font=fonte(MONO, 15), fill=(216, 185, 138), anchor="ma")
    # mesa e tambor
    d.rounded_rectangle([90, 92, 730, 392], 16, fill=(84, 56, 31),
                        outline=(43, 29, 18), width=3)
    d.ellipse([150, 100, 670, 168], fill=(23, 16, 11), outline=(122, 90, 54),
              width=4)
    d.rounded_rectangle([150, 134, 670, 378], 26, fill=(107, 74, 47),
                        outline=(43, 29, 18), width=3)
    # fendas (deslocam com o giro)
    for k in range(14):
        x = 178 + ((k * 36 + i * 12) % 468)
        d.rounded_rectangle([x, 150, x + 9, 202], 4, fill=(18, 11, 6))
    # janela/palco
    d.rounded_rectangle([182, 212, 638, 352], 8, fill=(253, 246, 227),
                        outline=(176, 137, 104), width=4)
    chao = 336
    d.line([(190, chao), (630, chao)], fill=(176, 137, 104), width=3)
    t = i / total * 2.0
    cena = core.cena_demo()
    # papel-cebola: quadros vizinhos translúcidos
    for delta in (-1, 1):
        tv = min(2.0, max(0.0, t + delta / 12))
        b = core.interpolar(cena["trilhas"][0], tv)
        bx, by = 210 + b["x"] * 0.95, 222 + b["y"] * 0.55
        d.ellipse([bx - 15, by - 15, bx + 15, by + 15],
                  fill=(192, 57, 43, 60))
    b = core.interpolar(cena["trilhas"][0], t)
    bx, by = 210 + b["x"] * 0.95, 222 + b["y"] * 0.55
    d.ellipse([bx - 16, by - 16, bx + 16, by + 16], fill=(192, 57, 43))
    d.ellipse([bx - 8, by - 10, bx + 2, by - 1], fill=(255, 220, 205))
    palito(d, (t / 2) % 1, 580, chao, (36, 113, 163))
    d.text((196, 220), f"quadro {i + 1}/12 · t={t:.2f}s · bounce",
           font=fonte(MONO, 14), fill=(74, 50, 32))
    # tira de quadros
    for k in range(12):
        x0 = 182 + k * 38
        cor = (192, 57, 43) if k == i else (203, 178, 127)
        d.rectangle([x0, 356, x0 + 34, 372], fill=(255, 253, 245),
                    outline=cor, width=3 if k == i else 1)
        bk = core.interpolar(cena["trilhas"][0], k / 12 * 2)
        px, py = x0 + 4 + bk["x"] / 400 * 26, 358 + bk["y"] / 240 * 12
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(192, 57, 43))
    d.text((410, 404), "25 quadros a 12 fps · 49 a 24 fps · 127.0.0.1:8060",
           font=fonte(MONO, 16), fill=(232, 207, 159), anchor="ma")
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    quadros = [quadro(i) for i in range(12)]
    quadros[3].save(os.path.join(RAIZ, "assets", "print.png"))
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=110, loop=0)
    print("assets/print.png e assets/demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
