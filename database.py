# =============================================================================
# IMPORTAÇÕES
# =============================================================================
import sqlite3                                      # Biblioteca nativa do Python para trabalhar com bancos SQLite
from werkzeug.security import generate_password_hash  # Transforma senhas em texto puro em um hash seguro (embaralhado)

# Nome do arquivo do banco de dados local (criado na raiz do projeto)
DB_NAME = "agrovila.db"


# =============================================================================
# FUNÇÃO DE CONEXÃO: conectar()
# Abre uma conexão com o SQLite já configurada para uso seguro e prático.
# =============================================================================
def conectar():
    conn = sqlite3.connect(DB_NAME)

    # Permite acessar os campos pelo nome da coluna (ex.: usuario["nome"])
    # em vez de depender da posição numérica (ex.: usuario[1]).
    conn.row_factory = sqlite3.Row

    # No SQLite, a verificação de chaves estrangeiras vem desligada por padrão.
    # Este comando liga a proteção para impedir, por exemplo, cadastrar uma
    # visita para uma propriedade que não existe.
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# =============================================================================
# FUNÇÃO DE INICIALIZAÇÃO: inicializar_banco()
# Cria as tabelas (se ainda não existirem) e insere os usuários de teste.
# =============================================================================
def inicializar_banco():
    conn = conectar()
    cursor = conn.cursor()

    # -------------------------------------------------------------------------
    # FATIA 1 — TABELA: usuarios
    # Guarda quem pode acessar o sistema e qual é o nível de permissão.
    # -------------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,  -- Identificador único gerado automaticamente
            nome TEXT NOT NULL,                    -- Nome completo exibido na interface
            login TEXT NOT NULL UNIQUE,            -- UNIQUE impede dois usuários com o mesmo login
            senha_hash TEXT NOT NULL,              -- Nunca salvamos a senha real, apenas o hash
            -- CHECK trava a coluna para aceitar somente os três perfis previstos
            perfil TEXT NOT NULL CHECK (perfil IN ('tecnico', 'secretario','admin'))
        )
    """)

    # -------------------------------------------------------------------------
    # FATIA 2 — TABELA: produtores
    # Guarda os dados básicos de cada produtor rural atendido.
    # -------------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS produtores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf_dap TEXT,                                      -- Opcional (pode ficar vazio / NULL)
            telefone TEXT,                                     -- Opcional
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,     -- Preenche data/hora de criação sozinho
            atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP  -- Data/hora de referência para atualizações
        )
    """)

    # -------------------------------------------------------------------------
    # FATIA 2 — TABELA: propriedades
    # Um produtor pode ter uma ou mais propriedades (relacionamento 1:N).
    # -------------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS propriedades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            produtor_id INTEGER NOT NULL,          -- Aponta para o dono da propriedade na tabela 'produtores'
            nome TEXT NOT NULL,
            latitude REAL,                         -- REAL guarda números decimais (coordenadas GPS)
            longitude REAL,
            area_hectares REAL,
            atividade_principal TEXT NOT NULL CHECK (atividade_principal IN ('Pecuária', 'Feijão', 'Látex', 'Outro')),
            atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            -- Chave estrangeira: garante que produtor_id exista na tabela 'produtores'
            FOREIGN KEY (produtor_id) REFERENCES produtores (id)
        )
    """)

    # -------------------------------------------------------------------------
    # FATIA 3 — TABELA: visitas
    # Registra os atendimentos de campo sincronizados do aparelho do técnico.
    # -------------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS visitas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            -- Código único gerado no aparelho (offline). A trava UNIQUE impede que
            -- a mesma visita seja gravada duas vezes se a sincronização se repetir.
            uuid_local TEXT NOT NULL UNIQUE,
            propriedade_id INTEGER NOT NULL,       -- Propriedade que recebeu a visita
            usuario_id INTEGER NOT NULL,           -- Técnico que realizou e sincronizou a visita
            data_visita TEXT NOT NULL,             -- Salva no formato ISO 'AAAA-MM-DD'
            tipo_visita TEXT NOT NULL,
            descricao TEXT NOT NULL,
            sincronizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (propriedade_id) REFERENCES propriedades (id),
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        )
    """)

    # -------------------------------------------------------------------------
    # CARGA INICIAL: usuários de teste
    # Cada tupla segue a ordem: (nome, login, senha_hash, perfil)
    # -------------------------------------------------------------------------
    usuarios_teste = [
        ("João Silva", "joao.silva", generate_password_hash("123456"), "tecnico"),
        ("Maria Souza", "maria.souza", generate_password_hash("123456"), "secretario"),
        ("Administrador", "admin", generate_password_hash("123456"), "admin"),
    ]

    # INSERT OR IGNORE insere o usuário apenas se o login ainda não existir no banco.
    # Assim, reiniciar o servidor não gera erro nem duplica os usuários de teste.
    for nome, login, senha_hash, perfil in usuarios_teste:
        cursor.execute("""
            INSERT OR IGNORE INTO usuarios (nome, login, senha_hash, perfil)
            VALUES (?, ?, ?, ?)
        """, (nome, login, senha_hash, perfil))

    # Salva todas as alterações no arquivo agrovila.db e fecha a conexão
    conn.commit()
    conn.close()
    print("Banco de dados atualizado com sucesso!")


# =============================================================================
# EXECUÇÃO DIRETA
# Este bloco só roda se você executar 'py database.py' diretamente no terminal.
# Quando importado pelo app.py, apenas as funções acima ficam disponíveis.
# =============================================================================
if __name__ == "__main__":
    inicializar_banco()