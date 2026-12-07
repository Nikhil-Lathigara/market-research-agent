const { computeCost } = require('./cost_lib');

const execId = Number(process.argv[2]);
const inRate = Number(process.argv[3] || 0.10);
const outRate = Number(process.argv[4] || 0.40);
const budget = Number(process.argv[5] || 1.00);

if (!Number.isFinite(execId) || execId <= 0) {
  console.log(JSON.stringify({ error: 'usage: node cost_tracker.js <executionId> [inRate] [outRate] [budget]' }));
  process.exit(1);
}

try {
  const result = computeCost(execId, { inRate, outRate, budget });
  console.log(JSON.stringify(result));
  if (result.error) process.exit(2);
} catch (error) {
  console.log(JSON.stringify({ execution_id: execId, error: String(error && error.stack ? error.stack : error) }));
  process.exit(3);
}
