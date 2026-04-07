import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "tarefas.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # retorna dicts em vez de tuplas
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS categorias (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            nome    TEXT    NOT NULL UNIQUE,
            cor     TEXT    NOT NULL DEFAULT '#6B7280'
        );

        CREATE TABLE IF NOT EXISTS tarefas (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo       TEXT    NOT NULL,
            descricao    TEXT,
            categoria_id INTEGER REFERENCES categorias(id) ON DELETE SET NULL,
            prioridade   TEXT    NOT NULL DEFAULT 'media'
                             CHECK(prioridade IN ('alta', 'media', 'baixa')),
            data_limite  TEXT,
            status       TEXT    NOT NULL DEFAULT 'pendente'
                             CHECK(status IN ('pendente', 'em_andamento', 'concluida')),
            criado_em    TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%S', 'now'))
        );
    """)

    # Popula categorias padrão apenas se a tabela estiver vazia
    cursor.execute("SELECT COUNT(*) FROM categorias")
    if cursor.fetchone()[0] == 0:
        categorias_padrao = [
            ("Trabalho",  "#3B82F6"),
            ("Saúde",     "#10B981"),
            ("Estudos",   "#8B5CF6"),
            ("Pessoal",   "#F59E0B"),
            ("Finanças",  "#EF4444"),
        ]
        cursor.executemany(
            "INSERT INTO categorias (nome, cor) VALUES (?, ?)",
            categorias_padrao
        )

    conn.commit()
    conn.close()
