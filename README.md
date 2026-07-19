# WOPR — Weather Operation Plan Response

A local AI-powered weather assistant. A local LLM (via Ollama) never touches
the internet directly — it decides when weather data is needed, calls a
Python **MCP** tool over the real MCP protocol, gets back structured JSON
from **xweather**, and turns that into a natural-language answer. Every
stage of every request is logged to SQLite so the Audit page can show a full
execution trace.

This project has been developed human-ai interaction as a test to spot bugs,
coding or achitecture inconsistencies based on a detailed human-redacted 
PRD.

```
Browser → React (Chat/History/Audit/Status) → FastAPI → SQLite
                                              ↘
                                      Local LLM (Ollama)
                                              ↓
                                        MCP Client
                                              ↓
                                      Python MCP Server  →  xweather API
```

## Repo layout

```
backend/    FastAPI app, MCP server, weather adapter, agent pipeline, tests
frontend/   React + Vite + TypeScript + Tailwind UI
docker-compose.yml
```

## 1. Get xweather credentials

xweather (formerly AerisWeather) issues a **client ID + client secret**
pair, not a single API key. Sign up at https://www.xweather.com/, create an
app, and copy both values — you'll need them in step 2.

## 2. Configure secrets (never commit these)

```bash
cd backend
cp .env.example .env
```

Edit `.env`:

```
XWEATHER_CLIENT_ID=...
XWEATHER_CLIENT_SECRET=...
```

`.env` is already gitignored. The app reads credentials only through
`app/config.py` (via `pydantic-settings`), never hardcodes them, and the
structured JSON logger (`app/logging_config.py`) redacts anything that looks
like a secret before it's written out. For production, inject the same
environment variables through your process manager / container
orchestrator / secrets manager instead of shipping a `.env` file.

## 3. Run a local LLM

Install [Ollama](https://ollama.com) and pull a model:

```bash
ollama pull llama3
```

Set `OLLAMA_MODEL` in `.env` if you use a different model (Mistral, Qwen,
Gemma all work — the prompts in `app/llm_client.py` are model-agnostic).

## 4. Run the backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # or your preferred env tool
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The API is now at `http://localhost:8000` (docs at `/docs`). SQLite tables
are created automatically on startup.

## 5. Run the frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to the backend (see
`vite.config.ts`), so no CORS setup is needed in dev.

## 6. Run everything with Docker instead

```bash
docker compose up --build
```

This starts Ollama, the FastAPI backend, and the frontend together. Pull
your model into the Ollama container once it's up:

```bash
docker compose exec ollama ollama pull llama3
```

## Running tests

```bash
cd backend
pip install -r requirements.txt
pytest --cov=app --cov-report=term-missing
```

Tests use an in-memory SQLite database and mock both the LLM (`FakeLLMClient`
in `tests/conftest.py`) and the xweather HTTP call (`respx`), so they run
without Ollama, the MCP subprocess, or network access. This covers:

- `test_guardrails.py` — keyword + LLM-layer topic filtering
- `test_weather_provider.py` — the xweather adapter (success, API error,
  HTTP failure, missing credentials)
- `test_agent.py` — the full pipeline: rejection, success, and persistent
  tool-failure fallback paths, verifying DB rows are written correctly
- `test_api.py` — FastAPI endpoints (`/health`, `/api/history`,
  `/api/audit/metrics/summary`, 404 handling)

## How a request flows through the system

1. **Guardrail check** — a keyword filter catches obvious off-topic/on-topic
   messages instantly; anything ambiguous is passed to a strict LLM
   yes/no classifier. Either layer can reject a message
   (`app/guardrails.py`).
2. **Intent detection** — the LLM extracts `{needs_weather_data, location,
   date, forecast_type}` as JSON (`app/llm_client.py`).
3. **Tool call** — if weather data is needed, the backend spawns/talks to
   the MCP server over stdio (`app/mcp_client.py` → `app/mcp_server/`),
   which calls the active weather provider adapter
   (`app/weather_providers/xweather.py`). Failures retry up to twice before
   the pipeline falls back to a graceful "service unavailable" message.
4. **Response generation** — the LLM is given the structured JSON (only) and
   writes a short natural-language answer. It is explicitly instructed never
   to invent numbers not present in the JSON.
5. **Persistence** — every step, tool invocation, and error is written to
   SQLite (`Conversation`, `AgentRun`, `AgentStep`, `ToolInvocation`,
   `ErrorLog` in `app/models.py`) so the Audit page can render the full
   trace, and History/Status pages can query it.

## Adding another weather provider

Implement `WeatherProvider` (see `app/weather_providers/base.py`), add it to
the registry in `app/weather_providers/adapter_factory.py`. Nothing else in
the app needs to change — the MCP tool, the agent pipeline, and the frontend
all only know about the `WeatherResult` shape.

