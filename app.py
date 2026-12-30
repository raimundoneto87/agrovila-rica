from flask import Flask, render_template, request, redirect, session, url_for
from werkzeug.security import check_password_hash
from database import conectar, inicializar_banco

app = Flask(__name__)
app.secret_key = "chave-local-de-teste-agrovila"  # Em produção, ficará em variável protegida

# Garante que o banco e os usuários de teste existam ao iniciar
inicializar_banco()

@app.route("/")
def inicio():
    if "usuario_id" in session:
        return f"""
            <div style="font-family: Arial; padding: 30px;">
                <h1>Bem-vindo(a), {session['usuario_nome']}!</h1>
                <p>Perfil: <strong>{session['usuario_perfil']}</strong></p>
                <a href="/logout">Sair</a>
            </div>
        """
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
            return redirect(url_for("inicio"))
        else:
            erro = "Usuário ou senha inválidos."

    return render_template("login.html", erro=erro)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)