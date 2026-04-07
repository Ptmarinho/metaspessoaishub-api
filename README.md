# MetasPessoaisHub — API

> REST API for personal task and goal management, built as a deliberate study in
> web architecture constraints proposed by Roy Fielding.

**Stack:** Python · Flask · SQLite · Swagger (OpenAPI)

---

## Sobre o projeto

MetasPessoaisHub é uma API REST para gerenciamento de tarefas pessoais com suporte a
categorias, prioridades, datas limite e acompanhamento de status. O projeto foi desenvolvido
como aplicação prática dos princípios de arquitetura web definidos por Roy Fielding em sua
dissertação de 2000 (*Architectural Styles and the Design of Network-based Software Architectures*),
que fundamentam o estilo arquitetural REST (Representational State Transfer), onde tudo é tratado
como recursos acessíveis via URL e você interage com esses recursos usando métodos HTTP padrão.

Cada decisão técnica foi tomada com referência direta a uma ou mais das *key constraints*
de Fielding — detalhadas na seção de arquitetura abaixo.

---

## Key Constraints implementadas

### I — Separação cliente-servidor (*Client-Server*)

A API não tem conhecimento de interface gráfica, estado de sessão ou lógica de apresentação.
Ela expõe exclusivamente recursos via JSON. O frontend (repositório separado) é responsável
por toda a camada de apresentação, podendo ser substituído, reescrito ou multiplicado sem
nenhuma alteração no backend.

```
Frontend (SPA)  ←──── HTTP / JSON ────→  API Flask  ←──→  SQLite
     [repo 2]                              [repo 1]
```

### II — Sem estado (*Stateless*)

Cada requisição à API contém todas as informações necessárias para ser processada de forma
independente. Não há sessões, cookies de autenticação ou estado armazenado no servidor entre
chamadas. Isso garante que a API possa escalar horizontalmente: qualquer instância processa
qualquer requisição sem dependência de contexto anterior.

### III — Interface uniforme (*Uniform Interface*)

Todos os recursos seguem as convenções HTTP de forma consistente:

| Operação | Verbo HTTP | Semântica |
|---|---|---|
| Criar tarefa | `POST` | Submissão de novo recurso |
| Listar tarefas | `GET` | Recuperação sem efeito colateral |
| Buscar tarefa | `GET` | Recuperação por identificador |
| Atualizar tarefa | `PUT` | Substituição completa do recurso |
| Deletar tarefa | `DELETE` | Remoção do recurso |

Os endpoints seguem a convenção de substantivos no plural para coleções (`/tarefas`) e
singular com identificador para recursos individuais (`/tarefa/<id>`).

### IV — Sistema em camadas (*Layered System*)

O código é organizado em três camadas com responsabilidades claras e sem acoplamento cruzado:

```
app.py          →  Camada de interface HTTP (rotas, validação de entrada, serialização)
    ↓
models.py       →  Camada de lógica de acesso a dados (queries, joins, transformações)
    ↓
database.py     →  Camada de infraestrutura (conexão, criação de schema, seed)
```

Cada camada conhece apenas a camada imediatamente abaixo. `app.py` nunca acessa
`sqlite3` diretamente — essa dependência pertence exclusivamente a `database.py`.

### V — Código sob demanda (*Code on Demand*)

O frontend recebe dados JSON da API e executa localmente toda a lógica de renderização,
filtragem e interação. A API nunca envia HTML ou scripts — apenas dados. Isso permite
que o cliente execute comportamentos (destacar tarefas atrasadas, filtrar por categoria,
alternar entre visualização em cards e lista) sem novas chamadas ao servidor.

---

## Decisões técnicas

### Por que Flask?

Flask é um *microframework* que implementa explicitamente o padrão WSGI e expõe ao
desenvolvedor o controle total sobre roteamento, ciclo de vida da requisição e serialização.
Essa transparência é pedagogicamente relevante para compreender como uma requisição HTTP
percorre as camadas de uma aplicação web antes de retornar uma resposta. Frameworks mais
opinativos como Django abstraem essa camada, tornando mais difícil observar os princípios
REST em ação.

### Por que SQLite?

SQLite armazena o banco em um único arquivo, eliminando dependência de processo externo
(sem servidor de banco de dados separado). Para um MVP com volume de dados controlado,
essa escolha respeita o princípio de simplicidade e reprodutibilidade: qualquer pessoa pode
clonar o repositório, instalar as dependências e ter o sistema funcional com um único
comando, sem configuração adicional de ambiente.

### Por que duas tabelas?

A separação entre `tarefas` e `categorias` demonstra modelagem relacional com integridade
referencial via `FOREIGN KEY`. Categorias têm atributo próprio (`cor` em hex), reutilizável
em múltiplas tarefas sem duplicação — princípio de normalização (1NF/2NF).


### Por que os valores de status e prioridade não têm acento?
Valores como concluida, em_andamento e media são identificadores de dados, não textos de exibição. Acentos em identificadores criam problemas de encoding em comparações no banco e exigem codificação URL nos filtros (?status=conclu%C3%ADda). A formatação para o usuário (Concluída, Em andamento) é responsabilidade do frontend — separação de responsabilidades aplicada até o nível dos valores de domínio.

---

## Rotas da API

Documentação interativa disponível em `http://localhost:5000/apidocs` após iniciar o servidor.

| Método | Rota | Descrição | Status |
|---|---|---|---|
| `POST` | `/tarefa` | Cria nova tarefa | 201, 400 |
| `GET` | `/tarefas` | Lista tarefas (filtros opcionais) | 200 |
| `GET` | `/tarefa/<id>` | Busca tarefa por ID | 200, 404 |
| `PUT` | `/tarefa/<id>` | Atualiza tarefa completa | 200, 400, 404 |
| `DELETE` | `/tarefa/<id>` | Remove tarefa | 200, 404 |
| `GET` | `/resumo` | Contadores para o painel | 200 |
| `GET` | `/categorias` | Lista categorias disponíveis | 200 |

**Filtros disponíveis em `GET /tarefas`:**

```
GET /tarefas?status=pendente
GET /tarefas?categoria_id=2&prioridade=alta
GET /tarefas?status=em_andamento
```

**Exemplo de criação de tarefa:**

```bash
curl -X POST http://localhost:5000/tarefa \
  -H "Content-Type: application/json" \
  -d '{
    "titulo": "Estudar arquitetura REST",
    "descricao": "Revisar dissertação de Fielding",
    "categoria_id": 3,
    "prioridade": "alta",
    "data_limite": "2025-12-31",
    "status": "pendente"
  }'
```

---

## Modelo de dados

```
┌─────────────────────────────┐       ┌──────────────────────┐
│           tarefas           │       │      categorias       │
├─────────────────────────────┤       ├──────────────────────┤
│ id           INTEGER PK     │  FK   │ id    INTEGER PK      │
│ titulo       TEXT NOT NULL  │──────>│ nome  TEXT UNIQUE     │
│ descricao    TEXT           │       │ cor   TEXT (#hex)     │
│ categoria_id INTEGER FK     │       └──────────────────────┘
│ prioridade   TEXT           │
│   (alta | media | baixa)    │
│ data_limite  TEXT (ISO date)│
│ status       TEXT           │
│   (pendente | em_andamento  │
│    | concluida)             │
│ criado_em    TEXT (ISO ts)  │
└─────────────────────────────┘
```

---

## Instalação e execução

```bash
# 1. Clone o repositório
git clone https://github.com/Ptmarinho/metaspessoaishub-api.git
cd metaspessoaishub-api

# 2. Crie e ative o ambiente virtual
python -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Inicie o servidor
python app.py
```

O banco `tarefas.db` é criado automaticamente na primeira execução, com 5 categorias
pré-cadastradas: Trabalho, Saúde, Estudos, Pessoal e Finanças.

- API: `http://localhost:5000`
- Swagger UI: `http://localhost:5000/apidocs`

---

## Estrutura do projeto

```
metaspessoaishub-api/
├── app.py           # Rotas Flask, validação de entrada, documentação Swagger
├── database.py      # Conexão SQLite, criação de schema, seed de categorias
├── models.py        # Funções de acesso a dados: CRUD, joins, contadores
├── requirements.txt
└── README.md
```

---

## Dependências

| Biblioteca | Versão | Finalidade |
|---|---|---|
| Flask | 3.1.3 | Framework HTTP e roteamento |
| flask-cors | 6.0.2 | Habilita CORS para o frontend SPA |
| flasgger | 0.9.7.1 | Swagger UI via docstrings YAML |

---

## Referências

- FIELDING, R. T. *Architectural Styles and the Design of Network-based Software Architectures*. Doctoral dissertation, University of California, Irvine, 2000.
- Flask Documentation — https://flask.palletsprojects.com
- OpenAPI Specification — https://swagger.io/specification
