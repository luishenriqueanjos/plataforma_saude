# Operação

## Onde roda
- Plataforma: Render (plano gratuito), serviço web `plataforma_saude`, em https://plataforma-saude-q6w4.onrender.com. Produção recebe apenas tags; o `main` vai à homologação.
- Banco: SQLite (arquivo). No plano gratuito do Render o disco é efêmero: os dados voltam ao estado inicial a cada reinício (aceito, dados sintéticos; decisão A-10).

## Configuração (variáveis de ambiente)
| Variável | Uso | Padrão |
| :--- | :--- | :--- |
| `VERSAO` | Tag em execução, devolvida por `/saude` | `desenvolvimento` |
| `URL_DO_BANCO` | Caminho do arquivo SQLite | `treinos.db` na pasta do projeto |
| `PORT` | Porta do servidor | `5000` |

Sem valores no repositório; `.env.example` mostra os nomes.

## Implantar uma versão
1. Confirmar verificação verde no `main` (ruff e pytest).
2. Copiar o arquivo do banco (cópia de segurança).
3. Criar a tag anotada: `git tag -a vX.Y.Z -m "vX.Y.Z"` e `git push origin vX.Y.Z`.
4. Implantar a tag e definir `VERSAO=vX.Y.Z`.
5. Verificar: `GET /saude` deve responder 200 com a versão nova; abrir a página inicial e salvar um treino de teste.
6. Registrar no histórico abaixo.

## Voltar à versão anterior
1. Implantar a tag anterior com `VERSAO` dela.
2. Se o banco mudou, restaurar a cópia feita no passo 2.
3. Conferir `GET /saude`.

## Tarefa agendada
Não há tarefas agendadas.

## Cópia de segurança
- Antes de cada implantação (cópia do arquivo do banco).
- Restauração de teste: _a registrar (data e tempo)_.

## Responsável pelos alertas
Luis Henrique Anjos de Oliveira

## Histórico de implantações
| Tag | Data | Responsável |
| :--- | :--- | :--- |
| v1.0.0 | 2026-12-02 | Luis Henrique |
