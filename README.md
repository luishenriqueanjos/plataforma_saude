# 🏋️ Plataforma de Hábitos Saudáveis e Performance de Treinos

A **Plataforma de Hábitos Saudáveis e Performance de Treinos** é um projeto desenvolvido para auxiliar usuários no acompanhamento de hábitos saudáveis e na organização e análise de seus treinos.

A plataforma busca centralizar informações sobre hábitos, metas, exercícios e desempenho, permitindo que o usuário acompanhe sua evolução ao longo do tempo.

# 📌 Problema

Manter hábitos saudáveis no dia a dia pode ser difícil devido à falta de acompanhamento, organização e lembretes consistentes.

Além disso, pessoas que realizam treinos estruturados muitas vezes registram informações como exercícios, séries, repetições e cargas em anotações ou planilhas genéricas, dificultando o acompanhamento da progressão e da evolução do desempenho.

A plataforma busca centralizar essas informações em um único sistema, facilitando o acompanhamento dos hábitos e a análise da performance dos treinos.

# 🎯 Público-alvo

O projeto é destinado principalmente a pessoas que desejam acompanhar seus hábitos saudáveis e sua evolução nos treinos, como:

🥗 Pessoas que desejam melhorar seus hábitos;

🏃 Pessoas que praticam atividades físicas;

🏋️ Pessoas que realizam treinamentos estruturados;

📈 Pessoas interessadas em acompanhar sua evolução e desempenho;

💪 Praticantes de musculação e outros tipos de treinamento.

# 🚀 Funcionalidades previstas

* 🥗 **Cadastro e acompanhamento de hábitos**

  O usuário poderá cadastrar hábitos saudáveis, como consumo de água, sono, exercícios e alimentação, definindo metas para acompanhar seu progresso.

* 🎯 **Metas diárias**

  O usuário poderá definir metas para seus hábitos e registrar diariamente seu cumprimento.

* 📅 **Histórico de hábitos**

  O sistema poderá armazenar o histórico dos hábitos registrados, permitindo acompanhar a evolução ao longo do tempo.

* 🏋️ **Cadastro de treinos**

  O usuário poderá cadastrar seus treinos e organizar os exercícios realizados em cada sessão.

* 📝 **Registro de exercícios**

  O sistema permitirá registrar informações como exercícios, séries, repetições e cargas utilizadas.

* 📊 **Cálculo de volume de treino**

  A partir dos registros realizados, o sistema poderá calcular o volume dos exercícios para auxiliar no acompanhamento da performance.

* 📈 **Acompanhamento da progressão**

  O usuário poderá visualizar a evolução das cargas e do desempenho nos exercícios ao longo do tempo.

* 🗓️ **Periodização de treinos**

  O sistema poderá organizar os treinos em diferentes períodos e blocos, permitindo acompanhar uma estrutura de treinamento.

* 📉 **Gráficos de evolução**

  A plataforma poderá apresentar gráficos com informações sobre a progressão de cargas, volume de treino e evolução dos hábitos.

# 🌟 Diferencial

A plataforma busca reunir, em um único sistema, o acompanhamento de **hábitos saudáveis e performance de treinos**, evitando que o usuário precise utilizar diferentes ferramentas para registrar essas informações.

O sistema também busca transformar os registros em informações úteis para o acompanhamento da evolução, utilizando históricos, cálculos e gráficos para facilitar a visualização do progresso.

# 👥 Membros da equipe

| Nome                                    | GitHub                                                                                |
| :-------------------------------------- | :------------------------------------------------------------------------------------ |
| Luis Henrique Anjos de Oliveira         | [luishenriqueanjos](https://github.com/luishenriqueanjos)                             |
| Arthur Sidarta Fernandes de Souza Lima  | [Sidrata](https://github.com/Sidrata)                                                 |
| Samuel Silva Andrade                    | [samuelsilvaandrade262-rgb](https://github.com/samuelsilvaandrade262-rgb)             |

## Composição do Time
- **Priorização do Backlog & Arquitetura:** Luis Henrique Anjos de Oliveira
- **Desenvolvimento (Banco de Dados & API):** Arthur Sidarta Fernandes de Souza Lima.
- **Desenvolvimento (Lógica Estatística, Front-end & Qualidade):** Samuel Silva Andrade.

## Documentação e Artefatos do Projeto
## Documentação e Artefatos do Projeto
- [Descoberta do Problema (`Descoberta.md`)](Descoberta.md)
- [Quadro de Tarefas (`QUADRO_TAREFAS.md`)](QUADRO_TAREFAS.md)
- [Estratégia e Casos de Teste (`TESTES.md`)](TESTES.md)
- [Requisitos (`Requisitos.md`)](Requisitos.md)
- [Projeto e Modelagem (`PROJETO.md`)](PROJETO.md)
- [Arquitetura (`ARQUITETURA.md`)](ARQUITETURA.md)
- [Iterações e Dívida Técnica (`ITERACOES.md`)](ITERACOES.md)
- [Processo de Desenvolvimento (`PROCESSO.md`)](PROCESSO.md)
- [Guia de Contribuição (`CONTRIBUTING.md`)](CONTRIBUTING.md)
- [Contrato da API (`contrato/operacoes.md`)](contrato/operacoes.md)
- [Checklist de Privacidade (`CHECKLIST_PRIVACIDADE.md`)](CHECKLIST_PRIVACIDADE.md)

## Como Executar

1. Certifique-se de ter o Python 3 instalado no seu sistema.
2. Clone o repositório e acesse a pasta do projeto:
```bash
   git clone https://github.com/luishenriqueanjos/plataforma_saude
   cd plataforma_saude
```
3. Instale as dependências:
```bash
   pip install -r requirements.txt
```
4. Execute a aplicação:
```bash
   python main.py
```
5. Para rodar os testes automatizados e o verificador de estilo (Cap. 12):
```bash
   pip install -r requirements-dev.txt
   python -m pytest -v
   python -m ruff check .
```
