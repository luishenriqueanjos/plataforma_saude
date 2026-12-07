import functools
import json
import math
import os
import sqlite3
import sys
import traceback
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import banco

VERSAO = os.environ.get("VERSAO", "desenvolvimento")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("URL_DO_BANCO") or os.path.join(BASE_DIR, "treinos.db")
HTML_PATH = os.path.join(BASE_DIR, "prototipo", "index.html")


def get_connection():
    return banco.get_connection(DB_PATH)


def init_db(reset=False):
    if reset and os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = get_connection()
    try:
        banco.inicializar_esquema_e_seed(conn)
    finally:
        conn.close()


def calcular_volume(series):
    """RN-01: Volume total = soma de (repeticoes * carga) de cada serie."""
    return sum(s["repeticoes"] * s["carga"] for s in series)


def calcular_1rm_epley(carga, repeticoes):
    """Formula de Epley: 1RM = Carga * (1 + Repeticoes / 30)."""
    return carga * (1.0 + (repeticoes / 30.0))


def _numero_finito(valor):
    """Converte para float. Levanta TypeError/ValueError se vazio, não numérico,
    booleano, NaN ou infinito (RN-02)."""
    if isinstance(valor, bool):
        raise TypeError("booleano não é número")
    numero = float(valor)
    if not math.isfinite(numero):
        raise ValueError("valor não finito")
    return numero


def _data_iso_valida(texto):
    """RN-03: a data do treino deve ser uma data real no formato AAAA-MM-DD."""
    try:
        return datetime.strptime(texto, "%Y-%m-%d").date().isoformat() == texto
    except ValueError:
        return False


def _percentual(progresso, meta):
    """CA-03.2: percentual da meta, arredondado meio para cima (250/2000 = 12,5% -> 13%)
    e limitado a 100. O round() do Python arredondaria 12,5 para 12."""
    if meta <= 0:
        return 0
    return min(100, math.floor(progresso / meta * 100 + 0.5))


def _validar_series(series_input):
    if not isinstance(series_input, list) or not series_input:
        return None, (
            400,
            {
                "erro": "Dados incompletos.",
                "detalhe": "Informe a data, o exercício e as séries antes de salvar o treino.",
            },
        )

    series_validadas = []
    for s in series_input:
        if not isinstance(s, dict):
            return None, (
                400,
                {
                    "erro": "Dados incompletos.",
                    "detalhe": "Informe a carga de todas as séries antes de salvar o treino.",
                },
            )
        try:
            rep = _numero_finito(s.get("repeticoes"))
            carga = _numero_finito(s.get("carga"))
        except (TypeError, ValueError):
            return None, (
                400,
                {
                    "erro": "Dados incompletos.",
                    "detalhe": "Informe a carga de todas as séries antes de salvar o treino.",
                },
            )

        if rep <= 0 or carga <= 0:
            return None, (
                400,
                {
                    "erro": "Dados inválidos.",
                    "detalhe": "As repetições e a carga de todas as séries devem ser maiores que zero.",
                },
            )

        if not rep.is_integer():
            return None, (
                400,
                {
                    "erro": "Dados inválidos.",
                    "detalhe": "As repetições de cada série devem ser um número inteiro.",
                },
            )

        series_validadas.append({"repeticoes": int(rep), "carga": carga})

    return series_validadas, None


def _validar_payload_treino(dados):
    data_bruta = dados.get("data")
    data_treino = data_bruta.strip() if isinstance(data_bruta, str) else ""
    modo_multi = isinstance(dados.get("exercicios"), list)

    if not data_treino:
        return (
            None,
            None,
            (
                400,
                {
                    "erro": "Dados incompletos.",
                    "detalhe": "Informe a data, o exercício e as séries antes de salvar o treino.",
                },
            ),
        )

    if not _data_iso_valida(data_treino):
        return (
            None,
            None,
            (
                400,
                {
                    "erro": "Dados inválidos.",
                    "detalhe": "A data do treino deve ser uma data válida no formato AAAA-MM-DD.",
                },
            ),
        )

    exercicios_validados = []
    if modo_multi:
        exercicios_input = dados.get("exercicios") or []
        if not exercicios_input:
            return (
                None,
                None,
                (
                    400,
                    {
                        "erro": "Dados incompletos.",
                        "detalhe": "Adicione pelo menos um exercício com séries antes de salvar o treino.",
                    },
                ),
            )
        for ex in exercicios_input:
            if not isinstance(ex, dict):
                return (
                    None,
                    None,
                    (
                        400,
                        {
                            "erro": "Dados incompletos.",
                            "detalhe": "Informe o nome e as séries de cada exercício antes de salvar.",
                        },
                    ),
                )
            nome_ex = (ex.get("nome") or ex.get("exercicio") or "").strip()
            if not nome_ex:
                return (
                    None,
                    None,
                    (
                        400,
                        {
                            "erro": "Dados incompletos.",
                            "detalhe": "Informe o nome de todos os exercícios antes de salvar o treino.",
                        },
                    ),
                )
            series_validadas, erro = _validar_series(ex.get("series"))
            if erro:
                return None, None, erro
            exercicios_validados.append({"nome": nome_ex, "series": series_validadas})
    else:
        nome_exercicio = (dados.get("exercicio") or "").strip()
        series_input = dados.get("series") or []
        if not nome_exercicio or not series_input:
            return (
                None,
                None,
                (
                    400,
                    {
                        "erro": "Dados incompletos.",
                        "detalhe": "Informe a data, o exercício e as séries antes de salvar o treino.",
                    },
                ),
            )
        series_validadas, erro = _validar_series(series_input)
        if erro:
            return None, None, erro
        exercicios_validados.append(
            {"nome": nome_exercicio, "series": series_validadas}
        )

    return data_treino, (modo_multi, exercicios_validados), None


def _resumir_exercicios(exercicios_lista):
    """Formata exercicios, todas as series e nome resumo a partir de series validadas."""
    exercicios_formatados = []
    todas_series = []
    for ex in exercicios_lista:
        series = ex["series"]
        todas_series.extend(series)
        exercicios_formatados.append(
            {
                "nome": ex["nome"],
                "total_series": len(series),
                "volume_total": calcular_volume(series),
                "series": series,
            }
        )

    resumo_nome = (
        exercicios_formatados[0]["nome"]
        if len(exercicios_formatados) == 1
        else " + ".join(e["nome"] for e in exercicios_formatados)
    )
    return exercicios_formatados, todas_series, resumo_nome


def obter_treinos():
    conn = get_connection()
    try:
        treinos_brutos = banco.listar_treinos_brutos(conn)
    finally:
        conn.close()

    resultado = []
    for t in treinos_brutos:
        exercicios, todas_series, resumo_nome = _resumir_exercicios(t["exercicios"])
        resultado.append(
            {
                "id": t["id"],
                "data": t["data"],
                "exercicio": resumo_nome,
                "exercicios": exercicios,
                "total_exercicios": len(exercicios),
                "total_series": len(todas_series),
                "volume_total": calcular_volume(todas_series),
                "series": todas_series,
            }
        )
    return resultado


def salvar_novo_treino(dados):
    data_treino, parsed, erro = _validar_payload_treino(dados)
    if erro:
        return erro
    modo_multi, exercicios_validados = parsed

    conn = get_connection()
    try:
        treino_id = banco.inserir_treino(conn, data_treino, exercicios_validados)
    finally:
        conn.close()

    exercicios_salvos, todas_series, resumo_nome = _resumir_exercicios(
        exercicios_validados
    )
    resposta = {
        "id": treino_id,
        "data": data_treino,
        "exercicio": resumo_nome,
        "total_series": len(todas_series),
        "volume_total": calcular_volume(todas_series),
        "series": todas_series,
        "mensagem": "Treino registrado com sucesso.",
    }
    if modo_multi:
        resposta["exercicios"] = exercicios_salvos
        resposta["total_exercicios"] = len(exercicios_salvos)
    return 201, resposta


def atualizar_treino(treino_id, dados):
    """Atualiza data, exercicios e series de um treino existente sem alterar outros registros."""
    data_treino, parsed, erro = _validar_payload_treino(dados)
    if erro:
        return erro
    _, exercicios_validados = parsed

    conn = get_connection()
    try:
        atualizado = banco.atualizar_treino_db(
            conn, treino_id, data_treino, exercicios_validados
        )
    finally:
        conn.close()

    if not atualizado:
        return 404, {"erro": "Treino não encontrado."}

    exercicios_salvos, todas_series, resumo_nome = _resumir_exercicios(
        exercicios_validados
    )
    return 200, {
        "id": treino_id,
        "data": data_treino,
        "exercicio": resumo_nome,
        "exercicios": exercicios_salvos,
        "total_exercicios": len(exercicios_salvos),
        "total_series": len(todas_series),
        "volume_total": calcular_volume(todas_series),
        "series": todas_series,
        "mensagem": "Treino atualizado com sucesso.",
    }


def excluir_treino(treino_id):
    """Exclui fisicamente um treino e seus exercicios/series vinculados."""
    conn = get_connection()
    try:
        excluido = banco.excluir_treino_db(conn, treino_id)
    finally:
        conn.close()

    if not excluido:
        return 404, {"erro": "Treino não encontrado."}

    return 200, {"mensagem": "Treino excluído com sucesso.", "id": treino_id}


def obter_ultimo_exercicio(nome_exercicio):
    """Retorna a sessao mais recente registrada para o exercicio informado."""
    alvo = (nome_exercicio or "").strip()
    if not alvo:
        return {"encontrado": False, "exercicio": "", "series": []}

    conn = get_connection()
    try:
        registro = banco.buscar_ultimo_exercicio(conn, alvo)
    finally:
        conn.close()

    if not registro:
        return {"encontrado": False, "exercicio": alvo, "series": []}

    series = registro["series"]
    return {
        "encontrado": True,
        "treino_id": registro["treino_id"],
        "data": registro["data"],
        "exercicio": registro["nome"],
        "total_series": len(series),
        "volume_total": round(calcular_volume(series), 2),
        "series": series,
    }


def obter_exercicios_cadastrados():
    """Retorna lista unica de nomes de exercicios ja utilizados nos treinos."""
    conn = get_connection()
    try:
        nomes = banco.listar_nomes_exercicios(conn)
    finally:
        conn.close()

    unicos = {}
    for nome in nomes:
        chave = nome.lower()
        if chave not in unicos:
            unicos[chave] = nome
    return sorted(unicos.values(), key=lambda n: n.lower())


def obter_evolucao_cargas(nome_exercicio=None):
    """Agrega serie historica (carga maxima, 1RM Epley e volume total) por exercicio."""
    conn = get_connection()
    try:
        rows = banco.listar_series_evolucao(conn)
    finally:
        conn.close()

    contagem_por_nome = {}
    nome_canonico = {}
    for r in rows:
        chave = r["exercicio"].strip().lower()
        if chave not in nome_canonico:
            nome_canonico[chave] = r["exercicio"].strip()
            contagem_por_nome[chave] = set()
        contagem_por_nome[chave].add(r["exercicio_id"])

    exercicios_disponiveis = sorted(nome_canonico.values(), key=lambda n: n.lower())

    exercicio_alvo = (nome_exercicio or "").strip()
    if exercicio_alvo:
        chave_alvo = exercicio_alvo.lower()
        exercicio_alvo = nome_canonico.get(chave_alvo, exercicio_alvo)
    elif exercicios_disponiveis:
        melhor_chave = max(
            contagem_por_nome,
            key=lambda k: (
                len(contagem_por_nome[k]),
                -ord(nome_canonico[k][0].lower()),
            ),
        )
        exercicio_alvo = nome_canonico[melhor_chave]

    grupos = {}
    ordem_grupos = []
    for r in rows:
        if (
            not exercicio_alvo
            or r["exercicio"].strip().lower() != exercicio_alvo.lower()
        ):
            continue
        chave_grupo = (r["data"], r["treino_id"], r["exercicio_id"])
        if chave_grupo not in grupos:
            grupos[chave_grupo] = {
                "treino_id": r["treino_id"],
                "data": r["data"],
                "exercicio": r["exercicio"],
                "series": [],
            }
            ordem_grupos.append(chave_grupo)
        grupos[chave_grupo]["series"].append(
            {"repeticoes": int(r["repeticoes"]), "carga": float(r["carga"])}
        )

    pontos = []
    for chave_grupo in ordem_grupos:
        g = grupos[chave_grupo]
        cargas = [s["carga"] for s in g["series"]]
        um_rm_series = [
            calcular_1rm_epley(s["carga"], s["repeticoes"]) for s in g["series"]
        ]
        pontos.append(
            {
                "treino_id": g["treino_id"],
                "data": g["data"],
                "exercicio": g["exercicio"],
                "carga_maxima": max(cargas),
                "carga_media": round(sum(cargas) / len(cargas), 2),
                "um_rm_estimado": round(max(um_rm_series), 1),
                "volume_total": round(calcular_volume(g["series"]), 2),
                "total_series": len(g["series"]),
                "series": g["series"],
            }
        )

    dados_suficientes = len(pontos) >= 2
    if pontos:
        carga_inicial = pontos[0]["carga_maxima"]
        carga_atual = pontos[-1]["carga_maxima"]
        maior_carga = max(p["carga_maxima"] for p in pontos)
        variacao_kg = round(carga_atual - carga_inicial, 2)
        variacao_percentual = (
            round((variacao_kg / carga_inicial) * 100, 1) if carga_inicial > 0 else 0.0
        )
        resumo = {
            "carga_inicial": carga_inicial,
            "carga_atual": carga_atual,
            "maior_carga": maior_carga,
            "variacao_kg": variacao_kg,
            "variacao_percentual": variacao_percentual,
        }
    else:
        resumo = {
            "carga_inicial": 0.0,
            "carga_atual": 0.0,
            "maior_carga": 0.0,
            "variacao_kg": 0.0,
            "variacao_percentual": 0.0,
        }

    return {
        "exercicio": exercicio_alvo,
        "exercicios_disponiveis": exercicios_disponiveis,
        "total_registros": len(pontos),
        "dados_suficientes": dados_suficientes,
        "mensagem": (
            ""
            if dados_suficientes
            else "Registre pelo menos 2 sessões deste exercício para visualizar a evolução completa."
        ),
        "resumo": resumo,
        "pontos": pontos,
    }


def obter_metas():
    conn = get_connection()
    try:
        rows = banco.listar_metas(conn)
    finally:
        conn.close()

    metas = {}
    for r in rows:
        valor = float(r["valor_diario"])
        progresso = float(r["progresso_atual"])
        percentual = _percentual(progresso, valor)
        metas[r["tipo"]] = {
            "id": r["id"],
            "tipo": r["tipo"],
            "valor_diario": valor,
            "progresso_atual": progresso,
            "percentual": percentual,
        }
    return metas


def salvar_metas(dados):
    """CA-03.1 e CA-03.3: Cadastra ou atualiza metas diarias de agua (ml) e sono (horas)."""
    try:
        meta_agua = float(dados.get("agua_ml"))
        meta_sono = float(dados.get("sono_horas"))
    except (TypeError, ValueError):
        return 400, {
            "erro": "Meta inválida.",
            "detalhe": "Informe valores numéricos para a meta de água e horas de sono.",
        }

    if (
        not math.isfinite(meta_agua)
        or not math.isfinite(meta_sono)
        or meta_agua <= 0
        or meta_sono <= 0
    ):
        return 400, {
            "erro": "Meta inválida.",
            "detalhe": "As metas de consumo de água e horas de sono devem ser maiores que zero.",
        }

    if meta_agua > 20000 or meta_sono > 24:
        return 400, {
            "erro": "Meta fora do limite.",
            "detalhe": "A meta de água deve ser de até 20.000 ml e a de sono de até 24 horas.",
        }

    conn = get_connection()
    try:
        banco.salvar_metas_db(conn, meta_agua, meta_sono)
    finally:
        conn.close()

    return 201, {
        "mensagem": "Metas diárias registradas com sucesso.",
        "metas": obter_metas(),
    }


def registrar_progresso_meta(dados):
    """CA-03.2: Atualiza o progresso diario de agua ou sono em direcao a meta."""
    tipo = (dados.get("tipo") or "").strip().lower()
    if tipo not in ("agua", "sono"):
        return 400, {
            "erro": "Tipo inválido.",
            "detalhe": "O tipo de meta deve ser 'agua' ou 'sono'.",
        }

    modo = (dados.get("modo") or "somar").strip().lower()
    if modo not in ("somar", "definir"):
        return 400, {
            "erro": "Modo inválido.",
            "detalhe": "O modo de atualização deve ser 'somar' ou 'definir'.",
        }

    try:
        quantidade = float(dados.get("quantidade"))
    except (TypeError, ValueError):
        return 400, {
            "erro": "Valor inválido.",
            "detalhe": "Informe uma quantidade numérica para atualizar o progresso.",
        }

    if not math.isfinite(quantidade) or quantidade <= 0:
        return 400, {
            "erro": "Valor inválido.",
            "detalhe": "A quantidade informada deve ser maior que zero.",
        }

    if tipo == "sono" and quantidade > 24:
        return 400, {
            "erro": "Valor inválido.",
            "detalhe": "As horas de sono por dia devem ser entre 0,1 e 24 horas.",
        }

    if tipo == "agua" and quantidade > 10000:
        return 400, {
            "erro": "Valor inválido.",
            "detalhe": "Cada registro de água deve ser de até 10.000 ml.",
        }

    conn = get_connection()
    try:
        meta = banco.buscar_meta_por_tipo(conn, tipo)
        if not meta:
            return 404, {
                "erro": "Meta não encontrada.",
                "detalhe": "Cadastre a meta diária antes de registrar o progresso.",
            }

        data_registro = (dados.get("data") or "").strip() or date.today().isoformat()
        meta_diaria = float(meta["valor_diario"])
        novo_progresso = (
            quantidade
            if modo == "definir"
            else round(float(meta["progresso_atual"]) + quantidade, 2)
        )
        if tipo == "sono" and novo_progresso > 24:
            return 400, {
                "erro": "Limite diário excedido.",
                "detalhe": "O total de sono no mesmo dia não pode ultrapassar 24 horas.",
            }

        registro_id = banco.registrar_progresso_db(
            conn,
            meta["id"],
            data_registro,
            tipo,
            quantidade,
            novo_progresso,
            meta_diaria,
            modo,
        )
    finally:
        conn.close()

    return 200, {
        "mensagem": "Progresso atualizado com sucesso.",
        "registro_id": registro_id,
        "metas": obter_metas(),
    }


def desfazer_progresso_meta(dados):
    """Desfaz o ultimo registro (ou um registro especifico por id) de progresso de meta."""
    registro_id = dados.get("id") if isinstance(dados, dict) else None
    tipo = (
        (dados.get("tipo") or "agua").strip().lower()
        if isinstance(dados, dict)
        else "agua"
    )

    conn = get_connection()
    try:
        desfeito_id = banco.desfazer_progresso_db(
            conn, tipo, registro_id, date.today().isoformat()
        )
    finally:
        conn.close()

    if desfeito_id is None:
        return 404, {"erro": "Nenhum registro recente para desfazer."}

    return 200, {
        "mensagem": "Registro desfeito com sucesso.",
        "desfeito_id": desfeito_id,
        "metas": obter_metas(),
    }


def obter_historico_metas(tipo_filtro=None):
    """Retorna historico detalhado e resumo diario das metas de agua e sono."""
    filtro = (tipo_filtro or "").strip().lower()
    if filtro not in ("", "agua", "sono"):
        return {
            "filtro": filtro,
            "resumo_diario": [],
            "registros": [],
        }

    conn = get_connection()
    try:
        rows = banco.listar_historico_metas(conn, filtro)
    finally:
        conn.close()

    registros = []
    por_data = {}
    for r in rows:
        meta_diaria = float(r["meta_diaria"])
        valor_acumulado = float(r["valor_acumulado"])
        quantidade = float(r["quantidade"])
        percentual = _percentual(valor_acumulado, meta_diaria)
        registros.append(
            {
                "id": r["id"],
                "data": r["data"],
                "tipo": r["tipo"],
                "quantidade": quantidade,
                "valor_acumulado": valor_acumulado,
                "meta_diaria": meta_diaria,
                "percentual": percentual,
                "modo": r["modo"],
            }
        )

        dia = por_data.setdefault(r["data"], {})
        if r["modo"] == "definir" or r["tipo"] not in dia:
            dia[r["tipo"]] = {
                "tipo": r["tipo"],
                "total": quantidade,
                "meta_diaria": meta_diaria,
            }
        else:
            dia[r["tipo"]]["total"] = round(dia[r["tipo"]]["total"] + quantidade, 2)
            dia[r["tipo"]]["meta_diaria"] = meta_diaria

    registros.reverse()

    resumo_diario = []
    for data_str in sorted(por_data.keys(), reverse=True):
        itens = []
        for tipo in ("agua", "sono"):
            if tipo not in por_data[data_str]:
                continue
            info = por_data[data_str][tipo]
            total = round(info["total"], 2)
            meta_val = info["meta_diaria"]
            pct = _percentual(total, meta_val)
            itens.append(
                {
                    "tipo": tipo,
                    "total": total,
                    "meta_diaria": meta_val,
                    "percentual": pct,
                    "atingida": total >= meta_val if meta_val > 0 else False,
                }
            )
        resumo_diario.append({"data": data_str, "metas": itens})

    return {
        "filtro": filtro or "todos",
        "resumo_diario": resumo_diario,
        "registros": registros,
    }


def _responder_500_em_json(metodo):
    """Erro inesperado responde 500 em JSON em vez de fechar a conexão sem resposta."""

    @functools.wraps(metodo)
    def envolvido(self):
        try:
            metodo(self)
        except Exception:
            traceback.print_exc()
            self._send_json(
                500,
                {
                    "erro": "Erro interno.",
                    "detalhe": "Não foi possível processar a requisição.",
                },
            )

    return envolvido


class PlataformaHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        """Lê o corpo da requisição. Corpo ausente, inválido ou que não seja
        um objeto JSON vira {} (as validações respondem 400)."""
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return {}
        if length <= 0:
            return {}
        try:
            dados = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {}
        return dados if isinstance(dados, dict) else {}

    def _extrair_id_treino(self, path):
        prefixo = "/api/treinos/"
        if not path.startswith(prefixo):
            return None
        sufixo = path[len(prefixo) :]
        if sufixo.isdigit():
            return int(sufixo)
        return None

    @_responder_500_em_json
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if parsed.path == "/saude":
            conn = None
            try:
                conn = get_connection()
                banco.verificar_conexao(conn)
            except sqlite3.Error:
                self._send_json(503, {"erro": "banco_indisponivel"})
                return
            finally:
                if conn is not None:
                    conn.close()
            self._send_json(200, {"situacao": "ok", "versao": VERSAO})
            return

        if parsed.path in ("/", "/index.html"):
            with open(HTML_PATH, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        elif parsed.path == "/api/treinos":
            self._send_json(200, obter_treinos())
        elif parsed.path == "/api/treinos/evolucao":
            exercicio = params.get("exercicio", [None])[0]
            self._send_json(200, obter_evolucao_cargas(exercicio))
        elif parsed.path == "/api/treinos/ultimo-exercicio":
            nome = params.get("nome", [""])[0]
            self._send_json(200, obter_ultimo_exercicio(nome))
        elif parsed.path == "/api/exercicios":
            self._send_json(200, {"exercicios": obter_exercicios_cadastrados()})
        elif parsed.path == "/api/metas":
            self._send_json(200, obter_metas())
        elif parsed.path == "/api/metas/historico":
            tipo = params.get("tipo", [None])[0]
            self._send_json(200, obter_historico_metas(tipo))
        else:
            self._send_json(404, {"erro": "Rota não encontrada."})

    @_responder_500_em_json
    def do_POST(self):
        parsed = urlparse(self.path)
        dados = self._read_json()
        if parsed.path == "/api/treinos":
            status, resposta = salvar_novo_treino(dados)
            self._send_json(status, resposta)
        elif parsed.path == "/api/metas":
            status, resposta = salvar_metas(dados)
            self._send_json(status, resposta)
        elif parsed.path == "/api/metas/progresso":
            status, resposta = registrar_progresso_meta(dados)
            self._send_json(status, resposta)
        elif parsed.path == "/api/metas/desfazer":
            status, resposta = desfazer_progresso_meta(dados)
            self._send_json(status, resposta)
        else:
            self._send_json(404, {"erro": "Rota não encontrada."})

    @_responder_500_em_json
    def do_PUT(self):
        parsed = urlparse(self.path)
        treino_id = self._extrair_id_treino(parsed.path)
        if treino_id is not None:
            dados = self._read_json()
            status, resposta = atualizar_treino(treino_id, dados)
            self._send_json(status, resposta)
        else:
            self._send_json(404, {"erro": "Rota não encontrada."})

    @_responder_500_em_json
    def do_DELETE(self):
        parsed = urlparse(self.path)
        treino_id = self._extrair_id_treino(parsed.path)
        if treino_id is not None:
            status, resposta = excluir_treino(treino_id)
            self._send_json(status, resposta)
        else:
            self._send_json(404, {"erro": "Rota não encontrada."})


if __name__ == "__main__":
    if "--reset" in sys.argv:
        init_db(reset=True)
        print("Banco de dados restaurado para o estado inicial da demonstracao.")
    else:
        init_db(reset=False)
        porta = int(os.environ.get("PORT", "5000"))
        print(f"Servidor iniciado em http://localhost:{porta}")
        servidor = HTTPServer(
            (os.environ.get("HOST", "127.0.0.1"), porta), PlataformaHandler
        )
        servidor.serve_forever()
