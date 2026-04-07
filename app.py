from flask import Flask, request, jsonify
from flask_cors import CORS
from flasgger import Swagger
from database import init_db
import models

app = Flask(__name__)
CORS(app)  # habilita CORS para o frontend abrir index.html direto no browser

# ─────────────────────── CONFIGURAÇÃO DO SWAGGER ────────────────────────────
swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": "apispec",
            "route": "/apispec.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/apidocs",
}

swagger_template = {
    "info": {
        "title": "MetasPessoaisHub API",
        "description": (
            "API REST para gerenciamento de tarefas, hábitos e metas pessoais. "
            "Permite criar, listar, editar e deletar tarefas com categorias, "
            "prioridades, datas limite e controle de status."
        ),
        "version": "1.0.0",
        "contact": {"name": "MVP Full Stack Básico"},
    },
    "basePath": "/",
    "schemes": ["http"],
    "tags": [
        {"name": "Tarefas", "description": "CRUD completo de tarefas"},
        {"name": "Categorias", "description": "Listagem de categorias disponíveis"},
        {"name": "Resumo", "description": "Contadores e estatísticas do painel"},
    ],
    "definitions": {
        "Tarefa": {
            "type": "object",
            "properties": {
                "id":             {"type": "integer", "example": 1},
                "titulo":         {"type": "string",  "example": "Estudar Flask"},
                "descricao":      {"type": "string",  "example": "Revisar rotas e Swagger"},
                "categoria_id":   {"type": "integer", "example": 3},
                "categoria_nome": {"type": "string",  "example": "Estudos"},
                "categoria_cor":  {"type": "string",  "example": "#8B5CF6"},
                "prioridade":     {"type": "string",  "enum": ["alta", "media", "baixa"], "example": "alta"},
                "data_limite":    {"type": "string",  "format": "date", "example": "2025-12-31"},
                "status":         {"type": "string",  "enum": ["pendente", "em_andamento", "concluida"], "example": "pendente"},
                "criado_em":      {"type": "string",  "example": "2025-04-05T10:00:00"},
            }
        },
        "Erro": {
            "type": "object",
            "properties": {
                "erro": {"type": "string", "example": "Tarefa não encontrada."}
            }
        }
    }
}

swagger = Swagger(app, config=swagger_config, template=swagger_template)


# ────────────────────────────────────────────────────────────────────────────
# HELPERS
# ────────────────────────────────────────────────────────────────────────────

PRIORIDADES_VALIDAS = {"alta", "media", "baixa"}
STATUS_VALIDOS = {"pendente", "em_andamento", "concluida"}


def erro(mensagem, codigo=400):
    return jsonify({"erro": mensagem}), codigo


def validar_campos_tarefa(dados, exigir_titulo=True):
    """
    Valida os campos de entrada de uma tarefa.
    Retorna (None, None) se tudo ok, ou (mensagem, codigo) se houver erro.
    """
    titulo = dados.get("titulo", "").strip()
    if exigir_titulo and not titulo:
        return "O campo 'titulo' é obrigatório.", 400

    prioridade = dados.get("prioridade", "media")
    if prioridade not in PRIORIDADES_VALIDAS:
        return f"'prioridade' deve ser uma de: {', '.join(PRIORIDADES_VALIDAS)}.", 400

    status = dados.get("status", "pendente")
    if status not in STATUS_VALIDOS:
        return f"'status' deve ser um de: {', '.join(STATUS_VALIDOS)}.", 400

    data_limite = dados.get("data_limite")
    if data_limite:
        import re
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", data_limite):
            return "'data_limite' deve estar no formato YYYY-MM-DD.", 400

    return None, None


# ────────────────────────────────────────────────────────────────────────────
# ROTA 1 — POST /tarefa  (cria nova tarefa)
# ────────────────────────────────────────────────────────────────────────────

@app.route("/tarefa", methods=["POST"])
def criar_tarefa():
    """
    Cria uma nova tarefa.
    ---
    tags:
      - Tarefas
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - titulo
          properties:
            titulo:
              type: string
              example: "Estudar Flask"
            descricao:
              type: string
              example: "Revisar rotas e Swagger"
            categoria_id:
              type: integer
              example: 3
            prioridade:
              type: string
              enum: [alta, media, baixa]
              example: "alta"
            data_limite:
              type: string
              format: date
              example: "2025-12-31"
            status:
              type: string
              enum: [pendente, em_andamento, concluida]
              example: "pendente"
    responses:
      201:
        description: Tarefa criada com sucesso
        schema:
          $ref: '#/definitions/Tarefa'
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Erro'
    """
    dados = request.get_json(silent=True) or {}

    msg, cod = validar_campos_tarefa(dados, exigir_titulo=True)
    if msg:
        return erro(msg, cod)

    tarefa = models.criar_tarefa(
        titulo=dados["titulo"].strip(),
        descricao=dados.get("descricao", "").strip() or None,
        categoria_id=dados.get("categoria_id"),
        prioridade=dados.get("prioridade", "media"),
        data_limite=dados.get("data_limite"),
        status=dados.get("status", "pendente"),
    )
    return jsonify(tarefa), 201


# ────────────────────────────────────────────────────────────────────────────
# ROTA 2 — GET /tarefas  (lista tarefas com filtros opcionais)
# ────────────────────────────────────────────────────────────────────────────

@app.route("/tarefas", methods=["GET"])
def listar_tarefas():
    """
    Lista todas as tarefas, com filtros opcionais por status, categoria e prioridade.
    ---
    tags:
      - Tarefas
    parameters:
      - in: query
        name: status
        type: string
        enum: [pendente, em_andamento, concluida]
        description: Filtra pelo status da tarefa
      - in: query
        name: categoria_id
        type: integer
        description: Filtra pelo ID da categoria
      - in: query
        name: prioridade
        type: string
        enum: [alta, media, baixa]
        description: Filtra pela prioridade
    responses:
      200:
        description: Lista de tarefas
        schema:
          type: array
          items:
            $ref: '#/definitions/Tarefa'
    """
    status = request.args.get("status")
    categoria_id = request.args.get("categoria_id", type=int)
    prioridade = request.args.get("prioridade")

    tarefas = models.listar_tarefas(
        status=status,
        categoria_id=categoria_id,
        prioridade=prioridade,
    )
    return jsonify(tarefas), 200


# ────────────────────────────────────────────────────────────────────────────
# ROTA 3 — GET /tarefa/<id>  (busca uma tarefa)
# ────────────────────────────────────────────────────────────────────────────

@app.route("/tarefa/<int:tarefa_id>", methods=["GET"])
def buscar_tarefa(tarefa_id):
    """
    Retorna os dados de uma tarefa pelo ID.
    ---
    tags:
      - Tarefas
    parameters:
      - in: path
        name: tarefa_id
        type: integer
        required: true
        description: ID da tarefa
    responses:
      200:
        description: Tarefa encontrada
        schema:
          $ref: '#/definitions/Tarefa'
      404:
        description: Tarefa não encontrada
        schema:
          $ref: '#/definitions/Erro'
    """
    tarefa = models.buscar_tarefa_por_id(tarefa_id)
    if not tarefa:
        return erro("Tarefa não encontrada.", 404)
    return jsonify(tarefa), 200


# ────────────────────────────────────────────────────────────────────────────
# ROTA 4 — PUT /tarefa/<id>  (atualiza tarefa completa)
# ────────────────────────────────────────────────────────────────────────────

@app.route("/tarefa/<int:tarefa_id>", methods=["PUT"])
def atualizar_tarefa(tarefa_id):
    """
    Atualiza todos os campos de uma tarefa existente.
    ---
    tags:
      - Tarefas
    consumes:
      - application/json
    parameters:
      - in: path
        name: tarefa_id
        type: integer
        required: true
        description: ID da tarefa a ser atualizada
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - titulo
          properties:
            titulo:
              type: string
              example: "Estudar Flask — avançado"
            descricao:
              type: string
            categoria_id:
              type: integer
            prioridade:
              type: string
              enum: [alta, media, baixa]
            data_limite:
              type: string
              format: date
            status:
              type: string
              enum: [pendente, em_andamento, concluida]
    responses:
      200:
        description: Tarefa atualizada com sucesso
        schema:
          $ref: '#/definitions/Tarefa'
      400:
        description: Dados inválidos
        schema:
          $ref: '#/definitions/Erro'
      404:
        description: Tarefa não encontrada
        schema:
          $ref: '#/definitions/Erro'
    """
    dados = request.get_json(silent=True) or {}

    msg, cod = validar_campos_tarefa(dados, exigir_titulo=True)
    if msg:
        return erro(msg, cod)

    tarefa = models.atualizar_tarefa(
        tarefa_id=tarefa_id,
        titulo=dados["titulo"].strip(),
        descricao=dados.get("descricao", "").strip() or None,
        categoria_id=dados.get("categoria_id"),
        prioridade=dados.get("prioridade", "media"),
        data_limite=dados.get("data_limite"),
        status=dados.get("status", "pendente"),
    )
    if not tarefa:
        return erro("Tarefa não encontrada.", 404)
    return jsonify(tarefa), 200


# ────────────────────────────────────────────────────────────────────────────
# ROTA 5 — DELETE /tarefa/<id>  (deleta tarefa)
# ────────────────────────────────────────────────────────────────────────────

@app.route("/tarefa/<int:tarefa_id>", methods=["DELETE"])
def deletar_tarefa(tarefa_id):
    """
    Deleta uma tarefa permanentemente.
    ---
    tags:
      - Tarefas
    parameters:
      - in: path
        name: tarefa_id
        type: integer
        required: true
        description: ID da tarefa a ser deletada
    responses:
      200:
        description: Tarefa deletada com sucesso
        schema:
          type: object
          properties:
            mensagem:
              type: string
              example: "Tarefa deletada com sucesso."
      404:
        description: Tarefa não encontrada
        schema:
          $ref: '#/definitions/Erro'
    """
    deletou = models.deletar_tarefa(tarefa_id)
    if not deletou:
        return erro("Tarefa não encontrada.", 404)
    return jsonify({"mensagem": "Tarefa deletada com sucesso."}), 200


# ────────────────────────────────────────────────────────────────────────────
# ROTA 6 — GET /resumo  (contadores para o painel do frontend)
# ────────────────────────────────────────────────────────────────────────────

@app.route("/resumo", methods=["GET"])
def resumo():
    """
    Retorna contadores gerais e distribuição por categoria para o painel de resumo.
    Inclui total de tarefas atrasadas (data_limite < hoje e não concluídas).
    ---
    tags:
      - Resumo
    responses:
      200:
        description: Dados de resumo do painel
        schema:
          type: object
          properties:
            totais:
              type: object
              properties:
                total:
                  type: integer
                  example: 12
                pendentes:
                  type: integer
                  example: 5
                em_andamento:
                  type: integer
                  example: 3
                concluidas:
                  type: integer
                  example: 4
                atrasadas:
                  type: integer
                  example: 2
                alta_prioridade:
                  type: integer
                  example: 3
            por_categoria:
              type: array
              items:
                type: object
                properties:
                  id:
                    type: integer
                  nome:
                    type: string
                  cor:
                    type: string
                  total:
                    type: integer
                  concluidas:
                    type: integer
    """
    return jsonify(models.obter_resumo()), 200


# ────────────────────────────────────────────────────────────────────────────
# ROTA 7 — GET /categorias  (lista categorias para o frontend popular dropdowns)
# ────────────────────────────────────────────────────────────────────────────

@app.route("/categorias", methods=["GET"])
def listar_categorias():
    """
    Lista todas as categorias disponíveis.
    Usada pelo frontend para popular o dropdown de categorias.
    ---
    tags:
      - Categorias
    responses:
      200:
        description: Lista de categorias
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
                example: 1
              nome:
                type: string
                example: "Trabalho"
              cor:
                type: string
                example: "#3B82F6"
    """
    return jsonify(models.listar_categorias()), 200


# ────────────────────────────────────────────────────────────────────────────
# INICIALIZAÇÃO
# ────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    print("Banco de dados inicializado.")
    print("Swagger disponível em: http://localhost:5000/apidocs")
    app.run(debug=True, port=5000)
