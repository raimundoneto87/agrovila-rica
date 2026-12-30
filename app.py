from flask import Flask

app = Flask(__name__)

@app.route("/")
def inicio():
    return "<h1>AgroVila Rica</h1><p>O servidor Flask está funcionando!</p>"

if __name__ == "__main__":
    app.run(debug=True)