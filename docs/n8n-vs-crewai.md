# CrewAI vs n8n - Result Comparison

Same brief: **AI interview prep platforms (India)**. Same model (`gemini-3.5-flash-lite`, temp 0.2) and same MCP tools (`search_web`, `validate_url`, `fetch_webpage`). Fresh single runs (2026-12-07).

## How it was run

| | CrewAI | n8n |
|---|---|---|
| Run method | `uv run python run_pipeline.py` (local pipeline) | Run from n8n dashboard (Manual Trigger) |
| Flow | 4 agents in sequence: Research -> Analyst -> Strategy -> Head Planner | 4-agent workflow in n8n dashboard: Planner -> Research -> Analyst -> Strategy -> Report |

## Results

| Metric | CrewAI | n8n |
|---|---:|---:|
| Total time | 161.62 s | 62.46 s |
| Research | 94.53 s | 24.68 s |
| Analyst | 16.03 s | 5.58 s |
| Strategy | 29.49 s | 20.26 s |
| Final report/planner | 21.56 s | 5.27 s |
| Prompt tokens | 160,639 | 71,997 |
| Completion tokens | 20,487 | 14,467 |
| **Total tokens** | **181,126** | **86,464** |
| **Estimated cost** | **$0.024259** | **$0.012987** |
| Final output | `outputs/final_market_research_report.md` | `n8n/n8n_final_report.md` + Google Doc/PDF export |

## Quality (from these runs)

| Check | CrewAI | n8n |
|---|---|---|
| Output produced | Yes (research, analysis, strategy, final report) | Yes (research, analysis, strategy, final report) |
| Report style | Structured markdown report | Structured report, also exported to Google Docs/PDF |
| Evidence depth | Higher (larger research/token usage) | Lower (faster, smaller run) |
| Cost tracking | Built-in usage report (`outputs/usage_report.json`) | Cost tracker workflow/report (`n8n/n8n_usage_summary.json`) |

## Takeaway

- **n8n** was faster and cheaper in this run.
- **CrewAI** used more tokens/time and produced a deeper research pass.
- Both produced a complete market-research + GTM report for the same brief.
