import sqlite3
from werkzeug.security import generate_password_hash

DB_NAME = "agrovila.db"

def conectar():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Permite acessar colunas pelo nome
    return conn

def inicializar_banco():
    conn = conectar()
    cursor = conn.cursor()

    # Cria a tabela de usuários (Fatia 1)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            login TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL,
            perfil TEXT NOT NULL CHECK (perfil IN ('tecnico', 'secretario'))
        )
    """)

    # Insere 2 usuários de teste (se ainda não existirem)
    usuarios_teste = [
        ("João Silva", "joao.silva", generate_password_hash("123456"), "tecnico"),
        ("Maria Souza", "maria.souza", generate_password_hash("123456"), "secretario"),
    ]

    for nome, login, senha_hash, perfil in usuarios_teste:
        cursor.execute("""
            INSERT OR IGNORE INTO usuarios (nome, login, senha_hash, perfil)
            VALUES (?, ?, ?, ?)
        """, (nome, login, senha_hash, perfil))

    conn.commit()
    conn.close()
    print("Banco de dados criado e usuários de teste prontos!")

if __name__ == "__main__":
    inicializar_banco()