const fs = require('fs');
const path = require('path');
const { DatabaseSync } = require('node:sqlite');

const PNPM = '/usr/local/lib/node_modules/n8n/node_modules/.pnpm';
const DB_PATH = '/home/node/.n8n/database.sqlite';
const LOG_PATH = '/home/node/.n8n/cost_log.jsonl';
const STAGE_NAMES = new Set(['Head Planner', 'Research Agent', 'Analyst Agent', 'Strategy Agent']);

function loadFlatted() {
  if (typeof globalThis.__flatted === 'undefined') {
    const dir = fs.readdirSync(PNPM).find((d) => d.startsWith('flatted@'));
    if (!dir) throw new Error('flatted package not found');
    globalThis.__flatted = require(path.join(PNPM, dir, 'node_modules', 'flatted'));
  }
  return globalThis.__flatted;
}

function round(n, d = 6) {
  const f = 10 ** d;
  return Math.round(n * f) / f;
}

function computeCost(execId, options = {}) {
  const inRate = Number(options.inRate ?? 0.10);
  const outRate = Number(options.outRate ?? 0.40);
  const budget = Number(options.budget ?? 1.00);
  const appendLog = options.appendLog !== false;

  if (!Number.isFinite(execId) || execId <= 0) {
    return { execution_id: execId, error: 'invalid_execution_id' };
  }

  const db = new DatabaseSync(DB_PATH, { readOnly: true });
  try {
    db.exec('PRAGMA busy_timeout = 5000');
    const exec = db.prepare(
      'SELECT id, workflowId, status, mode, startedAt, stoppedAt FROM execution_entity WHERE id = ?'
    ).get(execId);
    if (!exec) return { execution_id: execId, error: 'execution_not_found' };

    const dataRow = db.prepare('SELECT data FROM execution_data WHERE executionId = ?').get(execId);
    if (!dataRow || !dataRow.data) {
      return { execution_id: execId, status: exec.status, error: 'execution_data_not_stored_yet' };
    }

    let raw = dataRow.data;
    if (Buffer.isBuffer(raw)) raw = raw.toString('utf8');
    const execution = loadFlatted().parse(raw);
    const runData = execution?.resultData?.runData || {};

    const perNode = {};
    const stages = {};
    let promptTokens = 0;
    let completionTokens = 0;
    let estimated = false;
    let calls = 0;

    const collectUsage = (nodeName, obj) => {
      if (nodeName === '__proto__' || Array.isArray(obj) || !obj || typeof obj !== 'object') return;
      const usage = obj.tokenUsage || obj.tokenUsageEstimate;
      if (usage && typeof usage.totalTokens === 'number' && typeof usage.promptTokens === 'number') {
        const node = perNode[nodeName] || (perNode[nodeName] = {
          prompt_tokens: 0, completion_tokens: 0, total_tokens: 0, llm_calls: 0, estimated: false,
        });
        const isEstimate = !obj.tokenUsage;
        node.prompt_tokens += usage.promptTokens;
        node.completion_tokens += usage.completionTokens;
        node.total_tokens += usage.totalTokens;
        node.llm_calls += 1;
        node.estimated = node.estimated || isEstimate;
        promptTokens += usage.promptTokens;
        completionTokens += usage.completionTokens;
        estimated = estimated || isEstimate;
        calls += 1;
      }
    };

    for (const [nodeName, runs] of Object.entries(runData)) {
      if (!Array.isArray(runs)) continue;
      for (const run of runs) {
        if (run && STAGE_NAMES.has(nodeName) && typeof run.executionTime === 'number') {
          stages[nodeName] = (stages[nodeName] || 0) + run.executionTime;
        }
        const data = run && run.data;
        if (!data) continue;
        for (const branch of Object.values(data)) {
          const branchArr = Array.isArray(branch) ? branch : [branch];
          for (const output of branchArr) {
            const outputs = Array.isArray(output) ? output : [output];
            for (const item of outputs) {
              if (item && item.json) collectUsage(nodeName, item.json);
            }
          }
        }
      }
    }

    let wallSeconds = null;
    if (exec.startedAt && exec.stoppedAt) {
      const start = new Date(exec.startedAt).getTime();
      const stop = new Date(exec.stoppedAt).getTime();
      if (Number.isFinite(start) && Number.isFinite(stop)) wallSeconds = round((stop - start) / 1000, 3);
    }

    const costUsd = round((promptTokens / 1e6) * inRate + (completionTokens / 1e6) * outRate, 6);
    const result = {
      execution_id: execId,
      workflow_id: exec.workflowId,
      status: exec.status,
      mode: exec.mode,
      started_at: exec.startedAt,
      stopped_at: exec.stoppedAt,
      wall_clock_seconds: wallSeconds,
      tokens: {
        prompt: promptTokens,
        completion: completionTokens,
        total: promptTokens + completionTokens,
        estimated,
        provider_reported: !estimated,
        llm_calls: calls,
      },
      cost: {
        usd: costUsd,
        currency: 'USD',
        input_per_1m_tokens_usd: inRate,
        output_per_1m_tokens_usd: outRate,
        budget_limit_usd: budget,
        budget_exceeded: costUsd > budget,
        budget_remaining_usd: round(Math.max(budget - costUsd, 0), 6),
      },
      stages_ms: stages,
      per_model: perNode,
      cost_source: 'n8n execution_data (runData ai_languageModel tokenUsage) x configured rates',
    };

    if (appendLog) {
      try {
        fs.appendFileSync(LOG_PATH, JSON.stringify(result) + '\n');
      } catch (e) {
        result.log_write_error = String(e);
      }
    }
    return result;
  } finally {
    db.close();
  }
}

module.exports = { computeCost };
