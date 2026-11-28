# Software Licence True-Up Exposure Optimizer (CAT2-061)

An agentic AI app that checks whether a company is paying for software licences it does not use, or using more than it paid for, and recommends what to do: **reclaim, downgrade, purchase, review** or **renewal alert**. Every action waits for a human to approve it.

Built as a one-week MVP for a third-year B.Tech AI & Data Science project. All data is synthetic: no real companies or people.

![Executive dashboard](docs/screenshots/dashboard.png)

---

## The unique feature, in simple words

**Contract-metric-aware exposure model.** Software is not always sold "per person":

| Licence metric | What you must count | Example |
| --- | --- | --- |
| Named user | people who actually use it | 52 people logged in, 40 seats bought, so **12 seats short** |
| Concurrent user | the most people using it **at the same time** | 110 people use it, but never more than 22 at once, so 22 seats are enough |
| Per device | machines it is installed on | 260 active laptops, 300 licences bought |

A simple tool that only counts users would say *DataVault Analytics* is 85 seats short and owes **$127,500**. This app reads the contract, sees it is a concurrent-user licence, counts peak sessions instead, and correctly reports **$0 exposure** and a small saving. The **Why this number?** page shows every step of that calculation, the formula and the contract sentence it came from.

The maths is plain Python, not the LLM, so the same data always gives the same answer:

```
required  = active named users | peak concurrent sessions | active devices   (depends on the metric)
exposure  = max(0, required - purchased) x true-up price per seat
buffer    = ceil(5% x purchased)            (rounded UP to a whole seat - the safe side)
savings   = max(0, purchased - required - buffer) x annual price per seat
```

---

## How it works

```mermaid
flowchart LR
    UI[Streamlit dashboard] -->|Start audit| JOB[Background job]
    JOB --> SUP[Supervisor - LangGraph]
    SUP --> UA[Usage Analyst]
    SUP --> CI[Contract Interpreter]
    UA -->|MCP| USAGE[(Usage MCP server)]
    CI -->|MCP| LIC[(Licence MCP server)]
    CI --> LLM[LLMClient: mock / Gemini / Anthropic]
    UA --> ROUTE{Supervisor routing}
    CI --> ROUTE
    ROUTE -->|data OK| EM[Exposure Modeler - pure Python]
    ROUTE -->|missing usage / conflict| RW
    EM --> RW[Recommendation Writer]
    RW --> GATE[Human approval gate]
    GATE --> ACT[Simulated action, idempotent]
```

1. **Usage Analyst** asks the Usage MCP server for activity and last logins, then counts active and inactive users, active devices and peak concurrent sessions.
2. **Contract Interpreter** asks the Licence MCP server for the contract, and the LLM extracts the metric, prices, renewal date and notice period. Pydantic checks the answer. Missing values stay empty and are flagged, never invented.
3. Both run **in parallel**. The **Supervisor** then checks their outputs and routes the product: normal path, "low confidence, reclaim blocked" path, or escalation to a human if the contract and the entitlement record disagree on the metric.
4. **Exposure Modeler** does the maths under the correct metric.
5. **Recommendation Writer** picks the action with fixed rules; the LLM only writes the explanation.
6. A human approves or rejects in **Approvals**. Approving runs a simulated action exactly once.

More detail: [docs/architecture.md](docs/architecture.md).

---

## Run it on your computer

You need Python 3.11 or newer and Git. Open a terminal (in VS Code: **Terminal > New Terminal**) and copy these lines one at a time.

**Windows (PowerShell)**

```powershell
git clone https://github.com/<your-username>/licence-true-up.git
cd licence-true-up
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
streamlit run app.py
```

**macOS / Linux**

```bash
git clone https://github.com/<your-username>/licence-true-up.git
cd licence-true-up
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Your browser opens at `http://localhost:8501`. The database and sample data are created automatically on first start. To recreate the sample data at any time: `python scripts/generate_data.py`.

**Run the tests:** `python -m pytest` (65 tests, about one minute).

**Check your setup:** `python scripts/check_env.py`

### LLM modes

| Mode | Set in `.env` | Needs |
| --- | --- | --- |
| `mock` (default) | `LLM_PROVIDER=mock` | nothing; offline and deterministic |
| `gemini` | `LLM_PROVIDER=gemini` and `GEMINI_API_KEY=...` | a free key from aistudio.google.com |
| `anthropic` | `LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY=...` | a paid Anthropic API key |

If the chosen provider fails (no key, rate limit, outage), the app falls back to mock mode automatically and logs it.

---

## The seven pages

| Page | What it shows |
| --- | --- |
| Executive dashboard | KPIs, purchased vs required chart, savings and exposure, renewals, recommendation mix |
| Run audit | Start button, live job status, progress, agent and MCP counts, discovered tools, job history, Recover button |
| Recommendations | Table of all products with metric, seats, exposure, savings, renewal, action, confidence |
| Why this number? | The 9-step explanation for one product, with formula, calculation table and contract clauses |
| Approvals | Approve / Reject / Request review, executed actions with idempotency keys, audit trail, memory |
| Logs and cost | Tokens and cost per agent (estimated vs actual), tool latency, success rate, events, failure report |
| Failure simulation | Switches for MCP outage, malformed LLM output, rate limit and a crash, to demo recovery |

---

## Libraries and why each one is used

| Library | Why |
| --- | --- |
| streamlit | the web dashboard, with no front-end code |
| mcp | official Model Context Protocol SDK for the two real MCP servers and the client |
| langgraph | the agent workflow graph, with parallel branches and conditional routing |
| langgraph-checkpoint-sqlite, aiosqlite | saves a checkpoint after every workflow step, so runs can resume |
| pydantic | validates every tool argument, tool response and agent output |
| pandas | tables on the dashboard |
| plotly | charts |
| python-dotenv | reads settings from `.env` |
| google-genai | optional Gemini provider |
| anthropic | optional Anthropic provider |
| pytest | automated tests |

**Why LangGraph and not a hand-written supervisor?** It gives parallel fan-out, conditional edges and a reliable SQLite checkpointer out of the box. Resume-after-crash is one line: invoke the graph again with the same `thread_id`. It worked smoothly, so the simpler option was to use it.

**Note on the MCP SDK version:** version 2 renamed `FastMCP` to `MCPServer`, so older tutorials will look different. The servers use `from mcp.server.mcpserver import MCPServer`.

---

## Project structure

```text
app.py                     Streamlit entry point
config/settings.py         all settings and limits in one place (.env overrides)
agents/                    usage_analyst, contract_interpreter, exposure_modeler,
                           recommendation_writer, supervisor
mcp_servers/               licence_mcp.py, usage_mcp.py (real MCP servers over stdio)
mcp_client/client.py       discovery, argument + response validation, retry, timeout, circuit breaker
orchestration/             LangGraph workflow, shared state, checkpoints
database/                  schema.sql and SQLite helpers
models/                    Pydantic schemas for data, tools and agents
services/                  llm_client, audit, approval, action (idempotent), jobs, reports
ui/                        the seven pages and the theme
utils/                     logger, cost tracker, validators, failure report
scripts/                   generate_data.py, check_env.py
tests/                     65 pytest tests
docs/                      architecture, limitations, demo script, screenshots
```

---

## Deploy to Streamlit Community Cloud (free)

The app works in mock mode with no secrets, so deployment needs no keys.

1. Push this project to a **public** GitHub repository (for example `licence-true-up`).
2. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
3. Click **Create app**, then **Deploy a public app from GitHub**.
4. Fill in:
   - **Repository:** `<your-username>/licence-true-up`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL:** pick a name, for example `licence-true-up`
5. Open **Advanced settings** and choose **Python 3.12**. Leave Secrets empty for mock mode.
6. Click **Deploy**. The first build takes 3 to 5 minutes.

**Optional: use a real LLM.** In the app's **Settings > Secrets**, paste one of these and save. The app restarts by itself.

```toml
LLM_PROVIDER = "gemini"
GEMINI_API_KEY = "your-key-here"
```

```toml
LLM_PROVIDER = "anthropic"
ANTHROPIC_API_KEY = "your-key-here"
```

Never put keys in the code or in GitHub. `.env` and `.streamlit/secrets.toml` are git-ignored.

**Good to know:** Streamlit Cloud's disk is temporary. When the app restarts or sleeps, the database is recreated with fresh sample data, so earlier runs and approvals disappear. See [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

### Deployment checklist

- [ ] App opens and shows the Executive dashboard empty state
- [ ] Run audit completes for 8 products
- [ ] Why this number? shows DataVault Analytics with $0 exposure vs $127,500 naive
- [ ] Approve a recommendation; "Approve again" shows the duplicate was blocked
- [ ] Failure simulation: MCP outage run finishes with REVIEW items and no crash
- [ ] Logs and cost shows the trace id and the failure report

---

## Definition of done

Each item was checked by running the code (see the tests named in brackets).

- [x] Real MCP servers implemented (`test_mcp.py` starts both servers over stdio)
- [x] MCP client discovers and calls tools (`test_discovers_all_four_tools`)
- [x] Four specialised agents implemented (`test_agents.py`)
- [x] Supervisor and orchestration implemented (`test_workflow.py`)
- [x] Parallel execution works (`test_agents_run_in_parallel_then_supervisor`)
- [x] Contract-metric-aware calculations work (`test_exposure.py`)
- [x] Financial exposure is deterministic (`test_same_input_same_output_deterministic`)
- [x] Savings calculations are correct (`test_device_metric_uses_active_devices`, buffer tests)
- [x] Human approval works (`test_approvals.py`)
- [x] Checkpointing and recovery work (`test_crash_then_resume_from_checkpoint`, `test_failed_job_is_recovered_safely`)
- [x] Background jobs work (`test_background_job_states`)
- [x] Retry and fallback mechanisms work (`test_failures.py`)
- [x] Failure simulation works (tested in the browser and in `test_failures.py`)
- [x] Logs and cost tracking work (`test_trace_id_on_every_event`, Logs page)
- [x] Enterprise dashboard works (all 7 pages clicked through in a real browser)
- [x] Why This Number explanation works
- [x] Pytest suite passes (65 passed)
- [x] Architecture documentation completed
- [x] Limitations documented
- [x] Demo script completed
- [ ] GitHub repository updated
- [ ] Streamlit deployment completed
- [ ] Live application tested

## Documentation

- [Architecture](docs/architecture.md)
- [Limitations](docs/LIMITATIONS.md)
- [Five-minute demo script](docs/DEMO_SCRIPT.md)

![Why this number](docs/screenshots/why_this_number.png)
