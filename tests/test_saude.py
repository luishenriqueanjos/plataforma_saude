import json
import threading
from http.server import HTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

import main


def _chamar(caminho):
    servidor = HTTPServer(("127.0.0.1", 0), main.PlataformaHandler)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    try:
        try:
            resp = urlopen(f"http://127.0.0.1:{servidor.server_port}{caminho}")
            return resp.status, json.loads(resp.read())
        except HTTPError as e:
            return e.code, json.loads(e.read())
    finally:
        servidor.shutdown()
        servidor.server_close()


def test_saude_ok_retorna_versao(monkeypatch):
    monkeypatch.setattr(main, "VERSAO", "v1.0.0")
    status, corpo = _chamar("/saude")
    assert status == 200
    assert corpo == {"situacao": "ok", "versao": "v1.0.0"}


def test_saude_banco_indisponivel(monkeypatch):
    def banco_fora():
        raise main.sqlite3.OperationalError("fora do ar")

    monkeypatch.setattr(main, "get_connection", banco_fora)
    status, corpo = _chamar("/saude")
    assert status == 503
    assert corpo == {"erro": "banco_indisponivel"}
