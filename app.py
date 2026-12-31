# =============================================================================
# IMPORTAÇÕES DE BIBLIOTECAS
# =============================================================================
import csv                              # Gera arquivos no formato CSV (planilha)
import io                               # Cria um "arquivo em memória" para montar o CSV sem salvar no disco
import sqlite3                          # Trata erros de integridade do banco (ex.: login duplicado)
from datetime import date, timedelta    # Trabalha com datas (data de hoje e cálculo de -90 dias)

from flask import (
    Flask,              # Cria a aplicação web
    render_template,    # Carrega arquivos HTML da pasta 'templates' e injeta dados neles
    request,            # Lê dados enviados pelo navegador (formulários, JSON, método GET/POST)
    redirect,           # Redireciona o usuário para outra rota/página
    session,            # Guarda informações temporárias do usuário logado (ex.: id, nome, perfil)
    url_for,            # Gera o endereço de uma rota pelo nome da função Python
    jsonify,            # Converte dicionários/listas Python em resposta JSON (para APIs)
    Response            # Permite devolver respostas customizadas (ex.: download do CSV)
)
from werkzeug.security import check_password_hash, generate_password_hash  # Compara a senha digitada com o hash salvo no banco

# Funções criadas por nós no arquivo database.py
from database import conectar, inicializar_banco

# =============================================================================
# CONFIGURAÇÃO INICIAL DO SERVIDOR FLASK
# =============================================================================
app = Flask(__name__)

# Chave usada pelo Flask para assinar e proteger os dados da sessão (cookies).
# Em produção, o ideal é guardar essa chave em uma variável de ambiente no Render.
app.secret_key = "chave-local-de-teste-agrovila"

# Garante que o arquivo agrovila.db, todas as tabelas e os usuários de teste
# existam assim que o servidor subir (seja no seu PC ou no Render).
inicializar_banco()


# =============================================================================
# ROTA INICIAL: /
# Redireciona o usuário conforme o estado de login e o perfil.
# =============================================================================
@app.route("/")
def inicio():
    if "usuario_id" in session:
        if session.get("usuario_perfil") == "admin":
            return redirect(url_for("usuarios"))
        if session.get("usuario_perfil") == "secretario":
            return redirect(url_for("dashboard"))
        return redirect(url_for("produtores"))
    return redirect(url_for("login"))


# =============================================================================
# ROTA DE AUTENTICAÇÃO: /login
# GET  -> mostra a tela de login
# POST -> recebe login/senha, valida no banco e abre a sessão
# =============================================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    erro = None

    # Se o usuário clicou em "Entrar", o formulário chega via POST
    if request.method == "POST":
        login_digitado = request.form["login"].strip()  # .strip() remove espaços sobrando nas pontas
        senha_digitada = request.form["senha"]

        # Busca o usuário pelo login usando '?' (evita falhas de segurança / SQL Injection)
        conn = conectar()
        usuario = conn.execute(
            "SELECT * FROM usuarios WHERE login = ?", (login_digitado,)
        ).fetchone()  # fetchone() retorna 1 registro ou None se não encontrar
        conn.close()

        # Verifica se o usuário existe E se a senha confere com o hash embaralhado do banco
        if usuario and check_password_hash(usuario["senha_hash"], senha_digitada):
            # Salva os dados básicos na sessão para as próximas páginas saberem quem está logado
            session["usuario_id"] = usuario["id"]
            session["usuario_nome"] = usuario["nome"]
            session["usuario_perfil"] = usuario["perfil"]

            # Direciona cada perfil para a sua tela principal
            if session.get("usuario_perfil") == "admin":
               return redirect(url_for("usuarios"))
            if session.get("usuario_perfil") == "secretario":
               return redirect(url_for("dashboard"))
            return redirect(url_for("produtores"))
        else:
            erro = "Usuário ou senha inválidos."

    # Renderiza login.html enviando a variável 'erro' (None ou mensagem de falha)
    return render_template("login.html", erro=erro)


# =============================================================================
# ROTA DO PAINEL GERENCIAL: /dashboard
# Calcula os 4 KPIs, dados do gráfico, pontos do mapa e alertas de +90 dias.
# =============================================================================
@app.route("/dashboard")
def dashboard():
    # Proteção: se não estiver logado, volta para o login
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    # Prepara as referências de data no formato ISO (AAAA-MM e AAAA-MM-DD)
    hoje = date.today()
    mes_atual = hoje.strftime("%Y-%m")
    limite_90_dias = (hoje - timedelta(days=90)).isoformat()

    conn = conectar()

    # KPI 1: Total de produtores cadastrados
    total_produtores = conn.execute(
        "SELECT COUNT(*) AS total FROM produtores"
    ).fetchone()["total"]

    # KPI 2: Visitas realizadas no mês atual (compara os 7 primeiros caracteres: 'AAAA-MM')
    visitas_mes = conn.execute(
        "SELECT COUNT(*) AS total FROM visitas WHERE substr(data_visita, 1, 7) = ?",
        (mes_atual,)
    ).fetchone()["total"]

    # KPI 3: Propriedades que possuem latitude e longitude preenchidas
    propriedades_gps = conn.execute(
        "SELECT COUNT(*) AS total FROM propriedades WHERE latitude IS NOT NULL AND longitude IS NOT NULL"
    ).fetchone()["total"]

    # Dados para o gráfico de barras (agrupa e conta propriedades por atividade)
    atividades_rows = conn.execute("""
        SELECT atividade_principal, COUNT(*) AS total
        FROM propriedades
        GROUP BY atividade_principal
        ORDER BY total DESC
    """).fetchall()
    # Separa em duas listas simples para o Chart.js usar no HTML
    labels_atividades = [row["atividade_principal"] for row in atividades_rows]
    valores_atividades = [row["total"] for row in atividades_rows]

    # Dados para o mapa (Leaflet): apenas propriedades com GPS válido
    pontos_rows = conn.execute("""
        SELECT
            p.nome AS produtor_nome,
            pr.nome AS propriedade_nome,
            pr.atividade_principal,
            pr.latitude,
            pr.longitude
        FROM propriedades pr
        JOIN produtores p ON p.id = pr.produtor_id
        WHERE pr.latitude IS NOT NULL AND pr.longitude IS NOT NULL
    """).fetchall()
    # Converte cada linha do SQLite em dicionário comum para poder virar JSON no template
    pontos_mapa = [dict(row) for row in pontos_rows]

    # KPI 4 / Alerta: propriedades nunca visitadas (NULL) ou com última visita anterior a 90 dias.
    # LEFT JOIN mantém propriedades mesmo que ainda não tenham nenhuma visita registrada.
    alertas_90_dias = conn.execute("""
        SELECT
            p.nome AS produtor_nome,
            pr.nome AS propriedade_nome,
            pr.atividade_principal,
            MAX(v.data_visita) AS ultima_visita
        FROM propriedades pr
        JOIN produtores p ON p.id = pr.produtor_id
        LEFT JOIN visitas v ON v.propriedade_id = pr.id
        GROUP BY pr.id
        HAVING ultima_visita IS NULL OR ultima_visita < ?
        ORDER BY ultima_visita ASC
    """, (limite_90_dias,)).fetchall()

    conn.close()

    # Envia todos os dados calculados para o template dashboard.html
    return render_template(
        "dashboard.html",
        total_produtores=total_produtores,
        visitas_mes=visitas_mes,
        propriedades_gps=propriedades_gps,
        labels_atividades=labels_atividades,
        valores_atividades=valores_atividades,
        pontos_mapa=pontos_mapa,
        alertas_90_dias=alertas_90_dias
    )


# =============================================================================
# ROTA DE EXPORTAÇÃO: /api/visitas/csv
# Gera e baixa um arquivo CSV com todas as visitas sincronizadas no servidor.
# =============================================================================
@app.route("/api/visitas/csv")
def exportar_visitas_csv():
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    conn = conectar()
    rows = conn.execute("""
        SELECT
            v.data_visita,
            p.nome AS produtor_nome,
            pr.nome AS propriedade_nome,
            pr.atividade_principal,
            v.tipo_visita,
            u.nome AS tecnico_nome,
            v.descricao
        FROM visitas v
        JOIN propriedades pr ON pr.id = v.propriedade_id
        JOIN produtores p ON p.id = pr.produtor_id
        JOIN usuarios u ON u.id = v.usuario_id
        ORDER BY v.data_visita DESC, v.id DESC
    """).fetchall()
    conn.close()

    # Monta o CSV na memória usando ';' como separador (padrão do Excel em português)
    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";")

    # Cabeçalho da planilha
    escritor.writerow([
        "Data da Visita", "Produtor", "Propriedade",
        "Atividade", "Tipo de Visita", "Técnico", "Descrição"
    ])

    # Linhas com os registros das visitas
    for r in rows:
        escritor.writerow([
            r["data_visita"], r["produtor_nome"], r["propriedade_nome"],
            r["atividade_principal"], r["tipo_visita"], r["tecnico_nome"], r["descricao"]
        ])

    # "\ufeff" (BOM UTF-8) faz o Excel abrir acentos (ç, ã, é) corretamente
    return Response(
        "\ufeff" + saida.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=relatorio_visitas_agrovila.csv"}
    )


# =============================================================================
# ROTA DE PRODUTORES E PROPRIEDADES: /produtores
# GET  -> lista produtores/propriedades cadastrados
# POST -> cadastra novo produtor e sua propriedade ligada a ele
# =============================================================================
@app.route("/produtores", methods=["GET", "POST"])
def produtores():
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    mensagem = None
    erro = None
    conn = conectar()

    if request.method == "POST":
        # Lê os campos enviados pelo formulário (campos opcionais vazios viram None)
        nome = request.form["nome"].strip()
        cpf_dap = request.form["cpf_dap"].strip() or None
        telefone = request.form["telefone"].strip() or None
        propriedade = request.form["propriedade"].strip()
        atividade = request.form["atividade"]
        area_texto = request.form["area"].strip()
        lat_texto = request.form["latitude"].strip()
        lon_texto = request.form["longitude"].strip()

        if not nome or not propriedade:
            erro = "Preencha pelo menos o nome do produtor e o nome da propriedade."
        else:
            try:
                # Converte textos numéricos para decimal (float), se preenchidos
                area = float(area_texto) if area_texto else None
                latitude = float(lat_texto) if lat_texto else None
                longitude = float(lon_texto) if lon_texto else None

                cursor = conn.cursor()

                # 1º: insere o produtor e captura o ID gerado automaticamente
                cursor.execute("""
                    INSERT INTO produtores (nome, cpf_dap, telefone)
                    VALUES (?, ?, ?)
                """, (nome, cpf_dap, telefone))
                produtor_id = cursor.lastrowid

                # 2º: insere a propriedade ligada àquele produtor_id
                cursor.execute("""
                    INSERT INTO propriedades (produtor_id, nome, latitude, longitude, area_hectares, atividade_principal)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (produtor_id, propriedade, latitude, longitude, area, atividade))

                # Confirma as duas gravações no banco
                conn.commit()
                mensagem = "Produtor e propriedade cadastrados com sucesso!"
            except ValueError:
                erro = "Verifique os valores numéricos de área, latitude e longitude."

    # Busca todos os produtores com suas propriedades (mais recentes primeiro)
    lista = conn.execute("""
        SELECT
            p.nome AS produtor_nome,
            p.cpf_dap,
            pr.nome AS propriedade_nome,
            pr.atividade_principal,
            pr.area_hectares,
            pr.latitude,
            pr.longitude
        FROM produtores p
        JOIN propriedades pr ON pr.produtor_id = p.id
        ORDER BY p.id DESC
    """).fetchall()
    conn.close()

    return render_template("produtores.html", lista=lista, mensagem=mensagem, erro=erro)


# =============================================================================
# ROTA DE VISITAS TÉCNICAS: /visitas
# Carrega a tela de registro offline e exibe as visitas já sincronizadas.
# =============================================================================
@app.route("/visitas")
def visitas():
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    conn = conectar()

    # Lista para preencher o campo <select> de propriedades no formulário
    propriedades = conn.execute("""
        SELECT pr.id, pr.nome AS propriedade_nome, p.nome AS produtor_nome
        FROM propriedades pr
        JOIN produtores p ON p.id = pr.produtor_id
        ORDER BY p.nome
    """).fetchall()

    # Lista de visitas que já foram enviadas e gravadas no servidor
    visitas_servidor = conn.execute("""
        SELECT
            v.data_visita,
            v.tipo_visita,
            v.descricao,
            p.nome AS produtor_nome,
            pr.nome AS propriedade_nome,
            u.nome AS tecnico_nome
        FROM visitas v
        JOIN propriedades pr ON pr.id = v.propriedade_id
        JOIN produtores p ON p.id = pr.produtor_id
        JOIN usuarios u ON u.id = v.usuario_id
        ORDER BY v.id DESC
    """).fetchall()
    conn.close()

    return render_template("visitas.html", propriedades=propriedades, visitas_servidor=visitas_servidor)


# =============================================================================
# API DE SINCRONIZAÇÃO EM LOTE: /api/visitas/sync
# Recebe um JSON com visitas pendentes salvas no localStorage do aparelho.
# =============================================================================
@app.route("/api/visitas/sync", methods=["POST"])
def sync_visitas():
    # Como é uma API (chamada pelo JavaScript), retorna JSON e erro 401 se não estiver logado
    if "usuario_id" not in session:
        return jsonify({"erro": "Não autenticado"}), 401

    dados = request.get_json() or {}
    lote = dados.get("visitas", [])
    resultados = []

    conn = conectar()
    cursor = conn.cursor()

    for item in lote:
        try:
            # INSERT OR IGNORE garante idempotência: se o mesmo uuid_local já existir
            # no banco, ele não duplica o registro e não gera erro.
            cursor.execute("""
                INSERT OR IGNORE INTO visitas
                (uuid_local, propriedade_id, usuario_id, data_visita, tipo_visita, descricao)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                item["uuid_local"],
                item["propriedade_id"],
                session["usuario_id"],
                item["data_visita"],
                item["tipo_visita"],
                item["descricao"],
            ))
            resultados.append({"uuid_local": item["uuid_local"], "status": "ok"})
        except Exception:
            # Se falhar um item específico, marca como erro para seguir pendente no aparelho
            resultados.append({"uuid_local": item.get("uuid_local"), "status": "erro"})

    conn.commit()
    conn.close()

    # Devolve ao JavaScript quais visitas foram confirmadas com sucesso
    return jsonify({"resultados": resultados})

# =============================================================================
# ROTA DE GESTÃO DE USUÁRIOS: /usuarios
# Acesso restrito ao perfil 'admin'.
# GET  -> lista usuários cadastrados
# POST -> cadastra um novo usuário com senha protegida por hash
# =============================================================================
@app.route("/usuarios", methods=["GET", "POST"])
def usuarios():
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    # Trava de permissão: técnico e secretário são redirecionados para fora desta tela
    if session.get("usuario_perfil") != "admin":
        if session.get("usuario_perfil") == "secretario":
            return redirect(url_for("dashboard"))
        return redirect(url_for("produtores"))

    mensagem = None
    erro = None
    conn = conectar()

    if request.method == "POST":
        nome = request.form["nome"].strip()
        login_novo = request.form["login"].strip().lower()
        senha_nova = request.form["senha"]
        perfil_novo = request.form["perfil"]

        if not nome or not login_novo or len(senha_nova) < 6:
            erro = "Preencha nome, login e uma senha com pelo menos 6 caracteres."
        elif perfil_novo not in ("tecnico", "secretario", "admin"):
            erro = "Perfil inválido."
        else:
            try:
                conn.execute("""
                    INSERT INTO usuarios (nome, login, senha_hash, perfil)
                    VALUES (?, ?, ?, ?)
                """, (nome, login_novo, generate_password_hash(senha_nova), perfil_novo))
                conn.commit()
                mensagem = f"Usuário '{login_novo}' cadastrado com sucesso!"
            except sqlite3.IntegrityError:
                erro = f"O login '{login_novo}' já existe. Escolha outro."

    # Nunca buscamos nem enviamos a coluna senha_hash para o HTML
    lista = conn.execute("""
        SELECT id, nome, login, perfil
        FROM usuarios
        ORDER BY id DESC
    """).fetchall()
    conn.close()

    return render_template("usuarios.html", lista=lista, mensagem=mensagem, erro=erro)

# =============================================================================
# ROTA DE LOGOUT: /logout
# Limpa os dados da sessão do navegador e volta para a tela de login.
# =============================================================================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# =============================================================================
# PONTO DE ENTRADA PARA EXECUÇÃO LOCAL
# No Render, quem sobe o servidor é o gunicorn ('gunicorn app:app').
# =============================================================================
if __name__ == "__main__":
    app.run(debug=True)