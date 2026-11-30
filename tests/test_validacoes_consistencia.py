import http.client
import json
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer
from pathlib import Path

import pytest

import main

EXEMPLOS_DIR = Path(__file__).resolve().parent.parent / "contrato" / "exemplos"

PAYLOAD_VALIDO = {
    "data": "2026-11-19",
    "exercicio": "Supino reto",
    "series": [{"repeticoes": 10, "carga": 20}],
}


@pytest.fixture(autouse=True)
def banco_isolado(tmp_path, monkeypatch):
    """Banco SQLite limpo e isolado para cada teste (Cap. 12)."""
    monkeypatch.setattr(main, "DB_PATH", str(tmp_path / "teste_consistencia.db"))
    main.init_db(reset=True)


def contar_treinos():
    conn = main.get_connection()
    try:
        return conn.execute("SELECT COUNT(*) FROM TREINO").fetchone()[0]
    finally:
        conn.close()


@pytest.mark.parametrize(
    "data",
    ["abc", "2026-13-01", "2026-02-30", "15/10/2026", "2026-1-5", "20261015"],
)
def test_recusa_data_invalida_e_nao_grava(data):
    """RN-03: a data deve ser real e estar no formato AAAA-MM-DD."""
    # Preparar
    antes = contar_treinos()

    # Agir
    status, resposta = main.salvar_novo_treino({**PAYLOAD_VALIDO, "data": data})

    # Conferir
    assert status == 400
    assert resposta["erro"] == "Dados inválidos."
    assert contar_treinos() == antes


@pytest.mark.parametrize("data", [None, "", "   ", 5])
def test_recusa_data_ausente_ou_nao_texto(data):
    """CA-01.2: data ausente, vazia ou que não é texto vira 400, nunca exceção."""
    # Preparar / Agir
    status, resposta = main.salvar_novo_treino({**PAYLOAD_VALIDO, "data": data})

    # Conferir
    assert status == 400
    assert resposta["erro"] == "Dados incompletos."


def test_recusa_data_invalida_no_modo_multiexercicio():
    """RN-03 também vale para o payload com vários exercícios."""
    # Preparar
    payload = {
        "data": "2026-02-30",
        "exercicios": [{"nome": "Supino", "series": [{"repeticoes": 8, "carga": 40}]}],
    }

    # Agir
    status, resposta = main.salvar_novo_treino(payload)

    # Conferir
    assert status == 400
    assert resposta["erro"] == "Dados inválidos."


def test_atualizar_treino_com_data_invalida_nao_altera_o_treino():
    """RN-03 também vale na edição: o treino existente continua intacto."""
    # Preparar
    _, criado = main.salvar_novo_treino(PAYLOAD_VALIDO)

    # Agir
    status, resposta = main.atualizar_treino(
        criado["id"], {**PAYLOAD_VALIDO, "data": "2026-02-30"}
    )

    # Conferir
    assert status == 400
    assert resposta["erro"] == "Dados inválidos."
    datas = [t["data"] for t in main.obter_treinos() if t["id"] == criado["id"]]
    assert datas == ["2026-11-19"]


@pytest.mark.parametrize("repeticoes", [2.5, "2.5", 0.5])
def test_recusa_repeticoes_nao_inteiras(repeticoes):
    """RN-02: repetições devem ser inteiras (2.5 não é truncado para 2)."""
    # Preparar
    payload = {**PAYLOAD_VALIDO, "series": [{"repeticoes": repeticoes, "carga": 10}]}

    # Agir
    status, resposta = main.salvar_novo_treino(payload)

    # Conferir
    assert status == 400
    assert resposta["erro"] == "Dados inválidos."


@pytest.mark.parametrize("repeticoes", ["nan", "inf", True, None, ""])
def test_recusa_repeticoes_nao_numericas_ou_nao_finitas(repeticoes):
    """RN-02: texto não numérico, NaN, infinito, booleano ou vazio viram 400."""
    # Preparar
    payload = {**PAYLOAD_VALIDO, "series": [{"repeticoes": repeticoes, "carga": 10}]}

    # Agir
    status, _ = main.salvar_novo_treino(payload)

    # Conferir
    assert status == 400


@pytest.mark.parametrize("repeticoes", [10, "10", 10.0, "10.0"])
def test_aceita_repeticoes_inteiras_em_varios_formatos(repeticoes):
    """Compatibilidade: 10, "10" e 10.0 são o mesmo número inteiro de repetições."""
    # Preparar
    payload = {**PAYLOAD_VALIDO, "series": [{"repeticoes": repeticoes, "carga": 20}]}

    # Agir
    status, resposta = main.salvar_novo_treino(payload)

    # Conferir
    assert status == 201
    assert resposta["series"] == [{"repeticoes": 10, "carga": 20.0}]
    assert resposta["volume_total"] == 200.0


def test_percentual_arredonda_meio_para_cima():
    """CA-03.2: 250 ml de 2000 ml = 12,5% -> 13% (o round() do Python daria 12)."""
    # Preparar
    main.salvar_metas({"agua_ml": 2000, "sono_horas": 8})

    # Agir
    _, resposta = main.registrar_progresso_meta({"tipo": "agua", "quantidade": 250})

    # Conferir
    assert resposta["metas"]["agua"]["percentual"] == 13


def test_historico_de_metas_usa_o_mesmo_arredondamento():
    """CA-03.2: o histórico diário mostra os mesmos 13% da tela inicial."""
    # Preparar
    main.salvar_metas({"agua_ml": 2000, "sono_horas": 8})
    main.registrar_progresso_meta({"tipo": "agua", "quantidade": 250})

    # Agir
    historico = main.obter_historico_metas("agua")

    # Conferir
    percentuais = {registro["percentual"] for registro in historico["registros"]}
    assert percentuais == {13}


def test_percentual_com_meta_zero_nao_divide_por_zero():
    """Defesa: meta zerada ou negativa resulta em 0%, nunca em ZeroDivisionError."""
    # Preparar / Agir / Conferir
    assert main._percentual(100, 0) == 0
    assert main._percentual(100, -5) == 0


def test_mensagem_de_erro_de_treino_respeita_exemplo_do_contrato():
    """Contrato: o erro de série incompleta tem exatamente o texto de erro-validacao.json."""
    # Preparar
    esperado = json.loads((EXEMPLOS_DIR / "erro-validacao.json").read_text("utf-8"))
    payload = {**PAYLOAD_VALIDO, "series": [{"repeticoes": 10, "carga": ""}]}

    # Agir
    status, resposta = main.salvar_novo_treino(payload)

    # Conferir
    assert status == 400
    assert resposta == esperado


def test_mensagem_de_erro_de_meta_respeita_exemplo_do_contrato():
    """Contrato: o erro de meta inválida tem exatamente o texto de erro-meta-invalida.json."""
    # Preparar
    esperado = json.loads((EXEMPLOS_DIR / "erro-meta-invalida.json").read_text("utf-8"))

    # Agir
    status, resposta = main.salvar_metas({"agua_ml": 0, "sono_horas": 8})

    # Conferir
    assert status == 400
    assert resposta == esperado


def test_percentual_limitado_a_100():
    """Inspeção de Requisitos n.3: a barra para em 100% e o progresso real continua."""
    # Preparar / Agir
    _, resposta = main.registrar_progresso_meta({"tipo": "agua", "quantidade": 3000})

    # Conferir
    assert resposta["metas"]["agua"]["percentual"] == 100
    assert resposta["metas"]["agua"]["progresso_atual"] == 3000.0


@pytest.fixture
def servidor():
    srv = HTTPServer(("127.0.0.1", 0), main.PlataformaHandler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv.server_port
    srv.shutdown()
    srv.server_close()
    thread.join()


def chamar(porta, metodo, caminho, bruto=None):
    req = urllib.request.Request(
        f"http://127.0.0.1:{porta}{caminho}",
        data=bruto,
        method=metodo,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as erro:
        return erro.code, json.loads(erro.read())


@pytest.mark.parametrize("bruto", [b"", b"nao e json", b"[]", b'"texto"', b"\xff\xfe"])
def test_post_com_corpo_ausente_ou_invalido_retorna_400(servidor, bruto):
    """Corpo vazio, não-JSON ou que não é objeto vira 400, nunca conexão encerrada."""
    # Preparar / Agir
    status, resposta = chamar(servidor, "POST", "/api/treinos", bruto)

    # Conferir
    assert status == 400
    assert resposta["erro"] == "Dados incompletos."


def test_post_com_content_length_invalido_retorna_400(servidor):
    """Cabeçalho Content-Length não numérico não derruba a requisição."""
    # Preparar
    conexao = http.client.HTTPConnection("127.0.0.1", servidor)
    conexao.putrequest("POST", "/api/treinos")
    conexao.putheader("Content-Length", "abc")
    conexao.endheaders()

    # Agir
    resposta = conexao.getresponse()
    corpo = json.loads(resposta.read())
    conexao.close()

    # Conferir
    assert resposta.status == 400
    assert corpo["erro"] == "Dados incompletos."


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [("GET", "/api/treinos"), ("POST", "/api/treinos"), ("DELETE", "/api/treinos/1")],
)
def test_erro_inesperado_retorna_500_e_servidor_continua_de_pe(
    servidor, monkeypatch, metodo, caminho
):
    """Exceção não tratada responde 500 em JSON e a próxima requisição funciona."""

    # Preparar
    def quebrar(*_args):
        raise RuntimeError("falha simulada")

    monkeypatch.setattr(main, "obter_treinos", quebrar)
    monkeypatch.setattr(main, "salvar_novo_treino", quebrar)
    monkeypatch.setattr(main, "excluir_treino", quebrar)
    corpo = b"{}" if metodo == "POST" else None

    # Agir
    status, resposta = chamar(servidor, metodo, caminho, corpo)
    status_seguinte, _ = chamar(servidor, "GET", "/api/metas")

    # Conferir
    assert status == 500
    assert resposta["erro"] == "Erro interno."
    assert status_seguinte == 200
