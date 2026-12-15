import json
import os
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from animacao import core  # noqa: E402
from animacao.cli import main  # noqa: E402
from animacao.server import fazer_handler  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


class TestEasing(unittest.TestCase):
    def test_extremos(self):
        for nome in core.EASINGS:
            self.assertAlmostEqual(core.easing(nome, 0), 0.0, places=6, msg=nome)
            self.assertAlmostEqual(core.easing(nome, 1), 1.0, places=6, msg=nome)

    def test_valores_no_meio(self):
        self.assertEqual(core.easing("linear", 0.5), 0.5)
        self.assertEqual(core.easing("ease-in", 0.5), 0.25)
        self.assertEqual(core.easing("ease-out", 0.5), 0.75)
        self.assertAlmostEqual(core.easing("bounce", 0.5), 0.765625)
        self.assertAlmostEqual(core.easing("elastic", 0.5), 1.015625)

    def test_desconhecido(self):
        with self.assertRaises(core.ErroAnimacao):
            core.easing("gelatina", 0.5)


class TestCena(unittest.TestCase):
    def setUp(self):
        self.cena = core.cena_demo()

    def test_interpolacao_keyframes(self):
        bola = self.cena["trilhas"][0]
        self.assertEqual(core.interpolar(bola, 0)["x"], 40)
        self.assertEqual(core.interpolar(bola, 1)["x"], 200)
        self.assertEqual(core.interpolar(bola, 2)["rotacao"], 360)
        self.assertAlmostEqual(core.interpolar(bola, 0.5)["x"], 162.5)

    def test_propriedade_omitida_herda(self):
        # no keyframe t=1 a bola não declara escala: continua 1
        self.assertEqual(core.interpolar(self.cena["trilhas"][0], 1)["escala"], 1)

    def test_amostrar_fps(self):
        self.assertEqual(len(core.amostrar(self.cena, 12)), 25)
        self.assertEqual(len(core.amostrar(self.cena, 24)), 49)
        with self.assertRaises(core.ErroAnimacao):
            core.amostrar(self.cena, 0)

    def test_folha_exposicao(self):
        folha = core.folha_exposicao(self.cena, 12)
        self.assertEqual(len(folha), 25)
        self.assertEqual(folha[0]["celulas"]["bola"], "●")
        self.assertEqual(folha[12]["celulas"]["bola"], "●")   # t=1s
        self.assertEqual(folha[1]["celulas"]["bola"], "○")

    def test_onion_skin(self):
        vizinhos = core.onion_skin(self.cena, 13, fps=12)
        self.assertEqual(len(vizinhos), 5)
        self.assertEqual([v["delta"] for v in vizinhos], [-2, -1, 0, 1, 2])
        self.assertEqual(len(core.onion_skin(self.cena, 1, fps=12)), 3)

    def test_validacao(self):
        with self.assertRaises(core.ErroAnimacao):
            core.validar_cena({"duracao": 1, "trilhas": []})
        ruim = {"duracao": 1, "trilhas": [{"nome": "x", "keyframes": [
            {"t": 1}, {"t": 0}]}]}
        with self.assertRaises(core.ErroAnimacao):
            core.validar_cena(ruim)

    def test_exemplo_json_igual_demo(self):
        cena = json.loads((RAIZ / "exemplo" / "cena.json").read_text("utf-8"))
        self.assertEqual(core.amostrar(cena, 12), core.amostrar(self.cena, 12))


class TestCaminhada(unittest.TestCase):
    def test_fases_e_pes(self):
        c = core.ciclo_caminhada(0.25)
        self.assertEqual(c["fase_nome"], "descida")
        self.assertEqual(c["juntas"]["pe_d"], [76.0, 132.0])
        self.assertEqual(c["juntas"]["pe_e"], [24.0, 132.0])
        c2 = core.ciclo_caminhada(0.75)
        self.assertEqual(c2["juntas"]["pe_d"], [24.0, 132.0])

    def test_bracos_em_oposicao(self):
        c = core.ciclo_caminhada(0.25)
        # perna direita à frente => mão direita atrás
        self.assertLess(c["juntas"]["mao_d"][0], 50)
        self.assertGreater(c["juntas"]["mao_e"][0], 50)

    def test_fase_circular(self):
        self.assertEqual(core.ciclo_caminhada(1.25)["juntas"],
                         core.ciclo_caminhada(0.25)["juntas"])


class TestExportacaoEDemo(unittest.TestCase):
    def test_svg_smil(self):
        svg = core.exportar_svg(core.cena_demo())
        self.assertIn("<animate", svg)
        self.assertIn('repeatCount="indefinite"', svg)
        self.assertIn("bola", svg)

    def test_css_keyframes(self):
        css = core.exportar_css(core.cena_demo())
        self.assertIn("@keyframes ara806-bola", css)
        self.assertIn("50.0%", css)
        self.assertIn("cubic-bezier", css)  # bounce/elastic aproximados

    def test_demo_valores_fixos(self):
        d = core.demo()
        self.assertEqual(d["quadros_12fps"], 25)
        self.assertEqual(d["quadros_24fps"], 49)
        self.assertEqual(d["amostras_bola"][1]["bola_x"], 162.5)
        self.assertEqual(d["easing_no_meio"]["bounce"], 0.7656)
        self.assertEqual(d["onion_skin_quadro_13"], 5)

    def test_grafico_deterministico(self):
        self.assertEqual(core.grafico_svg(), core.grafico_svg())
        self.assertIn("bounce", core.grafico_svg())

    def test_cli_demo_e_versao(self):
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main(["--version"]), 0)
        self.assertEqual(main(["inexistente"]), 2)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), fazer_handler())
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, caminho):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.porta}{caminho}", timeout=5) as r:
            return r.status, r.read().decode("utf-8")

    def test_health_e_pagina(self):
        status, corpo = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(corpo)["ok"])
        status, pagina = self._get("/")
        self.assertIn("zoótropo", pagina)

    def test_amostrar_e_caminhada(self):
        _, corpo = self._get("/api/amostrar?fps=24")
        self.assertEqual(len(json.loads(corpo)["quadros"]), 49)
        _, corpo = self._get("/api/caminhada?fase=0.25")
        self.assertEqual(json.loads(corpo)["juntas"]["pe_d"], [76.0, 132.0])

    def test_post_amostrar_cena_propria(self):
        dados = json.dumps({"cena": core.cena_demo(), "fps": 12}).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/amostrar", data=dados,
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as r:
            corpo = json.loads(r.read())
        self.assertEqual(len(corpo["quadros"]), 25)
        self.assertEqual(len(corpo["folha"]), 25)


if __name__ == "__main__":
    unittest.main()
