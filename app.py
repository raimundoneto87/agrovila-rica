from flask import Flask, render_template, request, redirect, session, url_for
from werkzeug.security import check_password_hash
from database import conectar, inicializar_banco

app = Flask(__name__)
app.secret_key = "chave-local-de-teste-agrovila"  # Em produção, ficará em variável protegida

# Garante que o banco e as tabelas existam ao iniciar
inicializar_banco()

@app.route("/")
def inicio():
    if "usuario_id" in session:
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
            return redirect(url_for("produtores"))
        else:
            erro = "Usuário ou senha inválidos."

    return render_template("login.html", erro=erro)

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

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)