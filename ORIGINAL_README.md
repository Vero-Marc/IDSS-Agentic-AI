# Microservices – UV Workspace

A **monolithic folder structure, microservices-ready** Python backend built with:

| Tool | Purpose |
|------|---------|
| [uv](https://docs.astral.sh/uv/) | Fast package manager & workspace orchestrator |
| [FastAPI](https://fastapi.tiangolo.com/) | High-performance REST framework |
| [SQLAlchemy 2](https://docs.sqlalchemy.org/) | ORM with typed models |
| [SQLite (in-memory)](https://www.sqlite.org/) | Per-service isolated DB with shared-cache URI |
| [Pydantic v2](https://docs.pydantic.dev/) | Request validation & response schemas |

---

## 🤖 AI Agent Developer Candidate Assessment

If you are completing the **AI Agent Developer Assessment**:
- 📄 Read the complete assessment brief: [ASSESSMENT.md](file:///d:/MiniProjects/PythonProjects/IDSSTest/ASSESSMENT.md)
- 💻 Implement your CLI Chatbot agent in: [agent_cli.py](file:///d:/MiniProjects/PythonProjects/IDSSTest/agent_cli.py)
- 🎯 Your goal: Build an interactive terminal assistant that orchestrates multi-step actions across Customer, Product, and Order microservices using LLM tool calling.

---

## Project Layout

Each service follows a **scalable layered architecture** with API versioning (`v1`), pure route handlers, dedicated schemas, ORM models, and CRUD encapsulation:

```
IDSSTest/
├── pyproject.toml                  ← uv workspace root
├── test_services.py                ← 27-check end-to-end smoke test
├── .vscode/                        ← Run & Debug configurations
│   ├── launch.json                 ← F5 debug for individual or all services
│   ├── settings.json               ← Virtualenv & Python path resolution
│   └── tasks.json                  ← One-click tasks for sync & servers
├── shared/                         ← Installable shared library
│   ├── pyproject.toml
│   └── shared/
│       ├── database.py             ← get_engine / init_db / get_db
│       ├── crud_base.py            ← Generic CRUDBase[Model, Create, Update]
│       └── schemas_base.py         ← Pydantic BaseSchema (ORM mode on)
└── services/
    ├── customer_service/           ← Port 8001
    │   ├── pyproject.toml
    │   └── app/
    │       ├── core/config.py      ← Service settings & env vars
    │       ├── models/customer.py  ← ORM table: customers
    │       ├── schemas/customer.py ← Pydantic Create/Update/Response
    │       ├── crud/customer.py    ← customer_crud singleton
    │       ├── api/v1/
    │       │   ├── router.py       ← v1 aggregator
    │       │   └── endpoints/customers.py
    │       └── main.py             ← create_app() factory
    ├── product_service/            ← Port 8002
    │   ├── pyproject.toml
    │   └── app/
    │       ├── core/config.py
    │       ├── models/product.py   ← ORM table: products
    │       ├── schemas/product.py
    │       ├── crud/product.py     ← product_crud singleton
    │       ├── api/v1/
    │       │   ├── router.py
    │       │   └── endpoints/products.py
    │       └── main.py
    └── order_service/              ← Port 8003
        ├── pyproject.toml
        └── app/
            ├── core/config.py
            ├── models/order.py     ← ORM tables: orders, order_items
            ├── schemas/order.py
            ├── crud/order.py       ← OrderCRUD (atomic multi-item order creation)
            ├── api/v1/
            │   ├── router.py
            │   └── endpoints/orders.py
            └── main.py
```

---

## Quick Start

### 1. Install & Sync Workspace

From the project root:

```powershell
uv sync --all-packages
```

Or from inside any individual service folder:

```powershell
cd services\customer_service
uv sync
```

Both work seamlessly because the root `pyproject.toml` defines the workspace members.

---

### 2. Run & Debug in VS Code

Open the project in VS Code / Antigravity IDE:
1. Press `Ctrl+Shift+D` (or open the **Run and Debug** panel).
2. Select any configuration from the dropdown:
   - **`Debug: Customer Service (8001)`**
   - **`Debug: Product Service (8002)`**
   - **`Debug: Order Service (8003)`**
   - **`Debug: All 3 Services`** (launches all 3 simultaneously with compound debugging)
   - **`Debug: E2E Test Suite`**
3. Press `F5` to start debugging with full breakpoint support!

Alternatively, run tasks via **Terminal -> Run Task...**:
- `uv: Sync Workspace`
- `Start: Customer Service (8001)`
- `Start: Product Service (8002)`
- `Start: Order Service (8003)`
- `Test: Run E2E Test Suite`

---

### 3. Run Manually via CLI

```powershell
# Terminal 1 – Customer Service  :8001
uv run uvicorn app.main:app --port 8001 --app-dir services/customer_service --reload

# Terminal 2 – Product Service   :8002
uv run uvicorn app.main:app --port 8002 --app-dir services/product_service --reload

# Terminal 3 – Order Service     :8003
uv run uvicorn app.main:app --port 8003 --app-dir services/order_service --reload
```

---

### 4. Interactive Swagger UI Docs

- **Customer Service**: http://localhost:8001/docs
- **Product Service**: http://localhost:8002/docs
- **Order Service**: http://localhost:8003/docs

---

### 5. Run the Automated Test Suite

```powershell
uv run python test_services.py
```

All 27 assertion checks across health, CRUD operations, relationships, cascade deletes, and 404 guards will run and report status.
