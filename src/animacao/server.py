import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import core
from .web import PAGINA


def fazer_handler():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _json(self, codigo, obj):
            self._enviar(codigo, json.dumps(obj, ensure_ascii=False))

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            try:
                if u.path == "/":
                    self._enviar(200, PAGINA, "text/html; charset=utf-8")
                elif u.path == "/api/health":
                    self._json(200, {"ok": True, "agente": "ARA 806 Animação"})
                elif u.path == "/api/demo":
                    self._json(200, core.demo())
                elif u.path == "/api/amostrar":
                    fps = int(q.get("fps", ["12"])[0])
                    self._json(200, {"fps": fps, "quadros":
                                     core.amostrar(core.cena_demo(), fps)})
                elif u.path == "/api/folha":
                    fps = int(q.get("fps", ["12"])[0])
                    self._json(200, {"fps": fps, "folha": core.folha_exposicao(
                        core.cena_demo(), fps)})
                elif u.path == "/api/caminhada":
                    fase = float(q.get("fase", ["0"])[0])
                    self._json(200, core.ciclo_caminhada(fase))
                elif u.path == "/api/exportar-svg":
                    self._enviar(200, core.exportar_svg(core.cena_demo()),
                                 "image/svg+xml; charset=utf-8")
                elif u.path == "/api/exportar-css":
                    self._enviar(200, core.exportar_css(core.cena_demo()),
                                 "text/css; charset=utf-8")
                else:
                    self._json(404, {"erro": "rota não encontrada"})
            except (ValueError, core.ErroAnimacao) as e:
                self._json(400, {"erro": str(e)})

        def do_POST(self):
            u = urlparse(self.path)
            if u.path != "/api/amostrar":
                return self._json(404, {"erro": "rota não encontrada"})
            try:
                tamanho = int(self.headers.get("Content-Length") or 0)
                if tamanho > 1_000_000:
                    raise core.ErroAnimacao("corpo grande demais")
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
                cena = corpo.get("cena") or core.cena_demo()
                fps = int(corpo.get("fps", 12))
                self._json(200, {"fps": fps,
                                 "quadros": core.amostrar(cena, fps),
                                 "folha": core.folha_exposicao(cena, fps)})
            except (ValueError, core.ErroAnimacao) as e:
                self._json(400, {"erro": str(e)})

        def do_PUT(self):
            self._json(405, {"erro": "método não permitido"})

        do_DELETE = do_PUT
        do_PATCH = do_PUT

    return Handler


def servir(porta=8060):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler())
    print(f"ARA 806 Animação em http://127.0.0.1:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
