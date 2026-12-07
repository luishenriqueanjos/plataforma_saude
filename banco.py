"""Camada de persistencia e consultas SQLite da Plataforma Saude (DT-01)."""

import os
import sqlite3
from datetime import date

ESQUEMA_SQL = """
CREATE TABLE IF NOT EXISTS USUARIO (
    id INTEGER PRIMARY KEY AUTOINCREMENT
);

CREATE TABLE IF NOT EXISTS TREINO (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    data TEXT NOT NULL,
    FOREIGN KEY (usuario_id) REFERENCES USUARIO(id)
);

CREATE TABLE IF NOT EXISTS EXERCICIO (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    treino_id INTEGER NOT NULL,
    nome TEXT NOT NULL,
    FOREIGN KEY (treino_id) REFERENCES TREINO(id)
);

CREATE TABLE IF NOT EXISTS SERIE (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exercicio_id INTEGER NOT NULL,
    repeticoes INTEGER NOT NULL,
    carga REAL NOT NULL,
    FOREIGN KEY (exercicio_id) REFERENCES EXERCICIO(id)
);

CREATE TABLE IF NOT EXISTS META (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    tipo TEXT NOT NULL,
    valor_diario REAL NOT NULL,
    progresso_atual REAL NOT NULL DEFAULT 0,
    FOREIGN KEY (usuario_id) REFERENCES USUARIO(id)
);

CREATE TABLE IF NOT EXISTS META_HISTORICO (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    data TEXT NOT NULL,
    tipo TEXT NOT NULL,
    quantidade REAL NOT NULL,
    valor_acumulado REAL NOT NULL,
    meta_diaria REAL NOT NULL,
    modo TEXT NOT NULL,
    FOREIGN KEY (usuario_id) REFERENCES USUARIO(id)
);
"""


def get_connection(db_path):
    """Abre uma conexao SQLite configurada com Row factory."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def verificar_conexao(conn):
    """Executa consulta minima para validar disponibilidade do banco."""
    conn.execute("SELECT 1")


def inicializar_esquema_e_seed(conn):
    """Cria tabelas, garante colunas migradas e insere dados sinteticos iniciais."""
    cur = conn.cursor()
    cur.executescript(ESQUEMA_SQL)

    colunas = [row["name"] for row in cur.execute("PRAGMA table_info(META)").fetchall()]
    if "progresso_atual" not in colunas:
        cur.execute(
            "ALTER TABLE META ADD COLUMN progresso_atual REAL NOT NULL DEFAULT 0"
        )

    user = cur.execute("SELECT id FROM USUARIO WHERE id = 1").fetchone()
    if not user:
        cur.execute("INSERT INTO USUARIO (id) VALUES (1)")

    count = cur.execute("SELECT COUNT(*) as total FROM TREINO").fetchone()["total"]
    if count == 0:
        cur.execute("INSERT INTO TREINO (usuario_id, data) VALUES (1, '2026-10-15')")
        treino_id = cur.lastrowid
        cur.execute(
            "INSERT INTO EXERCICIO (treino_id, nome) VALUES (?, ?)",
            (treino_id, "Supino reto"),
        )
        exercicio_id = cur.lastrowid
        for _ in range(3):
            cur.execute(
                "INSERT INTO SERIE (exercicio_id, repeticoes, carga) VALUES (?, 10, 20.0)",
                (exercicio_id,),
            )

    count_metas = cur.execute("SELECT COUNT(*) as total FROM META").fetchone()["total"]
    if count_metas == 0:
        cur.execute(
            "INSERT INTO META (usuario_id, tipo, valor_diario, progresso_atual) VALUES (1, 'agua', 2000.0, 0.0)"
        )
        cur.execute(
            "INSERT INTO META (usuario_id, tipo, valor_diario, progresso_atual) VALUES (1, 'sono', 8.0, 0.0)"
        )

    count_hist = cur.execute("SELECT COUNT(*) as total FROM META_HISTORICO").fetchone()[
        "total"
    ]
    if count_hist == 0:
        metas_existentes = cur.execute(
            "SELECT tipo, valor_diario, progresso_atual FROM META WHERE usuario_id = 1 AND progresso_atual > 0"
        ).fetchall()
        hoje = date.today().isoformat()
        for m in metas_existentes:
            modo_padrao = "definir" if m["tipo"] == "sono" else "somar"
            cur.execute(
                """
                INSERT INTO META_HISTORICO (usuario_id, data, tipo, quantidade, valor_acumulado, meta_diaria, modo)
                VALUES (1, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hoje,
                    m["tipo"],
                    float(m["progresso_atual"]),
                    float(m["progresso_atual"]),
                    float(m["valor_diario"]),
                    modo_padrao,
                ),
            )

    conn.commit()


def init_db(db_path, reset=False):
    """Inicializa o arquivo SQLite em db_path, opcionalmente recriando do zero."""
    if reset and os.path.exists(db_path):
        os.remove(db_path)

    conn = get_connection(db_path)
    try:
        inicializar_esquema_e_seed(conn)
    finally:
        conn.close()


def _inserir_exercicios_e_series(cur, treino_id, exercicios_validados):
    """Insere exercicios e series de um treino e retorna resumo estruturado."""
    for ex in exercicios_validados:
        cur.execute(
            "INSERT INTO EXERCICIO (treino_id, nome) VALUES (?, ?)",
            (treino_id, ex["nome"]),
        )
        exercicio_id = cur.lastrowid
        for s in ex["series"]:
            cur.execute(
                "INSERT INTO SERIE (exercicio_id, repeticoes, carga) VALUES (?, ?, ?)",
                (exercicio_id, s["repeticoes"], s["carga"]),
            )


def listar_treinos_brutos(conn):
    """Retorna os treinos do usuario 1 com exercicios e series em ordem decrescente."""
    cur = conn.cursor()
    treinos_rows = cur.execute(
        "SELECT id, data FROM TREINO WHERE usuario_id = 1 ORDER BY data DESC, id DESC"
    ).fetchall()

    treinos = []
    for t in treinos_rows:
        ex_rows = cur.execute(
            "SELECT id, nome FROM EXERCICIO WHERE treino_id = ? ORDER BY id ASC",
            (t["id"],),
        ).fetchall()
        if not ex_rows:
            continue

        exercicios = []
        for ex in ex_rows:
            series_rows = cur.execute(
                "SELECT repeticoes, carga FROM SERIE WHERE exercicio_id = ? ORDER BY id ASC",
                (ex["id"],),
            ).fetchall()
            exercicios.append(
                {
                    "nome": ex["nome"],
                    "series": [
                        {"repeticoes": s["repeticoes"], "carga": s["carga"]}
                        for s in series_rows
                    ],
                }
            )
        treinos.append({"id": t["id"], "data": t["data"], "exercicios": exercicios})
    return treinos


def inserir_treino(conn, data_treino, exercicios_validados):
    """Persiste um novo treino com seus exercicios e series e retorna o id gerado."""
    cur = conn.cursor()
    cur.execute("INSERT INTO TREINO (usuario_id, data) VALUES (1, ?)", (data_treino,))
    treino_id = cur.lastrowid
    _inserir_exercicios_e_series(cur, treino_id, exercicios_validados)
    conn.commit()
    return treino_id


def atualizar_treino_db(conn, treino_id, data_treino, exercicios_validados):
    """Atualiza data, exercicios e series de um treino; retorna False se nao existir."""
    cur = conn.cursor()
    existente = cur.execute(
        "SELECT id FROM TREINO WHERE id = ? AND usuario_id = 1", (treino_id,)
    ).fetchone()
    if not existente:
        return False

    cur.execute(
        "UPDATE TREINO SET data = ? WHERE id = ? AND usuario_id = 1",
        (data_treino, treino_id),
    )
    ex_antigos = cur.execute(
        "SELECT id FROM EXERCICIO WHERE treino_id = ?", (treino_id,)
    ).fetchall()
    for ex_row in ex_antigos:
        cur.execute("DELETE FROM SERIE WHERE exercicio_id = ?", (ex_row["id"],))
    cur.execute("DELETE FROM EXERCICIO WHERE treino_id = ?", (treino_id,))
    _inserir_exercicios_e_series(cur, treino_id, exercicios_validados)
    conn.commit()
    return True


def excluir_treino_db(conn, treino_id):
    """Remove fisicamente treino, exercicios e series vinculados; False se ausente."""
    cur = conn.cursor()
    existente = cur.execute(
        "SELECT id FROM TREINO WHERE id = ? AND usuario_id = 1", (treino_id,)
    ).fetchone()
    if not existente:
        return False

    ex_rows = cur.execute(
        "SELECT id FROM EXERCICIO WHERE treino_id = ?", (treino_id,)
    ).fetchall()
    for ex_row in ex_rows:
        cur.execute("DELETE FROM SERIE WHERE exercicio_id = ?", (ex_row["id"],))
    cur.execute("DELETE FROM EXERCICIO WHERE treino_id = ?", (treino_id,))
    cur.execute("DELETE FROM TREINO WHERE id = ? AND usuario_id = 1", (treino_id,))
    conn.commit()
    return True


def buscar_ultimo_exercicio(conn, nome_exercicio):
    """Busca a sessao mais recente do exercicio informado ou retorna None."""
    cur = conn.cursor()
    row = cur.execute(
        """
        SELECT t.id AS treino_id, t.data AS data, e.id AS exercicio_id, e.nome AS nome
        FROM EXERCICIO e
        JOIN TREINO t ON t.id = e.treino_id
        WHERE t.usuario_id = 1 AND LOWER(TRIM(e.nome)) = LOWER(TRIM(?))
        ORDER BY t.data DESC, t.id DESC, e.id DESC
        LIMIT 1
        """,
        (nome_exercicio,),
    ).fetchone()
    if not row:
        return None

    series_rows = cur.execute(
        "SELECT repeticoes, carga FROM SERIE WHERE exercicio_id = ? ORDER BY id ASC",
        (row["exercicio_id"],),
    ).fetchall()
    return {
        "treino_id": row["treino_id"],
        "data": row["data"],
        "nome": row["nome"],
        "series": [
            {"repeticoes": int(s["repeticoes"]), "carga": float(s["carga"])}
            for s in series_rows
        ],
    }


def listar_nomes_exercicios(conn):
    """Retorna os nomes nao vazios de exercicios ja registrados pelo usuario 1."""
    rows = conn.execute(
        """
        SELECT DISTINCT TRIM(e.nome) AS nome
        FROM EXERCICIO e
        JOIN TREINO t ON t.id = e.treino_id
        WHERE t.usuario_id = 1 AND TRIM(e.nome) != ''
        """
    ).fetchall()
    return [r["nome"] for r in rows]


def listar_series_evolucao(conn):
    """Retorna todas as series ordenadas cronologicamente para calculo de evolucao."""
    return conn.execute(
        """
        SELECT
            t.id AS treino_id,
            t.data AS data,
            e.id AS exercicio_id,
            e.nome AS exercicio,
            s.repeticoes AS repeticoes,
            s.carga AS carga
        FROM TREINO t
        JOIN EXERCICIO e ON e.treino_id = t.id
        JOIN SERIE s ON s.exercicio_id = e.id
        WHERE t.usuario_id = 1
        ORDER BY t.data ASC, t.id ASC, e.id ASC, s.id ASC
        """
    ).fetchall()


def listar_metas(conn):
    """Retorna todas as metas diarias cadastradas para o usuario 1."""
    return conn.execute(
        "SELECT id, tipo, valor_diario, progresso_atual FROM META WHERE usuario_id = 1"
    ).fetchall()


def salvar_metas_db(conn, meta_agua, meta_sono):
    """Insere ou redefine metas de agua e sono zerando o progresso atual."""
    cur = conn.cursor()
    for tipo, valor in (("agua", meta_agua), ("sono", meta_sono)):
        existente = cur.execute(
            "SELECT id FROM META WHERE usuario_id = 1 AND tipo = ?", (tipo,)
        ).fetchone()
        if existente:
            cur.execute(
                "UPDATE META SET valor_diario = ?, progresso_atual = 0 WHERE id = ?",
                (valor, existente["id"]),
            )
        else:
            cur.execute(
                "INSERT INTO META (usuario_id, tipo, valor_diario, progresso_atual) VALUES (1, ?, ?, 0)",
                (tipo, valor),
            )
    conn.commit()


def buscar_meta_por_tipo(conn, tipo):
    """Busca uma meta especifica ('agua' ou 'sono') do usuario 1."""
    return conn.execute(
        "SELECT id, valor_diario, progresso_atual FROM META WHERE usuario_id = 1 AND tipo = ?",
        (tipo,),
    ).fetchone()


def registrar_progresso_db(
    conn, meta_id, data_registro, tipo, quantidade, novo_progresso, meta_diaria, modo
):
    """Atualiza progresso da meta e grava o evento correspondente em META_HISTORICO."""
    cur = conn.cursor()
    cur.execute(
        "UPDATE META SET progresso_atual = ? WHERE id = ?",
        (novo_progresso, meta_id),
    )

    if modo == "definir":
        # Substitui quaisquer registros do mesmo dia para este tipo (inclusive cochilos anteriores)
        cur.execute(
            """
            DELETE FROM META_HISTORICO
            WHERE usuario_id = 1 AND data = ? AND tipo = ?
            """,
            (data_registro, tipo),
        )

    cur.execute(
        """
        INSERT INTO META_HISTORICO (usuario_id, data, tipo, quantidade, valor_acumulado, meta_diaria, modo)
        VALUES (1, ?, ?, ?, ?, ?, ?)
        """,
        (data_registro, tipo, quantidade, novo_progresso, meta_diaria, modo),
    )
    registro_id = cur.lastrowid
    conn.commit()
    return registro_id


def desfazer_progresso_db(conn, tipo, registro_id, hoje_iso):
    """Remove o registro alvo do historico e ajusta o progresso do dia se aplicavel."""
    cur = conn.cursor()
    if registro_id is not None:
        reg = cur.execute(
            "SELECT * FROM META_HISTORICO WHERE id = ? AND usuario_id = 1",
            (registro_id,),
        ).fetchone()
    else:
        reg = cur.execute(
            """
            SELECT * FROM META_HISTORICO
            WHERE usuario_id = 1 AND tipo = ?
            ORDER BY id DESC LIMIT 1
            """,
            (tipo,),
        ).fetchone()

    if not reg:
        return None

    cur.execute("DELETE FROM META_HISTORICO WHERE id = ?", (reg["id"],))

    meta = cur.execute(
        "SELECT id, progresso_atual FROM META WHERE usuario_id = 1 AND tipo = ?",
        (reg["tipo"],),
    ).fetchone()
    if meta and reg["data"] == hoje_iso:
        novo_prog = max(
            0.0, round(float(meta["progresso_atual"]) - float(reg["quantidade"]), 2)
        )
        cur.execute(
            "UPDATE META SET progresso_atual = ? WHERE id = ?",
            (novo_prog, meta["id"]),
        )

    conn.commit()
    return reg["id"]


def listar_historico_metas(conn, filtro):
    """Consulta historico de metas em ordem cronologica, com filtro opcional de tipo."""
    cur = conn.cursor()
    if filtro:
        return cur.execute(
            """
            SELECT id, data, tipo, quantidade, valor_acumulado, meta_diaria, modo
            FROM META_HISTORICO
            WHERE usuario_id = 1 AND tipo = ?
            ORDER BY data ASC, id ASC
            """,
            (filtro,),
        ).fetchall()
    return cur.execute(
        """
        SELECT id, data, tipo, quantidade, valor_acumulado, meta_diaria, modo
        FROM META_HISTORICO
        WHERE usuario_id = 1
        ORDER BY data ASC, id ASC
        """
    ).fetchall()
