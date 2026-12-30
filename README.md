# AgroVila Rica — Sistema de Gestão de ATER

Sistema web desenvolvido para apoiar a gestão de **Assistência Técnica e Extensão Rural (ATER)** da Secretaria de Agricultura de Vila Rica / MT, permitindo o cadastro de produtores e propriedades com GPS, registro de visitas técnicas com suporte offline e painel de indicadores gerenciais.

---

## Funcionalidades do MVP

* **Fatia 1 — Autenticação e Perfis:** Login com senhas protegidas por hash (`werkzeug.security`) e controle de sessão para os perfis `tecnico` e `secretario`.
* **Fatia 2 — Produtores e Propriedades com GPS:** Cadastro relacional de produtores e propriedades rurais, incluindo atividade principal, área em hectares e captura de coordenadas via GPS do navegador.
* **Fatia 3 — Visitas Técnicas Offline + Sincronização:** Gravação local imediata no aparelho (`localStorage`) mesmo sem internet, com identificador único (`uuid_local`) para evitar duplicação ao sincronizar em lote com o servidor (`/api/visitas/sync`).
* **Fatia 4 — Painel do Secretário:**
  * 4 indicadores principais (produtores cadastrados, visitas no mês, propriedades com GPS e alertas de +90 dias sem visita);
  * Gráfico de propriedades por atividade (Chart.js);
  * Mapa interativo das propriedades com coordenadas GPS (Leaflet / OpenStreetMap);
  * Exportação de relatório de visitas em CSV (`/api/visitas/csv`).

---

## Estrutura de Arquivos

```text
agrovila-rica/
├── app.py                  # Servidor Flask, rotas e APIs
├── database.py             # Criação do banco SQLite e carga inicial de usuários
├── requirements.txt        # Dependências Python (Flask e gunicorn)
├── .gitignore              # Ignora arquivos temporários e banco local (*.db)
└── templates/
    ├── login.html          # Tela de login
    ├── produtores.html     # Cadastro e listagem de produtores/propriedades
    ├── visitas.html        # Registro offline e sincronização de visitas
    └── dashboard.html      # Painel gerencial do secretário