# Roteiro da apresentação final (v1.0.0)

URL: https://plataforma-saude-q6w4.onrender.com
Dados: sintéticos. Usuário de teste fixo (`id = 1`), sem login. Disco efêmero: os dados voltam ao estado inicial se o serviço reiniciar.

## Antes da aula
- Abrir a URL 5 minutos antes: o plano gratuito "dorme" e a primeira resposta leva cerca de 50 segundos.
- Deixar aberta uma segunda aba com `/saude`.
- Plano para a falha: rodar localmente (`python main.py`, depois `http://localhost:5000`) e dizer que é a mesma versão do código.
- Ter à mão: `CHANGELOG.md`, `OPERACAO.md`, `TESTES.md`, a aba Actions do GitHub.

## Blocos e tempo
| Bloco | Tempo | O que mostrar |
| :--- | :---: | :--- |
| Problema e escopo | 10% | Acompanhar treinos (exercícios, séries, cargas) e metas diárias (água, sono). Escopo prometido (HUs do `Requisitos.md`) contra o entregue. |
| Demonstração em produção | 35% | Passos abaixo. |
| Qualidade e segurança | 15% | Aba Actions verde (ruff + pytest), 82 testes, `TESTES.md` com rastreabilidade HU → CA → TC, validações no backend (RN-02, RN-03), erro 500 em JSON sem detalhe técnico, `DADOS-PESSOAIS.md`. |
| Operação e evolução | 15% | `/saude` com a versão, `OPERACAO.md` (implantar, voltar, backup), `CHANGELOG.md`, tags v0.1.0, v0.2.0, v1.0.0, decisões A-10 e A-11. |
| Limites | 10% | Ver lista abaixo. |
| Retrospectiva | 15% | Uma linha com a fonte do dado (ex.: `ITERACOES.md`: pontos previstos x entregues; `PROCESSO.md`). O que a equipe aprendeu sobre o processo, incluindo o episódio do PR #19 sobrescrevendo mudanças. |

## Demonstração, passo a passo
1. `/saude`: mostra `{"situacao": "ok", "versao": "v1.0.0"}`. Explicar que a tag é a versão em produção.
2. Página inicial: painel do usuário de teste.
3. Registrar um treino com 2 exercícios e séries com carga e repetições. Mostrar o volume calculado.
4. Tentar salvar com carga vazia: mensagem "Dados incompletos" (contrato `erro-validacao.json`).
5. Tentar salvar com data inexistente (ex.: 2026-02-31): recusado (RN-03).
6. Registrar água até 12,5% da meta: o painel mostra 13% (RN-02, arredondamento).
7. Mostrar evolução de cargas de um exercício e o histórico de metas.
8. Excluir o treino de teste.

## O que é simulado
- Identificação do usuário: `id = 1` fixo, sem conta institucional.
- Dados: todos fictícios.
- Homologação: não há ambiente separado; o plano é a execução local.

## Limites declarados (não entregues, com motivo)
- Sem login, papéis nem respostas 401/403: fora do escopo da disciplina; usuário único de teste.
- Sem ambiente de homologação separado, sem monitoramento externo e sem backup automático: plano gratuito e escopo da equipe; cópia manual antes de cada implantação.
- Sem tarefa agendada.
- Persistência: SQLite em disco efêmero.
- Fonte Google Fonts carregada de terceiros (exposição do IP); ver `DADOS-PESSOAIS.md`.

## Perguntas de verificação (respostas curtas)
1. Saúde: `/saude` devolve a versão em execução; a versão vem da variável `VERSAO`, igual à tag.
2. Evidência x aceitação: evidência diz se o caso de teste passou; aceitação diz se o critério foi aceito, aceito com ressalva ou não avaliado.
3. Previsão x entrega: comparar os pontos previstos em `ITERACOES.md` com o entregue e explicar cada diferença.
4. Retrospectiva: citar uma linha com a fonte do dado.
5. Destino do sistema: _combinar com o professor_ (passagem a quem continua, com acessos trocados, ou encerramento seguro com chaves revogadas e dados eliminados).
