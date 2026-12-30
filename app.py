import csv
import io
from datetime import date, timedelta
from flask import Flask, render_template, request, redirect, session, url_for, jsonify, Response
from werkzeug.security import check_password_hash
from database import conectar, inicializar_banco

app = Flask(__name__)
app.secret_key = "chave-local-de-teste-agrovila"

inicializar_banco()

@app.route("/")
def inicio():
    if "usuario_id" in session:
        if session.get("usuario_perfil") == "secretario":
            return redirect(url_for("dashboard"))
        return redirect(url_for("produtores"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    erro = None
    if request.method == "POST":
        login_digitado = request.form["login"].strip()
        senha_digitada = request.form["senha"]

        conn = conectar()
        usuario = conn.execute(
            "SELECT * FROM usuarios WHERE login = ?", (login_digitado,)
        ).fetchone()
        conn.close()

        if usuario and check_password_hash(usuario["senha_hash"], senha_digitada):
            session["usuario_id"] = usuario["id"]
            session["usuario_nome"] = usuario["nome"]
            session["usuario_perfil"] = usuario["perfil"]
            if usuario["perfil"] == "secretario":
                return redirect(url_for("dashboard"))
            return redirect(url_for("produtores"))
        else:
            erro = "Usuário ou senha inválidos."

    return render_template("login.html", erro=erro)

@app.route("/dashboard")
def dashboard():
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    hoje = date.today()
    mes_atual = hoje.strftime("%Y-%m")
    limite_90_dias = (hoje - timedelta(days=90)).isoformat()

    conn = conectar()

    total_produtores = conn.execute(
        "SELECT COUNT(*) AS total FROM produtores"
    ).fetchone()["total"]

    visitas_mes = conn.execute(
        "SELECT COUNT(*) AS total FROM visitas WHERE substr(data_visita, 1, 7) = ?",
        (mes_atual,)
    ).fetchone()["total"]

    propriedades_gps = conn.execute(
        "SELECT COUNT(*) AS total FROM propriedades WHERE latitude IS NOT NULL AND longitude IS NOT NULL"
    ).fetchone()["total"]

    atividades_rows = conn.execute("""
        SELECT atividade_principal, COUNT(*) AS total
        FROM propriedades
        GROUP BY atividade_principal
        ORDER BY total DESC
    """).fetchall()
    labels_atividades = [row["atividade_principal"] for row in atividades_rows]
    valores_atividades = [row["total"] for row in atividades_rows]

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
    pontos_mapa = [dict(row) for row in pontos_rows]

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

    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";")
    escritor.writerow([
        "Data da Visita", "Produtor", "Propriedade",
        "Atividade", "Tipo de Visita", "Técnico", "Descrição"
    ])
    for r in rows:
        escritor.writerow([
            r["data_visita"], r["produtor_nome"], r["propriedade_nome"],
            r["atividade_principal"], r["tipo_visita"], r["tecnico_nome"], r["descricao"]
        ])

    return Response(
        "\ufeff" + saida.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=relatorio_visitas_agrovila.csv"}
    )

@app.route("/produtores", methods=["GET", "POST"])
def produtores():
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    mensagem = None
    erro = None
    conn = conectar()

    if request.method == "POST":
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
                area = float(area_texto) if area_texto else None
                latitude = float(lat_texto) if lat_texto else None
                longitude = float(lon_texto) if lon_texto else None

                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO produtores (nome, cpf_dap, telefone)
                    VALUES (?, ?, ?)
                """, (nome, cpf_dap, telefone))
                produtor_id = cursor.lastrowid

                cursor.execute("""
                    INSERT INTO propriedades (produtor_id, nome, latitude, longitude, area_hectares, atividade_principal)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (produtor_id, propriedade, latitude, longitude, area, atividade))

                conn.commit()
                mensagem = "Produtor e propriedade cadastrados com sucesso!"
            except ValueError:
                erro = "Verifique os valores numéricos de área, latitude e longitude."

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

@app.route("/visitas")
def visitas():
    if "usuario_id" not in session:
        return redirect(url_for("login"))

    conn = conectar()
    propriedades = conn.execute("""
        SELECT pr.id, pr.nome AS propriedade_nome, p.nome AS produtor_nome
        FROM propriedades pr
        JOIN produtores p ON p.id = pr.produtor_id
        ORDER BY p.nome
    """).fetchall()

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

@app.route("/api/visitas/sync", methods=["POST"])
def sync_visitas():
    if "usuario_id" not in session:
        return jsonify({"erro": "Não autenticado"}), 401

    dados = request.get_json() or {}
    lote = dados.get("visitas", [])
    resultados = []

    conn = conectar()
    cursor = conn.cursor()

    for item in lote:
        try:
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
            resultados.append({"uuid_local": item.get("uuid_local"), "status": "erro"})

    conn.commit()
    conn.close()
    return jsonify({"resultados": resultados})

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)