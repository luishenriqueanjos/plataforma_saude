# Contrato da API — Fluxo Principal (Treinos)

## 1. Registrar novo treino

- **Método e caminho:** `POST /api/treinos`
- **Critérios atendidos:** `CA-01.1`, `CA-01.2`, `CA-02.1`, `CA-02.2`
- **Corpo da requisição (JSON — formato único ou múltiplos exercícios):**

```json
{
  "data": "2026-10-15",
  "exercicios": [
    {
      "nome": "Supino reto",
      "series": [
        { "repeticoes": 10, "carga": 20 },
        { "repeticoes": 10, "carga": 20 }
      ]
    },
    {
      "nome": "Agachamento",
      "series": [
        { "repeticoes": 8, "carga": 60 }
      ]
    }
  ]
}
```

*(Também permanece compatível com o formato legado `{ "data", "exercicio", "series" }` para um único exercício.)*

- **Respostas previstas:**
  - `201 Created`: treino salvo no banco e volume total calculado (exemplo em `contrato/exemplos/treino-criado.json`).
  - `400 Bad Request`: dados obrigatórios ausentes (`"Dados incompletos."`), data fora do formato `AAAA-MM-DD` (`RN-03`), repetições não inteiras ou valores de repetições/carga menores ou iguais a zero, não numéricos ou não finitos (`"Dados inválidos."`; exemplo em `contrato/exemplos/erro-validacao.json`).

---

## 2. Listar treinos registrados (Histórico)

- **Método e caminho:** `GET /api/treinos`
- **Critérios atendidos:** `CA-01.3`, `CA-02.3`
- **Resposta `200 OK`:** retorna a lista de treinos persistidos no banco, em ordem do mais recente para o mais antigo, com o respectivo volume total calculado.

---

## 2.1. Editar ou excluir treino registrado (`PUT` / `DELETE /api/treinos/<id>`)

- **`PUT /api/treinos/<id>`:** atualiza data, exercícios e séries do treino existente:
  - `200 OK`: retorna o treino atualizado com `volume_total`, `exercicios` e `"mensagem": "Treino atualizado com sucesso."`.
  - `400 Bad Request`: falha de validação (`"Dados incompletos."` ou `"Dados inválidos."`), preservando o registro anterior.
  - `404 Not Found`: `{ "erro": "Treino não encontrado." }` (ou `{ "erro": "Rota não encontrada." }` se `<id>` não for numérico).
- **`DELETE /api/treinos/<id>`:** exclui fisicamente em cascata as linhas vinculadas de `SERIE`, `EXERCICIO` e `TREINO` por `id`:
  - `200 OK`: `{ "mensagem": "Treino excluído com sucesso.", "id": 2 }`.
  - `404 Not Found`: `{ "erro": "Treino não encontrado." }` (ou `{ "erro": "Rota não encontrada." }` se `<id>` não for numérico).
- **`GET /api/treinos/ultimo-exercicio?nome=...`:** recupera as séries da sessão mais recente do exercício informado para servir de referência no formulário (`encontrado: true/false`).
- **`GET /api/exercicios`:** lista os nomes únicos dos exercícios já cadastrados nos treinos para o autocomplete (`{ "exercicios": [...] }`).

---

## 3. Consultar metas diárias de hábitos (Água e Sono)

- **Método e caminho:** `GET /api/metas`
- **Critérios atendidos:** `CA-03.1`, `CA-03.2`
- **Resposta `200 OK`:** retorna as metas diárias cadastradas na tabela `META` (`agua` em ml e `sono` em horas), o progresso acumulado no dia e o percentual concluído (arredondado meio para cima e limitado a `100`; 250 ml de 2000 ml = `13`).

---

## 4. Cadastrar ou atualizar metas diárias

- **Método e caminho:** `POST /api/metas`
- **Critérios atendidos:** `CA-03.1`, `CA-03.3`
- **Corpo da requisição (JSON):**

```json
{
  "agua_ml": 2000,
  "sono_horas": 8
}
```

- **Respostas previstas:**
  - `201 Created`: metas gravadas na tabela `META` e progresso reiniciado em zero (`CA-03.1`; exemplo em `contrato/exemplos/metas-criadas.json`).
  - `400 Bad Request`: valores vazios, não numéricos ou menores/iguais a zero (`"Meta inválida."`; exemplo em `contrato/exemplos/erro-meta-invalida.json`), ou acima dos limites máximos (`agua_ml > 20000` ou `sono_horas > 24` retorna `"Meta fora do limite."`).

---

## 5. Registrar progresso diário da meta (água fracionada ou sono diário)

- **Método e caminho:** `POST /api/metas/progresso`
- **Critérios atendidos:** `CA-03.2`, `CA-03.3`
- **Corpo da requisição (JSON):**

```json
{
  "tipo": "agua",
  "quantidade": 250,
  "modo": "somar"
}
```

- **Modos aceitos:**
  - `"somar"` *(padrão)*: soma `quantidade` ao `progresso_atual` (ideal para água ao longo do dia).
  - `"definir"`: define diretamente `progresso_atual = quantidade` (ideal para registrar o total de horas dormidas no dia de uma só vez).
- **Respostas previstas:**
  - `200 OK`: atualiza a coluna `progresso_atual` na tabela `META` e retorna o novo percentual calculado (limitado a `100%` para exibição, mantendo o valor acumulado real).
  - `400 Bad Request`: `tipo` diferente de `"agua"`/`"sono"` (`"Tipo inválido."`), `modo` inválido (`"Modo inválido."`), `quantidade` vazia, não numérica, menor/igual a zero ou acima do teto por registro (`agua > 10000`, `sono > 24` -> `"Valor inválido."`), ou soma diária de sono acima de 24 horas (`"Limite diário excedido."`).
  - `404 Not Found`: meta diária correspondente ainda não cadastrada na tabela `META`.

---

## 5.1. Desfazer último registro de progresso (`POST /api/metas/desfazer`)

- **Método e caminho:** `POST /api/metas/desfazer`
- **Corpo da requisição (JSON):** `{ "tipo": "agua", "id": 12 }` (`id` opcional; se omitido, desfaz o último registro do `tipo`).
- **Resposta `200 OK`:** remove o registro de `META_HISTORICO`, ajusta `progresso_atual` do dia e devolve o estado atualizado das metas.
- **Resposta `404 Not Found`:** `{ "erro": "Nenhum registro recente para desfazer." }` quando não há registro compatível.

---

## 6. Consultar histórico de metas de água e sono

- **Método e caminho:** `GET /api/metas/historico?tipo=agua` *(filtro `tipo` opcional: `agua` ou `sono`)*
- **Critérios atendidos:** `CA-03.1`, `CA-03.2`
- **Resposta `200 OK`:** retorna `resumo_diario` (totais por data, meta diária, percentual e flag `atingida`) e `registros` (histórico detalhado em ordem do mais recente para o mais antigo).

---

## 7. Consultar evolução de cargas por exercício

- **Método e caminho:** `GET /api/treinos/evolucao?exercicio=Supino%20reto`
- **Critérios atendidos:** `CA-04.1`, `CA-04.2`
- **Resposta `200 OK`:** retorna os exercícios disponíveis, a série cronológica por sessão (`carga_maxima`, `carga_media`, `volume_total`, `total_series`), resumo de variação e a flag `dados_suficientes` (`true` quando houver `>= 2` sessões; exemplo em `contrato/exemplos/evolucao-exercicio.json`).

---

## 7.1. Verificação de saúde da aplicação (`GET /saude`)

- **Método e caminho:** `GET /saude`
- **Respostas previstas:**
  - `200 OK`: `{ "situacao": "ok", "versao": "v1.0.0" }` (valor da variável de ambiente `VERSAO`, padrão `"desenvolvimento"`), após confirmar consulta mínima (`SELECT 1`) no SQLite.
  - `503 Service Unavailable`: `{ "erro": "banco_indisponivel" }` quando a conexão com o SQLite falha.

---

## 8. Respostas comuns a todas as rotas

- **Corpo ausente, inválido ou que não seja um objeto JSON:** tratado como `{}`; as validações de cada operação respondem `400`.
- `404 Not Found`: rota inexistente, corpo `{ "erro": "Rota não encontrada." }`.
- `500 Internal Server Error`: erro inesperado no servidor, corpo `{ "erro": "Erro interno.", "detalhe": "Não foi possível processar a requisição." }`.
