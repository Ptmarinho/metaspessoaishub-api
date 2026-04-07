from database import get_connection


# ─────────────────────────── CATEGORIAS ────────────────────────────

def listar_categorias():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM categorias ORDER BY nome").fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ──────────────────────────── TAREFAS ──────────────────────────────

def _row_para_dict(row):
    """Converte Row em dict e garante que campos ausentes sejam None."""
    if row is None:
        return None
    return dict(row)


def criar_tarefa(titulo, descricao, categoria_id, prioridade, data_limite, status):
    conn = get_connection()
    cursor = conn.execute(
        """INSERT INTO tarefas (titulo, descricao, categoria_id, prioridade, data_limite, status)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (titulo, descricao, categoria_id, prioridade, data_limite, status)
    )
    tarefa_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return buscar_tarefa_por_id(tarefa_id)


def listar_tarefas(status=None, categoria_id=None, prioridade=None):
    conn = get_connection()
    query = """
        SELECT t.*, c.nome AS categoria_nome, c.cor AS categoria_cor
        FROM tarefas t
        LEFT JOIN categorias c ON t.categoria_id = c.id
        WHERE 1=1
    """
    params = []

    if status:
        query += " AND t.status = ?"
        params.append(status)
    if categoria_id:
        query += " AND t.categoria_id = ?"
        params.append(categoria_id)
    if prioridade:
        query += " AND t.prioridade = ?"
        params.append(prioridade)

    query += " ORDER BY t.criado_em DESC"

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def buscar_tarefa_por_id(tarefa_id):
    conn = get_connection()
    row = conn.execute(
        """SELECT t.*, c.nome AS categoria_nome, c.cor AS categoria_cor
           FROM tarefas t
           LEFT JOIN categorias c ON t.categoria_id = c.id
           WHERE t.id = ?""",
        (tarefa_id,)
    ).fetchone()
    conn.close()
    return _row_para_dict(row)


def atualizar_tarefa(tarefa_id, titulo, descricao, categoria_id, prioridade, data_limite, status):
    conn = get_connection()
    affected = conn.execute(
        """UPDATE tarefas
           SET titulo = ?, descricao = ?, categoria_id = ?,
               prioridade = ?, data_limite = ?, status = ?
           WHERE id = ?""",
        (titulo, descricao, categoria_id, prioridade, data_limite, status, tarefa_id)
    ).rowcount
    conn.commit()
    conn.close()

    if affected == 0:
        return None
    return buscar_tarefa_por_id(tarefa_id)


def deletar_tarefa(tarefa_id):
    conn = get_connection()
    affected = conn.execute(
        "DELETE FROM tarefas WHERE id = ?", (tarefa_id,)
    ).rowcount
    conn.commit()
    conn.close()
    return affected > 0


# ──────────────────────────── RESUMO ───────────────────────────────

def obter_resumo():
    """
    Retorna contadores gerais e por categoria para o painel de resumo do frontend.
    Tarefas atrasadas: data_limite < hoje E status != 'concluida'.
    """
    conn = get_connection()

    totais = conn.execute("""
        SELECT
            COUNT(*)                                              AS total,
            SUM(status = 'pendente')                              AS pendentes,
            SUM(status = 'em_andamento')                          AS em_andamento,
            SUM(status = 'concluida')                             AS concluidas,
            SUM(
                status != 'concluida'
                AND data_limite IS NOT NULL
                AND data_limite < strftime('%Y-%m-%d', 'now')
            )                                                     AS atrasadas,
            SUM(prioridade = 'alta' AND status != 'concluida')    AS alta_prioridade
        FROM tarefas
    """).fetchone()

    por_categoria = conn.execute("""
        SELECT
            c.id,
            c.nome,
            c.cor,
            COUNT(t.id)                    AS total,
            SUM(t.status = 'concluida')    AS concluidas
        FROM categorias c
        LEFT JOIN tarefas t ON t.categoria_id = c.id
        GROUP BY c.id
        ORDER BY c.nome
    """).fetchall()

    conn.close()

    return {
        "totais": dict(totais),
        "por_categoria": [dict(r) for r in por_categoria],
    }
