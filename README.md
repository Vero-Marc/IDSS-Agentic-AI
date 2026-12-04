# IDSS Agentic AI – Grok-powered CLI

Natural-language operations assistant for the provided Customer, Product and Order FastAPI microservices. This is a production-oriented assessment implementation, not a hardened multi-tenant deployment. The original Python backend is retained. New agent source is in `agent/` and the interactive entry point is `agent_cli.py`.

## 1. Windows quick start (VS Code / PowerShell)

Use Python 3.11–3.13 (3.12 recommended). Extract the ZIP, open the **IDSS-AgenticAi-Test** folder in VS Code, then open its terminal.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If Python 3.12 is not installed, use another supported installed Python with `python -m venv .venv`. No PowerShell execution-policy changes are required when invoking the venv executable directly.

Open `.env`, set your actual xAI API key, and save it:

```dotenv
XAI_API_KEY=your_actual_xai_key
LLM_PROVIDER=xai
LLM_MODEL=grok-4.7
```

Grok is the xAI model, not the Groq inference service. Get the API key and verify your available models at https://console.x.ai/. The default model supports function calling; if your account uses another tool-capable model, change `LLM_MODEL`. API usage may incur charges. Do not put the API key in source control or prompts.

**Terminal 1** (keep running):

```powershell
.\.venv\Scripts\python.exe run_services.py
```

Wait until Uvicorn reports startup completed for ports 8001, 8002 and 8003. SQLite files are created automatically in `data/`.

**Terminal 2:**

```powershell
.\.venv\Scripts\python.exe agent_cli.py
```

On Linux/macOS replace the venv executable with `.venv/bin/python`, and use `cp .env.example .env`. You can also use `uv sync --all-packages` and `uv run python run_services.py` / `uv run python agent_cli.py`; the supplied original UV lock is kept as `original-uv.lock` for reference, and UV must resolve a new lock for the added dependencies.

## 2. Try these prompts in order

These are suggested *inputs*, not recorded live Grok outputs. IDs are assigned by your running services. Use your own test data (avoid personal data). Approve writes by entering `y` when the CLI displays the exact proposed operation and payload.

| Prompt | Expected behavior |
|---|---|
| Create a customer named Alice Johnson. | Ask for the missing email, without creating anything. |
| Her email is alice.demo@example.com. | Use conversation context, propose customer creation, call POST after approval. |
| Create a product named Wireless Keyboard, SKU KB-001, price 1200, stock quantity 20. | Validate fields, propose product creation, return API-generated ID. |
| Find Alice Johnson and place an order for 2 Wireless Keyboards. | Resolve records via API, verify active customer, stock and price, propose order, then call POST. |
| List Alice Johnson's orders. | Resolve customer, retrieve customer-specific orders. |
| Update Alice Johnson's phone number to 5550100. | Resolve customer, use PATCH without replacing other values. |
| Change the order we just created to confirmed. | Use conversation context and PATCH. |
| Show me the order details. | GET by the verified order ID. |
| Delete the order we just created. | Explicit approval required; DELETE only if approved. |
| /reset | Clear local session history. |
| /exit | Exit the CLI. |

For a multi-operation demo, try: `Create a customer Bob Demo with email bob.demo@example.com, then order 1 Wireless Keyboard for him.` The agent should use the new customer ID and existing product ID. If a step fails, earlier approved writes are not rolled back; the agent reports them.

## 3. Architecture

```mermaid
flowchart TD
  U[CLI user] --> A[Agent loop / session memory]
  A --> L[Grok or compatible LLM]
  L -->|Function name and arguments| A
  A --> V[Allowlisted tool registry + Pydantic validation]
  V --> X[Executor and business checks]
  X -->|Writes only| H[Terminal approval]
  H --> C[Reusable HTTP client]
  X -->|Reads| C
  C --> CS[Customer API :8001]
  C --> PS[Product API :8002]
  C --> OS[Order API :8003]
  CS --> CD[(Customer SQLite)]
  PS --> PD[(Product SQLite)]
  OS --> OD[(Order SQLite)]
  C -->|Actual result| A
  A -->|Final answer / clarification| U
```

There is one LLM-driven agent with multiple domain tool groups, rather than three separate LLMs or hardcoded keyword routing. This avoids unnecessary LLM calls. `Agent.run()` implements the tool-calling loop: model chooses a function, Python validates arguments, executor calls the appropriate API, and the structured result returns to the model. Repeat until an answer is produced or the safety limit is reached.

### API coverage: 19 operations

The supplied source has 6 customer routes, 6 product routes, and 7 order routes (not 12). Counts exclude health checks and duplicate unversioned route aliases. All versioned business routes are registered and exercised by integration tests.

| Tool | HTTP | Route (after /api/v1) |
|---|---|---|
| create_customer | POST | /customers/ |
| list_customers | GET | /customers/ |
| get_customer | GET | /customers/{id} |
| replace_customer | PUT | /customers/{id} |
| update_customer | PATCH | /customers/{id} |
| delete_customer | DELETE | /customers/{id} |
| create_product | POST | /products/ |
| list_products | GET | /products/ |
| get_product | GET | /products/{id} |
| replace_product | PUT | /products/{id} |
| update_product | PATCH | /products/{id} |
| delete_product | DELETE | /products/{id} |
| create_order | POST | /orders/ |
| list_orders | GET | /orders/ |
| get_order | GET | /orders/{id} |
| replace_order | PUT | /orders/{id} |
| update_order | PATCH | /orders/{id} |
| delete_order | DELETE | /orders/{id} |
| list_orders_by_customer | GET | /orders/customer/{customer_id} |

Backend details: customer requires name and email; product requires name, SKU and price; order requires customer ID and items. The agent accepts product IDs and quantities, then obtains product_name and unit_price from the Product service. The original Order service calculates totals. Allowed order statuses are pending, confirmed, shipped, delivered, cancelled. Order PUT and PATCH both use the same partial update schema in the original implementation. Customer/product PUT also preserve the original backend's existing behavior for omitted fields; use PATCH for ordinary updates.

## 4. Folder layout

```
IDSS-AgenticAi-Test/
  agent_cli.py             # CLI and approval
  run_services.py          # start the three servers
  agent/
    config.py              # environment / provider configuration
    schemas.py             # strict tool input validation
    registry.py            # 19 typed tools and route mappings
    llm.py                 # OpenAI-compatible model adapter
    api.py                 # HTTP connection reuse, timeout, read retry
    executor.py            # safe dispatch and cross-service checks
    orchestrator.py        # bounded multi-step agent and session memory
  services/                # original three FastAPI microservices
  shared/                  # original SQLAlchemy utilities
  data/                    # clean databases created on startup
  tests/                   # mock model / HTTP and real API integration
  test_services.py         # original backend smoke script
  .env.example             # no actual credentials
  requirements.txt
  pyproject.toml
  README.md
  ORIGINAL_README.md
```

## 5. Switching the model

No modifications to the agent or tools are required for another Chat Completions-compatible provider that supports native function calling. For example, set `LLM_PROVIDER=openai`, `LLM_MODEL` to a tool-capable model you have access to, and `LLM_API_KEY` to its key; the adapter uses the OpenAI base URL by default. For another compatible provider set `LLM_PROVIDER=compatible`, `LLM_API_KEY`, `LLM_BASE_URL` (ending in the provider's API version), and `LLM_MODEL`. Clear conflicting env values when switching. Providers must support the tool calling schema and request options in `agent/llm.py`; not every model does. No automatic fallback is configured, to avoid surprising data transfer and costs. Grok API reference: https://docs.x.ai/ and model catalog https://docs.x.ai/developers/models/grok-4.7.

## 6. Tests and debugging

Run from the root without an LLM key and without starting servers manually:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The tests include schema validation, unknown input, missing fields, multi-step conversation, authoritative price, insufficient stock, write approval, repeated-call prevention, write timeout, model request contract and an actual HTTP integration test covering all 19 business endpoints. The latter launches all three original services against temporary databases and checks the registry against their OpenAPI schemas. Mock LLM tests test orchestration, not real Grok intent accuracy. To try Grok end to end, use the interactive examples above with a real key. No key was supplied to this build, so live Grok calls have not been tested.

Swagger: http://127.0.0.1:8001/docs, http://127.0.0.1:8002/docs, http://127.0.0.1:8003/docs. Health endpoints are at `/health`. If LLM HTTP 401/403, verify key and permissions; 404 or 400 can indicate unavailable model or unsupported model parameters; 429 can indicate rate limits or credits. If service unavailable, ensure its server is running and URL correct. If an uncertain write occurs, inspect the actual records before requesting it again.

## 7. Production design and remaining work

Implemented: model-independent adapter, typed input schemas, fixed tool allowlist, real REST calls, local session isolation, bounded history, pagination, 12 model rounds / 24 tool calls per request, duplicate-call suppression within a turn, confirmation for all mutations, GET-only automatic retries, timeouts, and metadata-only logging. No API credentials are printed. The original backend still runs on local SQLite. There is no arbitrary shell/SQL/HTTP tool. Approval and validation limit damage from incorrect LLM decisions; prompt injection defense is not guaranteed by prompts alone.

To deploy for real multi-user traffic, add service-to-service authentication, RBAC and tenant authorization at the API boundary, TLS, distributed session storage, bounded async request workers and queueing, rate limiting, persistent idempotency keys and reconciliation, observability with redacted audit trails, a database migration to PostgreSQL, and load/security testing. Current duplicate detection is per turn only. The stock check is advisory; the original backend does not reserve/decrement inventory or guarantee cross-service atomicity. There is no payment operation. Writes may have partially completed if the network fails; there is no distributed transaction/rollback. Delete operations can leave cross-service references because the original databases are isolated. The original backend has no authentication and should not be exposed publicly. User inputs and returned API data are sent to the configured model provider; use synthetic data and review your organization's data policy before using real customer records.

## 8. Source preservation

The supplied RAR's Python source and project configuration were inspected. The original README referred to an assessment brief and CLI source that were absent; this package implements the brief available in that README. Original SQLite snapshots were not carried into this ZIP because the customer DB archive extraction did not verify and WAL/SHM files are transient. All databases start fresh from the original schemas. The original RAR is unchanged. The new project retains the original services, shared library, VS Code configuration and original smoke script. Generated bytecode and caches are omitted.
