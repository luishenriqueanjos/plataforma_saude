# Arquitetura

## Visão geral

Diagrama em `diagrams/arquitetura.mmd`.

O sistema adota uma arquitetura web cliente-servidor organizada como um **monólito modular** em Python (`main.py` com servidor HTTP, validações e regras de negócio; `banco.py` com a camada de persistência e consultas SQLite — `DT-01`), com interface web no navegador (HTML/CSS/JS) e banco relacional SQLite (`treinos.db` ou caminho configurado via `URL_DO_BANCO`).

## Responsabilidades

| Parte    | Sabe                                      | Faz                                                                                     |
| -------- | ----------------------------------------- | --------------------------------------------------------------------------------------- |
| Frontend | Telas, estado do formulário em tela       | Apresenta os formulários, faz verificação rápida de apoio e consome a API via JSON      |
| Backend  | Regras de negócio (`RN-01`, `RN-02`)      | Valida os dados recebidos, calcula o volume do treino e coordena a gravação no banco    |
| Banco    | Esquema relacional e integridade dos dados| Guarda e recupera os registros de usuários, treinos, exercícios, séries e metas         |

## Onde cada parte roda

Diagrama em `diagrams/implantacao.mmd`.

Nesta fase do projeto (até a Review Parcial), o servidor Python e o banco SQLite executam no ambiente local da equipe (`localhost:5000`), sendo acessados pelo navegador.

## Contrato da API

Operações documentadas em `contrato/operacoes.md`, com exemplos de respostas JSON em `contrato/exemplos/`.

## Verificações

| Verificação                                      | Frontend                                      | Backend                                                  |
| ------------------------------------------------ | --------------------------------------------- | -------------------------------------------------------- |
| Data e nome do exercício informados              | Campo obrigatório no formulário               | Valida presença; se ausente, recusa com status `400`     |
| Todas as séries com repetições e carga $> 0$     | Alerta visual imediato na tela de erro        | Valida cada série; se incompleta, recusa com status `400`|
| Data no formato `AAAA-MM-DD` (`RN-03`)           | Campo `type="date"` no formulário            | Valida data real; se inválida, recusa com status `400`   |
| Repetições inteiras e valores finitos (`RN-02`)  | Campos numéricos no formulário               | Recusa `2.5`, `NaN` e infinito com status `400`          |
| Cálculo do volume total ($\sum \text{rep} \times \text{carga}$) | Exibe o valor retornado pela API | Calcula a regra `RN-01` antes de responder `201`         |

## Qualidades e custos

| Qualidade    | Requisito | Decisão                                                       | Custo aceito                                                  |
| ------------ | --------- | ------------------------------------------------------------- | ------------------------------------------------------------- |
| Privacidade  | `RNF-01`  | Operar apenas com usuário de teste fixo sem coletar dados civis | Sem login individual real nesta versão                        |
| Simplicidade | `CA-01.3` | Banco relacional embarcado (SQLite) em arquivo único          | Não suporta alta concorrência de múltiplos servidores         |

## Decisões

| Id   | Decisão                                                | Alternativa descartada           | Motivo                                                                                     | Consequência aceita                                              | Situação |
| ---- | ------------------------------------------------------ | -------------------------------- | ------------------------------------------------------------------------------------------ | ---------------------------------------------------------------- | -------- |
| A-01 | Monólito modular em Python (`main.py`)                 | Microsserviços separados         | Equipe de 3 pessoas e escopo enxuto; o salvamento de treino e séries ocorre na mesma transação | Todo o sistema é iniciado e implantado em um único processo      | Aceita   |
| A-02 | Banco de dados SQLite (`treinos.db`)                   | PostgreSQL externo em nuvem      | Dispensa configuração de servidor externo e funciona direto após `git clone`               | O arquivo do banco é local em cada máquina de execução           | Aceita   |
| A-03 | Regra de cálculo de volume e validação no Backend      | Calcular apenas no JavaScript    | Garantir que nenhum treino inválido entre no banco mesmo se a requisição vier fora da tela | Toda confirmação de treino exige uma requisição HTTP ao servidor | Aceita   |
| A-04 | Comunicação por API REST JSON (`/api/treinos`, `/api/metas` e rotas derivadas; ver `contrato/operacoes.md`) | Renderizar toda página recarregando HTML | Permite manter o protótipo navegável fluido consumindo dados reais do servidor     | Necessidade de manter o contrato JSON sincronizado               | Aceita   |
| A-05 | Erro inesperado no servidor responde `500` em JSON (`"Erro interno."`) | Deixar a conexão cair sem resposta | A tela consegue exibir uma mensagem em vez de ficar sem retorno, e o servidor continua de pé | O detalhe técnico fica só no terminal do servidor | Aceita   |
| A-10 | Plataforma como serviço: Render (plano gratuito), com implantação a partir do GitHub | Servidor próprio (VPS) | Sem administração de servidor; configuração por variáveis de ambiente | Disco efêmero: o SQLite volta ao estado inicial a cada reinício; aceito porque os dados da demonstração são sintéticos | Aceita |
| A-11 | CI/CD: cada integração ao `main` passa por `ruff` e `pytest` (GitHub Actions); a produção só recebe tags `vX.Y.Z`, quando a equipe decide | Implantar todo commit na produção | Evita implantar versão sem verificação e fixa uma versão conhecida em produção | Implantação de produção é manual, por tag | Aceita |

## Pontos em aberto

- Autenticação e separação de contas de usuários reais: previsto para o Capítulo 13 (Segurança e Privacidade).
- Implantação: Render, conforme A-10 e A-11; ver `OPERACAO.md`.

## Histórico de revisão

- 2026-09-24: primeira versão do `ARQUITETURA.md` (Encontro 7).
- 2026-11-30: correção do tamanho da equipe (3 pessoas), rotas de `/api/metas`, verificações de data e repetições (`RN-02`, `RN-03`) e decisão `A-05`.
- 2026-12-02: decisões A-10 (plataforma) e A-11 (CI/CD).
- 2026-12-07: extração da camada de persistência SQLite de `main.py` para `banco.py` (`DT-01`).
