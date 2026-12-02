# Dados pessoais

O sistema não tem login nem cadastro de pessoas. Só existe o usuário de teste fixo (`id = 1`). Os dados de treino e metas (carga, repetições, água, sono) são tratados como dados de saúde; por isso só dados fictícios entram em exemplos, testes e demonstrações. Conferência a cada marco em `CHECKLIST_PRIVACIDADE.md`.

| Dado | Finalidade | Quem acessa | Onde fica | Retenção |
| :--- | :--- | :--- | :--- | :--- |
| Treino (data), exercício (nome), série (repetições, carga) | Registrar e acompanhar a evolução dos treinos | Usuário do sistema | Tabelas `TREINO`, `EXERCICIO`, `SERIE` (SQLite) | Até o usuário excluir o treino |
| Meta diária e progresso (água, sono) | Acompanhar metas do dia | Usuário do sistema | Tabela `META` | Enquanto a meta existir |
| Histórico de metas | Mostrar evolução ao longo dos dias | Usuário do sistema | Tabela `META_HISTORICO` | _a decidir com o professor_ |
| Registro de eventos (logs) | Diagnosticar falhas | Equipe | Saída padrão do servidor | Conforme a plataforma; sem corpo de requisição nem segredos |
| Endereço IP do navegador | Carregar a fonte do Google Fonts | Google | Fora do sistema | Política do Google |

## Perguntas em aberto
- Por quanto tempo guardar o histórico de metas?
- Hospedar a fonte localmente para não expor o IP ao Google?
