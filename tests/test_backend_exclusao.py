import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import banco  # noqa: E402
import main  # noqa: E402


class TestExclusaoEPersistenciaBanco(unittest.TestCase):
    """Testes de exclusao em cascata, integridade referencial e camada banco.py (T-ARTHUR-S04, DT-01)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_original = main.DB_PATH
        self.db_teste = os.path.join(self.temp_dir.name, "test_exclusao.db")
        main.DB_PATH = self.db_teste
        main.init_db(reset=True)

    def tearDown(self):
        main.DB_PATH = self.db_original
        self.temp_dir.cleanup()

    def test_excluir_treino_cascata_preserva_demais_registros(self):
        """PROJETO.md (Apagamento): remove SERIE, EXERCICIO e TREINO alvo sem afetar outros treinos."""
        # Preparar
        _, criado = main.salvar_novo_treino(
            {
                "data": "2026-11-25",
                "exercicios": [
                    {
                        "nome": "Agachamento",
                        "series": [
                            {"repeticoes": 10, "carga": 60},
                            {"repeticoes": 8, "carga": 70},
                        ],
                    },
                    {
                        "nome": "Leg press",
                        "series": [{"repeticoes": 12, "carga": 100}],
                    },
                ],
            }
        )
        treino_id = criado["id"]

        # Agir
        status, resposta = main.excluir_treino(treino_id)

        # Conferir
        self.assertEqual(status, 200)
        self.assertEqual(resposta["id"], treino_id)
        self.assertEqual(resposta["mensagem"], "Treino excluído com sucesso.")

        conn = main.get_connection()
        try:
            treinos_restantes = conn.execute(
                "SELECT id FROM TREINO ORDER BY id ASC"
            ).fetchall()
            exercicios_orfaos = conn.execute(
                "SELECT id FROM EXERCICIO WHERE treino_id = ?", (treino_id,)
            ).fetchall()
            series_totais = conn.execute("SELECT COUNT(*) FROM SERIE").fetchone()[0]
        finally:
            conn.close()

        # Permanece apenas o treino do seed inicial (1 exercicio, 3 series)
        self.assertEqual([t["id"] for t in treinos_restantes], [1])
        self.assertEqual(exercicios_orfaos, [])
        self.assertEqual(series_totais, 3)

    def test_excluir_e_atualizar_treino_inexistente_retornam_404(self):
        """Retorna 404 Not Found ao tentar editar ou excluir id inexistente."""
        # Preparar / Agir
        st_del, resp_del = main.excluir_treino(9999)
        st_put, resp_put = main.atualizar_treino(
            9999,
            {
                "data": "2026-11-25",
                "exercicios": [
                    {"nome": "Supino reto", "series": [{"repeticoes": 8, "carga": 30}]}
                ],
            },
        )

        # Conferir
        self.assertEqual(st_del, 404)
        self.assertEqual(resp_del["erro"], "Treino não encontrado.")
        self.assertEqual(st_put, 404)
        self.assertEqual(resp_put["erro"], "Treino não encontrado.")

    def test_atualizar_treino_com_exercicios_vazios_recusa_400_e_preserva_dados(self):
        """Valida recusa 400 na edicao sem alterar o treino ja persistido."""
        # Preparar
        antes = main.obter_treinos()[0]

        # Agir
        status, resposta = main.atualizar_treino(
            antes["id"], {"data": "2026-11-25", "exercicios": []}
        )

        # Conferir
        self.assertEqual(status, 400)
        self.assertEqual(resposta["erro"], "Dados incompletos.")
        depois = main.obter_treinos()[0]
        self.assertEqual(depois["data"], antes["data"])
        self.assertEqual(depois["volume_total"], antes["volume_total"])

    def test_evolucao_sem_filtro_e_exercicio_inexistente(self):
        """CA-04.1/CA-04.2: seleciona exercicio mais frequente por padrao e trata ausentes."""
        # Preparar
        for data_sessao, carga in (("2026-11-01", 50), ("2026-11-08", 55)):
            main.salvar_novo_treino(
                {
                    "data": data_sessao,
                    "exercicios": [
                        {
                            "nome": "Agachamento",
                            "series": [{"repeticoes": 10, "carga": carga}],
                        }
                    ],
                }
            )

        # Agir
        padrao = main.obter_evolucao_cargas()
        ausente = main.obter_evolucao_cargas("Exercicio Inexistente")

        # Conferir
        self.assertEqual(padrao["exercicio"], "Agachamento")
        self.assertTrue(padrao["dados_suficientes"])
        self.assertEqual(padrao["resumo"]["variacao_kg"], 5.0)

        self.assertEqual(ausente["total_registros"], 0)
        self.assertFalse(ausente["dados_suficientes"])
        self.assertEqual(ausente["resumo"]["maior_carga"], 0.0)
        self.assertEqual(ausente["pontos"], [])

    def test_limites_metas_desfazer_vazio_e_historico_filtro_invalido(self):
        """Cobre limites superiores de metas, modos invalidos e desfazer sem historico."""
        # Preparar / Agir - metas fora do limite
        st_limite, resp_limite = main.salvar_metas({"agua_ml": 25000, "sono_horas": 8})
        self.assertEqual(st_limite, 400)
        self.assertEqual(resp_limite["erro"], "Meta fora do limite.")

        # Preparar / Agir - progresso com modo invalido e agua acima de 10.000 ml
        st_modo, resp_modo = main.registrar_progresso_meta(
            {"tipo": "agua", "quantidade": 250, "modo": "multiplicar"}
        )
        st_agua, resp_agua = main.registrar_progresso_meta(
            {"tipo": "agua", "quantidade": 12000}
        )
        st_desfazer, resp_desfazer = main.desfazer_progresso_meta({"tipo": "agua"})
        hist_inv = main.obter_historico_metas("passos")

        # Conferir
        self.assertEqual(st_modo, 400)
        self.assertEqual(resp_modo["erro"], "Modo inválido.")
        self.assertEqual(st_agua, 400)
        self.assertEqual(resp_agua["erro"], "Valor inválido.")
        self.assertEqual(st_desfazer, 404)
        self.assertEqual(
            resp_desfazer["erro"], "Nenhum registro recente para desfazer."
        )
        self.assertEqual(hist_inv["registros"], [])
        self.assertEqual(hist_inv["resumo_diario"], [])

    def test_modulo_banco_isolado_e_schema_rnf01(self):
        """DT-01: valida uso direto do modulo banco.py sem acoplamento com HTTPServer."""
        # Preparar
        outro_db = os.path.join(self.temp_dir.name, "direto_banco.db")

        # Agir
        banco.init_db(outro_db, reset=True)
        conn = banco.get_connection(outro_db)
        try:
            treinos = banco.listar_treinos_brutos(conn)
            colunas_usuario = [
                r["name"] for r in conn.execute("PRAGMA table_info(USUARIO)").fetchall()
            ]
        finally:
            conn.close()

        # Conferir
        self.assertEqual(len(treinos), 1)
        self.assertEqual(colunas_usuario, ["id"])


class TestCrudEIntegracaoHTTP(unittest.TestCase):
    """Testes HTTP ponta a ponta para PUT, DELETE, autocomplete e 404 (T-ARTHUR-S04/S05)."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_original = main.DB_PATH
        main.DB_PATH = os.path.join(self.temp_dir.name, "test_crud_http.db")
        main.init_db(reset=True)

        self.server = HTTPServer(("127.0.0.1", 0), main.PlataformaHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        main.DB_PATH = self.db_original
        self.temp_dir.cleanup()

    def _requisitar(self, path, method="GET", payload=None):
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            try:
                return err.code, json.loads(err.read().decode("utf-8"))
            finally:
                err.close()

    def test_http_crud_completo_treinos_e_rotas_auxiliares(self):
        """Exercita POST, GET ultimo-exercicio, GET exercicios, PUT, DELETE e 404."""
        # Preparar - cria treino com dois exercicios
        st_post, criado = self._requisitar(
            "/api/treinos",
            method="POST",
            payload={
                "data": "2026-11-26",
                "exercicios": [
                    {
                        "nome": "Remada curvada",
                        "series": [{"repeticoes": 10, "carga": 40}],
                    }
                ],
            },
        )
        self.assertEqual(st_post, 201)
        treino_id = criado["id"]

        # Agir - consulta rotas auxiliares
        st_ult, ult = self._requisitar(
            "/api/treinos/ultimo-exercicio?nome=Remada%20curvada"
        )
        st_ex, ex_lista = self._requisitar("/api/exercicios")

        # Conferir rotas auxiliares
        self.assertEqual(st_ult, 200)
        self.assertTrue(ult["encontrado"])
        self.assertEqual(ult["volume_total"], 400.0)
        self.assertEqual(st_ex, 200)
        self.assertIn("Remada curvada", ex_lista["exercicios"])

        # Agir - PUT /api/treinos/<id>
        st_put, atualizado = self._requisitar(
            f"/api/treinos/{treino_id}",
            method="PUT",
            payload={
                "data": "2026-11-26",
                "exercicios": [
                    {
                        "nome": "Remada curvada",
                        "series": [{"repeticoes": 12, "carga": 45}],
                    }
                ],
            },
        )
        self.assertEqual(st_put, 200)
        self.assertEqual(atualizado["volume_total"], 540.0)

        # Agir - DELETE /api/treinos/<id> (200) e repeticao (404)
        st_del, excluido = self._requisitar(
            f"/api/treinos/{treino_id}", method="DELETE"
        )
        st_del_404, resp_404 = self._requisitar(
            f"/api/treinos/{treino_id}", method="DELETE"
        )
        st_del_abc, _ = self._requisitar("/api/treinos/abc", method="DELETE")
        st_put_abc, _ = self._requisitar(
            "/api/treinos/abc", method="PUT", payload={"data": "2026-11-26"}
        )

        # Conferir
        self.assertEqual(st_del, 200)
        self.assertEqual(excluido["id"], treino_id)
        self.assertEqual(st_del_404, 404)
        self.assertEqual(resp_404["erro"], "Treino não encontrado.")
        self.assertEqual(st_del_abc, 404)
        self.assertEqual(st_put_abc, 404)

    def test_http_metas_desfazer_e_rotas_desconhecidas_404(self):
        """Exercita POST /api/metas/desfazer via HTTP e 404 em rotas inexistentes."""
        # Preparar
        self._requisitar(
            "/api/metas/progresso",
            method="POST",
            payload={"tipo": "agua", "quantidade": 300},
        )

        # Agir
        st_undo, resp_undo = self._requisitar(
            "/api/metas/desfazer", method="POST", payload={"tipo": "agua"}
        )
        st_undo_vazio, _ = self._requisitar(
            "/api/metas/desfazer", method="POST", payload={"tipo": "agua"}
        )
        st_get_404, resp_get_404 = self._requisitar("/api/inexistente")
        st_post_404, resp_post_404 = self._requisitar(
            "/api/inexistente", method="POST", payload={}
        )

        # Conferir
        self.assertEqual(st_undo, 200)
        self.assertEqual(resp_undo["metas"]["agua"]["progresso_atual"], 0.0)
        self.assertEqual(st_undo_vazio, 404)
        self.assertEqual(st_get_404, 404)
        self.assertEqual(resp_get_404["erro"], "Rota não encontrada.")
        self.assertEqual(st_post_404, 404)
        self.assertEqual(resp_post_404["erro"], "Rota não encontrada.")


if __name__ == "__main__":
    unittest.main()
