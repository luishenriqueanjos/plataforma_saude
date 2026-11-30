# Checklist de Privacidade e Dados de Saúde

Checklist citado em `PROCESSO.md` (compensação do fator "criticidade"), em `Requisitos.md` (`RNF-01` e `RE-01`) e em `TESTES.md`. Deve ser revisado a cada marco pelo responsável por privacidade (Samuel Andrade) e **antes** de qualquer coleta de novo dado pessoal sensível.

## Como usar

1. Percorra os itens abaixo na data do marco e confira a evidência indicada.
2. Preencha a coluna "Conferido (sim/não)" e, se houver "não", abra um item no backlog.
3. Registre a revisão na tabela "Registro de revisões" (quem, quando, resultado).
4. Se a iteração introduzir um **novo dado pessoal ou de saúde** (ex: peso corporal, medidas, frequência cardíaca), não faça merge sem preencher a seção "Novo dado sensível".

## Itens verificados a cada marco

| N.º | Item | Como conferir | Origem | Conferido (sim/não) |
| ---: | :--- | :--- | :--- | :---: |
| 1 | O esquema do banco não contém CPF, nome, e-mail, telefone, endereço ou dados clínicos. Tabelas atuais: `USUARIO` (apenas `id`), `TREINO`, `EXERCICIO`, `SERIE`, `META`, `META_HISTORICO` | Ler `init_db` em `main.py` e `diagrams/dados.mmd` | `RNF-01` | |
| 2 | Só existe o usuário de teste fixo (`id = 1`); não há login nem cadastro de pessoas reais | Ler `main.py` (`usuario_id = 1`) | `RNF-01`, `A-02` | |
| 3 | O servidor escuta apenas em `127.0.0.1` (a variável `PORT` só muda a porta) | Ler o final de `main.py` (`HTTPServer(("127.0.0.1", ...))`) | `ARQUITETURA.md` | |
| 4 | O arquivo do banco (`treinos.db`) não é versionado | `git check-ignore treinos.db` deve responder o nome do arquivo | `.gitignore` | |
| 5 | Exemplos, testes e capturas de tela usam apenas dados fictícios (ex: "Supino reto", 20 kg) | Ler `contrato/exemplos/`, `tests/` e `prototipo/` | `CONTRIBUTING.md` (lente "Segurança e dados") | |
| 6 | Nenhum segredo, chave ou credencial no repositório | Busca por `password`, `token`, `secret`, `key` e revisão do PR | `CONTRIBUTING.md` | |
| 7 | Os dados de treino, água e sono não são enviados a serviços de terceiros (sem analytics, APIs externas). **Exceção conhecida:** a tela carrega a fonte *Plus Jakarta Sans* do Google Fonts (`index.html`, linhas 7 a 9), o que expõe o IP do navegador ao Google, mas não envia dados de saúde. A equipe decide se aceita ou hospeda a fonte localmente | Buscar `https://` em `prototipo/index.html` e conferir que não há `fetch` externo | `RE-01` | |
| 8 | As mensagens de erro da API não expõem caminhos de arquivo, SQL ou rastros de pilha ao cliente | Ler as respostas `400`, `404` e `500` em `contrato/operacoes.md` | `RNF-01` | |

## Novo dado sensível (preencher só se houver)

| Dado | Por que é necessário | Consentimento explícito (como e onde foi registrado) | Quem pode ver | Por quanto tempo é guardado | Aprovado por / data |
| :--- | :--- | :--- | :--- | :--- | :--- |
| — | — | — | — | — | — |

## Registro de revisões

| Marco | Data | Revisor | Resultado | Pendências |
| :--- | :--- | :--- | :--- | :--- |
| Marco 3 (Qualidade Verificada) | _a preencher_ | Samuel Andrade | _a preencher_ | _a preencher_ |

## Histórico de revisão

- 2026-11-19: criação do checklist, para dar suporte ao `RNF-01` e à `RE-01`.
