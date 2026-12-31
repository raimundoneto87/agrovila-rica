# AgroVila Rica — Sistema de Gestão ATER

Sistema web para gestão de **Assistência Técnica e Extensão Rural (ATER)**, desenvolvido como evolução do projeto **AgroVila Rica** no Curso de Especialização em Agrocomputação.

A aplicação permite o cadastro de produtores e propriedades com coordenadas GPS, o registro **offline-first** de visitas técnicas em campo, o acompanhamento gerencial por indicadores/mapa e a gestão de usuários por perfil de acesso.

---

## Funcionalidades

- **Autenticação por perfil de acesso** (senhas protegidas com hash via `werkzeug.security`):
  - **Técnico (`tecnico`):** cadastro de produtores/propriedades e registro/sincronização de visitas.
  - **Secretário (`secretario`):** painel gerencial com indicadores, gráficos, mapa e exportação de relatórios.
  - **Administrador (`admin`):** gerenciamento e cadastro de novos usuários do sistema (`/usuarios`).
- **Cadastro de Produtores e Propriedades (`/produtores`):** relacionamento 1:N com captura de coordenadas GPS pelo navegador.
- **Visitas Técnicas Offline-First (`/visitas`):**
  - Salvamento local no navegador via `localStorage` quando não há conexão.
  - Identificador único (`uuid_local`) para evitar duplicação na sincronização.
  - Sincronização em lote pela API `POST /api/visitas/sync` (`INSERT OR IGNORE`).
- **Painel Gerencial (`/dashboard`):**
  - 4 KPIs (total de produtores, visitas no mês, propriedades com GPS e alertas de +90 dias sem visita).
  - Gráfico de propriedades por atividade (**Chart.js**).
  - Mapa interativo com pinos GPS (**Leaflet + OpenStreetMap**).
  - Exportação de todas as visitas em **CSV** (`/api/visitas/csv`, compatível com Excel em UTF-8).
- **Código comentado:** todos os arquivos Python e HTML possuem comentários explicativos para facilitar aprendizado, manutenção e documentação.

---

## Estrutura do Projeto

```text
agrovila-rica/
├── app.py                  # Servidor Flask, rotas, APIs e regras de acesso
├── database.py             # Conexão SQLite, criação das tabelas e carga inicial
├── requirements.txt        # Dependências Python (Flask, gunicorn)
├── templates/
│   ├── login.html          # Tela de autenticação
│   ├── produtores.html     # Cadastro e listagem de produtores/propriedades (GPS)
│   ├── visitas.html        # Registro offline e sincronização de visitas
│   ├── dashboard.html      # Painel gerencial (KPIs, Chart.js, Leaflet e CSV)
│   └── usuarios.html       # Cadastro e listagem de usuários (exclusivo admin)
└── README.md               # Documentação do projeto