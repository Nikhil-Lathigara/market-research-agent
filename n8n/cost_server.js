const http = require('http');
const { computeCost } = require('./cost_lib');

const PORT = Number(process.env.COST_HELPER_PORT || 8787);
const HOST = process.env.COST_HELPER_HOST || '127.0.0.1';

function send(res, status, body) {
  const payload = JSON.stringify(body);
  res.writeHead(status, { 'content-type': 'application/json', 'content-length': Buffer.byteLength(payload) });
  res.end(payload);
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url || '/', `http://${HOST}:${PORT}`);

  if (url.pathname === '/health') return send(res, 200, { ok: true, service: 'n8n-cost-helper' });

  if (url.pathname === '/cost') {
    const id = Number(url.searchParams.get('id'));
    const options = {
      inRate: Number(url.searchParams.get('in') || 0.10),
      outRate: Number(url.searchParams.get('out') || 0.40),
      budget: Number(url.searchParams.get('budget') || 1.00),
    };
    try {
      const result = computeCost(id, options);
      if (result.error === 'execution_data_not_stored_yet') return send(res, 409, result);
      if (result.error) return send(res, 404, result);
      return send(res, 200, result);
    } catch (error) {
      return send(res, 500, { error: String(error && error.stack ? error.stack : error) });
    }
  }

  return send(res, 404, { error: 'not_found' });
});

server.listen(PORT, HOST, () => {
  console.log(`n8n cost helper listening on http://${HOST}:${PORT}`);
});
