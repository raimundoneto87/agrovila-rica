import sqlite3
from werkzeug.security import generate_password_hash

DB_NAME = "agrovila.db"

def conectar():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def inicializar_banco():
    conn = conectar()
    cursor = conn.cursor()

    # Fatia 1: Usuários
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            login TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL,
            perfil TEXT NOT NULL CHECK (perfil IN ('tecnico', 'secretario'))
        )
    """)

    # Fatia 2: Produtores
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS produtores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf_dap TEXT,
            telefone TEXT,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Fatia 2: Propriedades
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS propriedades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produtor_id INTEGER NOT NULL,
            nome TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            area_hectares REAL,
            atividade_principal TEXT NOT NULL CHECK (atividade_principal IN ('Pecuária', 'Feijão', 'Látex', 'Outro')),
            atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (produtor_id) REFERENCES produtores (id)
        )
    """)

    # Fatia 3: Visitas técnicas (com uuid_local para evitar duplicação na sincronização)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS visitas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uuid_local TEXT NOT NULL UNIQUE,
            propriedade_id INTEGER NOT NULL,
            usuario_id INTEGER NOT NULL,
            data_visita TEXT NOT NULL,
            tipo_visita TEXT NOT NULL,
            descricao TEXT NOT NULL,
            sincronizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (propriedade_id) REFERENCES propriedades (id),
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        )
    """)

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
    print("Banco de dados atualizado com sucesso!")

if __name__ == "__main__":
    inicializar_banco()