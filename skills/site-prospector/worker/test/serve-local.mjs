// Local stand-in for the Worker (in-memory KV) to try preview.py without deploying.
//   node test/serve-local.mjs   ->  http://127.0.0.1:8787  (ADMIN_KEY=local)
import http from "node:http";
import worker from "../src/index.js";

const m = new Map();
const KV = {
  get: async (k) => (m.has(k) ? m.get(k).v : null),
  getWithMetadata: async (k) => (m.has(k) ? { value: m.get(k).v, metadata: m.get(k).md } : { value: null, metadata: null }),
  put: async (k, v, o = {}) => void m.set(k, { v, md: o.metadata }),
  delete: async (k) => void m.delete(k),
  list: async ({ prefix }) => ({ keys: [...m.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })) }),
};
const env = { PREVIEWS: KV, ADMIN_KEY: "local", CONTACT_WA: "972553068678", DEFAULT_EXPIRY_DAYS: "7" };

http.createServer(async (req, res) => {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  const r = await worker.fetch(new Request("http://127.0.0.1:8787" + req.url, { method: req.method, headers: req.headers, body: ["GET", "HEAD"].includes(req.method) ? undefined : Buffer.concat(chunks) }), env);
  res.writeHead(r.status, Object.fromEntries([...r.headers].filter(([k]) => k !== "set-cookie")));
  const sc = r.headers.get("set-cookie");
  if (sc) res.setHeader("set-cookie", sc);
  res.end(Buffer.from(await r.arrayBuffer()));
}).listen(8787, () => console.log("local preview host on :8787"));
