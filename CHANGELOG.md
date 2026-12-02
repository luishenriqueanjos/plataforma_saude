# Changelog

Formato: `## [versão] - data`. Seções: Adicionado, Alterado, Corrigido.
Escrito para quem usa o sistema; refatorações não entram.

## [1.0.0] - 2026-12-02

### Adicionado
- Verificação de saúde `GET /saude`, que informa a versão em execução.
- Configuração por variáveis de ambiente (`VERSAO`, `URL_DO_BANCO`, `PORT`).

## [0.3.0] - 2026-12-02

### Adicionado
- Treino com vários exercícios e séries, evolução de cargas e painel semanal.
- Histórico de metas diárias (água e sono).

### Corrigido
- Data do treino é validada (formato AAAA-MM-DD, data real).
- Repetições devem ser números inteiros e cargas devem ser números finitos.
- Percentual da meta arredonda 12,5% para 13% e nunca passa de 100%.
- Erros internos respondem em JSON ("Erro interno.") sem detalhes técnicos.

## [0.2.0] - Review Parcial
- Entrega da HU-03 (metas diárias).

## [0.1.0]
- Primeira versão: registro de treinos.
