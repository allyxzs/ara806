import argparse
import json
import sys
from pathlib import Path

from . import __version__, core
from .server import servir

AJUDA = """ARA 806 · Animação — o desenho anda quadro a quadro.

Uso: ara806 <comando> [opções]

Comandos:
  demo                     cena fixa offline (valores conferidos)
  amostrar [--fps N]       quadros da cena (12 ou 24 fps clássicos)
             [--arquivo cena.json]
  folha [--fps N]          folha de exposição (timing chart)
  caminhada [--fase F]     ciclo de caminhada procedural (fase 0..1)
  exportar-svg [--saida F] SVG animado (SMIL) da cena
  exportar-css [--saida F] CSS @keyframes da cena
  grafico [ARQUIVO]        gera assets/grafico.svg (ou o caminho dado)
  serve [--porta N]        zoótropo em 127.0.0.1:8060
  --version                versão
  help                     esta ajuda

Sem --arquivo, usa a cena da demo ("A bola e a estrela", 2,0 s).
Nada sai da sua máquina: sem nuvem, sem IA, só matemática de keyframes.
"""


def _cena(arquivo):
    if not arquivo:
        return core.cena_demo()
    return core.validar_cena(json.loads(
        Path(arquivo).read_text(encoding="utf-8")))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    if argv[0] == "--version":
        print(f"ara806 {__version__}")
        return 0
    comando, resto = argv[0], argv[1:]
    p = argparse.ArgumentParser(prog=f"ara806 {comando}")
    try:
        if comando == "demo":
            d = core.demo()
            print(f"ARA 806 · Animação — demo: {d['cena']} "
                  f"({d['duracao_s']:.1f} s, trilhas: "
                  f"{', '.join(d['trilhas'])})")
            print(f"Quadros: {d['quadros_12fps']} a 12 fps · "
                  f"{d['quadros_24fps']} a 24 fps")
            print("Easing no meio do caminho (u=0,5): " + " · ".join(
                f"{k} {v:.4f}" for k, v in d["easing_no_meio"].items()))
            for a in d["amostras_bola"]:
                print(f"  bola t={a['t']:.1f}s x={a['bola_x']:.2f} "
                      f"y={a['bola_y']:.2f} rotação={a['bola_rotacao']:.0f}°")
            print(f"Folha de exposição: {d['folha_exposicao_linhas']} linhas "
                  f"(12 fps) · onion skin do quadro 13: "
                  f"{d['onion_skin_quadro_13']} quadros")
            for c in d["caminhada"]:
                print(f"  caminhada fase {c['fase']:.2f} ({c['fase_nome']}): "
                      f"pé direito {c['juntas']['pe_d']} · "
                      f"pé esquerdo {c['juntas']['pe_e']}")
            print(f"Exportação: SVG animado {d['svg_bytes']} bytes · "
                  f"CSS {d['css_bytes']} bytes")
        elif comando in ("amostrar", "folha"):
            p.add_argument("--fps", type=int, default=12)
            p.add_argument("--arquivo")
            a = p.parse_args(resto)
            cena = _cena(a.arquivo)
            if comando == "amostrar":
                for q in core.amostrar(cena, a.fps):
                    objs = " · ".join(
                        f"{nome} ({o['x']:.1f},{o['y']:.1f}) "
                        f"rot {o['rotacao']:.0f}° esc {o['escala']:.2f} "
                        f"op {o['opacidade']:.2f}"
                        for nome, o in q["objetos"].items())
                    print(f"quadro {q['quadro']:>3} t={q['tempo']:.3f}s  {objs}")
            else:
                nomes = [tr["nome"] for tr in cena["trilhas"]]
                print("quadro  tempo   " + "  ".join(nomes))
                for linha in core.folha_exposicao(cena, a.fps):
                    print(f"{linha['quadro']:>6}  {linha['tempo']:.3f}s  "
                          + "  ".join(linha["celulas"][n].center(len(n))
                                      for n in nomes))
                print("● keyframe · ○ interpolado · — hold (parado)")
        elif comando == "caminhada":
            p.add_argument("--fase", type=float, default=0.25)
            a = p.parse_args(resto)
            c = core.ciclo_caminhada(a.fase)
            print(f"Ciclo de caminhada — fase {c['fase']:.2f} ({c['fase_nome']})")
            for nome, (x, y) in c["juntas"].items():
                print(f"  {nome:<12} ({x:.2f}, {y:.2f})")
        elif comando in ("exportar-svg", "exportar-css"):
            p.add_argument("--arquivo")
            p.add_argument("--saida")
            a = p.parse_args(resto)
            cena = _cena(a.arquivo)
            texto = (core.exportar_svg(cena) if comando == "exportar-svg"
                     else core.exportar_css(cena))
            if a.saida:
                Path(a.saida).write_text(texto, encoding="utf-8")
                print(f"Exportado para {a.saida} "
                      f"({len(texto.encode('utf-8'))} bytes)")
            else:
                print(texto, end="")
        elif comando == "grafico":
            p.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
            a = p.parse_args(resto)
            Path(a.arquivo).parent.mkdir(parents=True, exist_ok=True)
            Path(a.arquivo).write_text(core.grafico_svg(), encoding="utf-8")
            print(f"Gráfico gerado em {a.arquivo}")
        elif comando == "serve":
            p.add_argument("--porta", type=int, default=8060)
            a = p.parse_args(resto)
            servir(a.porta)
        else:
            print(f"Comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
            return 2
    except (core.ErroAnimacao, OSError, ValueError) as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
