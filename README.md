# Multi-Agent Market Research & GTM Planning System

A multi-agent market research and Go-to-Market (GTM) planning system built with **CrewAI**, **Gemini**, **SerpAPI**, and **MCP (Model Context Protocol)**, managed with **UV** on Windows PowerShell.

## 1. Project Overview

This system automates competitive market research, pricing analysis, SWOT/7P synthesis, and GTM strategy drafting for a given market brief. It produces structured JSON artifacts with traceable `evidence_id` references and compiles a decision-ready Markdown report, automatically checking its quality and exporting it to Google Docs and PDF. The same four-agent workflow is implemented in both **CrewAI** (Python) and **n8n** (workflow JSON) for comparison.

## 2. Problem Statement

Product teams often spend days manually collecting sources, comparing competitors, and drafting GTM strategy documents. This process is slow, error-prone, and inconsistent. This project automates that flow with a four-agent pipeline that includes structural validation, evidence traceability, retries, and token/cost observability.

## 3. n8n Implementation (Run from n8n Dashboard)

### Workflow
- Main workflow: `n8n/market_research_pipeline.json` (`Market Research - Research Agent (MCP + Gemini)`, 26 nodes)
- Sub-workflows: `n8n/cost_tracker_workflow.json` (`CostTrackerMR001`) and `n8n/error_handler_workflow.json` (`ErrorHandlerMR01`)
- Flow: Manual Trigger -> Research Input -> Head Planner -> Parse/Validate -> Prepare Research Agent Input -> Research Agent (Gemini + MCP tools) -> Guard (`validate_url` + `fetch_webpage` required) -> Parse/Validate Research -> Analyst Agent -> Parse/Validate Analysis -> Strategy Agent -> Parse/Validate GTM -> Build Final Report -> Google Docs Create/Insert -> Export PDF -> Summary -> Notify Cost Tracker

### Prerequisites
- n8n running (Docker container `n8n`, `http://localhost:5678`)
- MCP server running on host (port 8000)
- n8n credentials configured:
  - `Google Gemini(PaLM) Api account` (Gemini)
  - `GdocsMrktRshAuth` (Google Docs OAuth2, Docs + Drive scopes)

### Setup (one-time)
1. Start the MCP server on your machine:
```powershell
uv run python tools/mcp_server.py --transport streamable-http
```
The n8n MCP nodes call `http://host.docker.internal:8000/mcp`.

2. Copy workflow/helper files into the n8n container:
```powershell
docker cp n8n/market_research_pipeline.json n8n:/tmp/market_research_pipeline.json
docker cp n8n/cost_tracker_workflow.json n8n:/tmp/cost_tracker_workflow.json
docker cp n8n/error_handler_workflow.json n8n:/tmp/error_handler_workflow.json
docker cp n8n/cost_lib.js n8n:/home/node/.n8n/cost_lib.js
docker cp n8n/cost_server.js n8n:/home/node/.n8n/cost_server.js
docker cp n8n/cost_tracker.js n8n:/home/node/.n8n/cost_tracker.js
```

3. Import workflows (then run/manage from dashboard):
```powershell
docker exec n8n n8n import:workflow --input=/tmp/market_research_pipeline.json
docker exec n8n n8n import:workflow --input=/tmp/cost_tracker_workflow.json
docker exec n8n n8n import:workflow --input=/tmp/error_handler_workflow.json
```

4. Start the cost helper inside the n8n container (restart after container recreation):
```powershell
docker exec -d n8n sh -c "node /home/node/.n8n/cost_server.js > /home/node/.n8n/cost_server.log 2>&1 & echo \$! > /home/node/.n8n/cost_server.pid"
docker exec n8n sh -c "wget -q -O- http://127.0.0.1:8787/health"
```

### Run from n8n Dashboard
1. Open `http://localhost:5678`.
2. Open **Market Research - Research Agent (MCP + Gemini)**.
3. Open the **Research Input** node (Set node) and edit the market brief JSON (market, geography, audience, objective, hypothesis, known_competitors).
4. Confirm Gemini and Google Docs credentials are selected on the nodes.
5. Make sure the MCP server (host) and cost helper (container) are running.
6. Click **Execute workflow** (Manual Trigger).
7. After a successful run, review:
   - Google Doc link from the Docs/summary nodes
   - Execution details in n8n Executions
   - Cost report (cost tracker execution), or manually:
```powershell
docker exec n8n node /home/node/.n8n/cost_tracker.js <executionId> 0.10 0.40 1.00
```

### n8n Notes
- The cost tracker uses a small local helper because n8n 2.x disables the Execute Command node.
- Dashboard/manual runs are preferred; CLI runs can leave async sub-workflow executions in a running state after the CLI process exits.

## 4. CrewAI System Architecture

```text
Market Brief
  -> Research Agent (main.py)             -> outputs/research_evidence.json
  -> Analyst Agent (analyst.py)           -> outputs/analysis_report.json
  -> Strategy Agent (strategy.py)         -> outputs/gtm_strategy.json
  -> Head Planner Agent (head_planner.py) -> outputs/final_market_research_report.md

MCP server (tools/mcp_server.py): search_web, validate_url, fetch_webpage
Quality/exports: tools/quality_evaluation.py, tools/usage_tracker.py, tools/export_docs.py
```

## 5. Agent Responsibilities

1. **Research Agent (`main.py`):** Collects evidence via MCP tools (SerpAPI search, URL validation, webpage fetch) and writes `outputs/research_evidence.json`.
2. **Analyst Agent (`analyst.py`):** Builds competitor/pricing/SWOT/4P-7P analysis in `outputs/analysis_report.json`.
3. **Strategy Agent (`strategy.py`):** Builds ICP, positioning, messaging, channels, launch plan, KPIs, and risks in `outputs/gtm_strategy.json`.
4. **Head Planner Agent (`head_planner.py`):** Consolidates all stage outputs into `outputs/final_market_research_report.md`.

## 6. Technology Stack

- **Language & Packaging:** Python 3.12+, `uv`
- **Multi-Agent Framework:** CrewAI (`crewai[google-genai]`, `crewai-tools[mcp]`)
- **LLM:** Google Gemini (`gemini/gemini-3.5-flash-lite`)
- **Search:** SerpAPI
- **Validation:** Pydantic
- **MCP:** FastMCP
- **Web Scraping:** httpx, BeautifulSoup4
- **UI:** Streamlit
- **Testing:** pytest
- **Export:** google-api-python-client, google-auth-oauthlib
- **Orchestration (alternate):** n8n

## 7. Project Folder Structure

```text
market-research-agent/
├── README.md
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── run_pipeline.py                 # CrewAI pipeline entry point
├── main.py                         # Research agent
├── analyst.py                      # Analysis agent
├── strategy.py                     # Strategy agent
├── head_planner.py                 # Head planner / final report agent
├── app.py                          # Vercel FastAPI entrypoint
├── streamlit_app.py                # Streamlit UI
├── prompts/                        # Agent prompt YAMLs
│   ├── research.yaml
│   ├── analyst.yaml
│   ├── strategy.yaml
│   └── head_planner.yaml
├── tools/                          # All tool/util modules
│   ├── mcp_server.py               # FastMCP tools (search/validate/fetch)
│   ├── export_docs.py              # Google Docs/PDF export
│   ├── quality_evaluation.py       # Report quality evaluation
│   ├── report_quality.py           # Report quality checks
│   ├── report_finalization.py      # Final report assembly
│   ├── prompt_loader.py            # Prompt YAML loader
│   ├── market_brief.py             # Market brief input/validation
│   ├── usage_tracker.py            # Token/cost tracking
│   ├── strategy_validation.py      # Strategy validation
│   └── scenario_evaluator.py       # Scenario evaluation
├── src/
│   └── market_research_agent/
│       └── __init__.py
├── tests/                          # Pytest tests and validation scripts
├── docs/                           # Reports and implementation comparisons
├── outputs/                        # Generated reports and artifacts (local)
├── n8n/                            # n8n workflow exports + cost/error helpers
│   ├── market_research_pipeline.json
│   ├── cost_tracker_workflow.json
│   ├── error_handler_workflow.json
│   ├── cost_lib.js
│   ├── cost_server.js
│   ├── cost_tracker.js
│   └── n8n_final_report.md
├── credentials/                    # Local OAuth credentials (gitignored)
├── logs/
└── screenshots/
```

## 8. Installation

```powershell
cd C:\Projects\market-research-agent
uv sync
```

Create `.env` (see `.env.example`):

```text
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini/gemini-3.5-flash-lite
SERPAPI_API_KEY=your_serpapi_api_key_here
GOOGLE_OAUTH_CLIENT_SECRETS_FILE=credentials/google_oauth_client.json
GOOGLE_OAUTH_TOKEN_FILE=credentials/google_token.json
```

## 9. Run (CrewAI)

Provide a research brief in the UI, or set one explicitly before running
the command-line pipeline. There is no built-in market prompt:

```powershell
$env:MARKET_BRIEF_OVERRIDE = @'
Market: AI-powered interview preparation platforms
Target Geography: India
Industry: EdTech / HRTech / AI SaaS
Target Audience: Software developers, graduates, job seekers, and experienced IT professionals
Research Objective: Evaluate competitors, customer pain points, pricing, opportunities, and go-to-market strategy
Market hypothesis: Personalized AI interview practice can help candidates prepare more effectively.
'@
uv run python run_pipeline.py
```

Run stages individually in the same PowerShell session after setting the brief:

```powershell
uv run python main.py
uv run python analyst.py
uv run python strategy.py
uv run python head_planner.py
```

Quality/validation:

```powershell
uv run python tests/validate_research.py
uv run python tests/validate_analysis.py
uv run python tests/validate_strategy.py
uv run python tools/quality_evaluation.py
uv run python tools/scenario_evaluator.py
uv run pytest -v
```

## 10. Streamlit Demo

```powershell
uv run streamlit run streamlit_app.py
```

## 11. Google Docs and PDF Export (CrewAI)

1. Enable Google Docs API + Google Drive API in Google Cloud.
2. Create an OAuth Desktop client JSON and save as `credentials/google_oauth_client.json`.
3. Configure the OAuth file paths in `.env` if you use a different location. Each full CrewAI pipeline run or standalone Head Planner run automatically adds a readable generation time, saves a timestamped Markdown copy, checks for empty sections/fields and Markdown formatting issues, then exports a new Google Doc and timestamped PDF. Quality results are written to `outputs/report_quality.json`.

To re-export the latest report manually:

```powershell
uv run python tools/export_docs.py
```

## 12. Outputs

| File | Description |
|---|---|
| `outputs/research_evidence.json` | Research evidence with URLs and `evidence_id`s |
| `outputs/analysis_report.json` | Competitor/pricing/SWOT/4P-7P analysis |
| `outputs/gtm_strategy.json` | GTM strategy |
| `outputs/final_market_research_report.md` | Final CrewAI report |
| `outputs/final_market_research_report_<timestamp>.md` | Timestamped report archive |
| `outputs/final_market_research_report_<timestamp>.pdf` | Timestamped PDF export |
| `outputs/report_quality.json` | Empty-field and Markdown formatting checks |
| `outputs/quality_report.json` | Quality checks |
| `outputs/usage_report.json` | Token/cost usage |
| `outputs/scenario_test_report.json` | Scenario/consistency checks |
| `outputs/export_report.json` | Google Docs export result |

Sample final reports in repo (for review): `docs/final_market_research_report.md` and `n8n/n8n_final_report.md`.

## 13. Known Limitations

- LLM outputs can vary between runs.
- URL reachability does not prove a claim is fully supported by page content.
- Secondary-source pricing should be treated as unverified unless confirmed on official pricing pages.

## 14. Troubleshooting

- **Missing API keys:** check `.env` (`GEMINI_API_KEY`, `SERPAPI_API_KEY`).
- **Stale output / stage failure:** check `logs/pipeline.log` and `outputs/*_raw.txt`.
- **n8n MCP errors:** ensure `uv run python tools/mcp_server.py --transport streamable-http` is running and reachable from Docker.
- **n8n cost tracker missing:** restart cost helper in the n8n container and check `http://127.0.0.1:8787/health`.

## 15. Comparison

See `docs/n8n-vs-crewai.md` for the CrewAI vs n8n result comparison.



