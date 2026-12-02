import assert from "node:assert/strict";
import worker from "../src/index.js";

class KV {
  constructor() { this.m = new Map(); }
  async get(k) { return this.m.has(k) ? this.m.get(k).v : null; }
  async getWithMetadata(k) { const e = this.m.get(k); return e ? { value: e.v, metadata: e.md } : { value: null, metadata: null }; }
  async put(k, v, o = {}) { this.m.set(k, { v, md: o.metadata }); }
  async delete(k) { this.m.delete(k); }
  async list({ prefix }) { return { keys: [...this.m.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })) }; }
}
const env = { PREVIEWS: new KV(), ADMIN_KEY: "adm", CONTACT_WA: "972500000000", DEFAULT_EXPIRY_DAYS: "7" };
const B = "https://x.dev";
const call = (path, init = {}) => worker.fetch(new Request(B + path, init), env);
const A = { authorization: "Bearer adm" };
const b64 = (s) => Buffer.from(s).toString("base64");
const token = "abcdEFGH12345678xyz_";

// admin needs the key
assert.equal((await call("/admin/sites")).status, 401);

// publish
let r = await call("/admin/sites/" + token, { method: "PUT", headers: A, body: JSON.stringify({ business: "קפה דוגמה", password: "1234", files: { "index.html": { type: "text/html", b64: b64("<html><body><h1>hi</h1></body></html>") }, "a.css": { type: "text/css", b64: b64("body{}") } } }) });
assert.equal(r.status, 200);

// password gate
r = await call("/p/" + token + "/");
assert.equal(r.status, 200);
assert.match(await r.text(), /type=password/);
r = await call("/p/" + token + "/", { method: "POST", body: new URLSearchParams({ password: "nope" }) });
assert.equal(r.status, 401);
r = await call("/p/" + token + "/", { method: "POST", body: new URLSearchParams({ password: "1234" }) });
assert.equal(r.status, 303);
const cookie = r.headers.get("set-cookie").split(";")[0];

// content with banner, noindex, asset
r = await call("/p/" + token + "/", { headers: { cookie } });
let t = await r.text();
assert.match(t, /<h1>hi<\/h1>/); assert.match(t, /תצוגה מקדימה בלבד/); assert.match(t, /wa\.me\/972500000000/);
assert.match(r.headers.get("x-robots-tag"), /noindex/);
r = await call("/p/" + token + "/a.css", { headers: { cookie } });
assert.equal(await r.text(), "body{}");

// views counted, listing hides pw hash
r = await call("/admin/sites", { headers: A });
const list = await r.json();
assert.equal(list[0].views, 1); assert.equal(list[0].status, "active"); assert.equal(list[0].pwHash, undefined);

// revoke kills access, extend revives
await call("/admin/sites/" + token + "/revoke", { method: "POST", headers: A });
assert.equal((await call("/p/" + token + "/", { headers: { cookie } })).status, 410);
await call("/admin/sites/" + token + "/extend", { method: "POST", headers: A, body: JSON.stringify({ days: 3 }) });
assert.equal((await call("/p/" + token + "/", { headers: { cookie } })).status, 200);

// lockout after repeated wrong passwords
for (let i = 0; i < 8; i++) await call("/p/" + token + "/", { method: "POST", body: new URLSearchParams({ password: "x" + i }) });
assert.equal((await call("/p/" + token + "/", { method: "POST", body: new URLSearchParams({ password: "1234" }) })).status, 410);

// delete wipes everything
r = await call("/admin/sites/" + token, { method: "DELETE", headers: A });
assert.equal((await r.json()).deleted, 2);
assert.equal((await call("/p/" + token + "/", { headers: { cookie } })).status, 410);
console.log("worker tests passed");
