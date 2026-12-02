// Preview host for client site mock-ups.
// Public:  GET /p/<token>/...        (optional password, noindex, watermark banner)
// Admin:   /admin/...                (Authorization: Bearer <ADMIN_KEY>)
//
// KV layout:  m:<token>        -> JSON meta {business, pwHash, expiresAt, revoked, views, fails, ...}
//             f:<token>:<path> -> file body (base64 text), metadata {type}
//
// Honest limit: anything a browser can render can be copied. This host makes taking
// the site unattractive (watermark, no source download links, short expiry, instant
// revoke, no search indexing) - it does not make copying impossible.

const enc = new TextEncoder();
const MAX_FAILS = 8;

async function sha256(s) {
  const d = await crypto.subtle.digest("SHA-256", enc.encode(s));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
const json = (o, status = 200) =>
  new Response(JSON.stringify(o, null, 2), { status, headers: { "content-type": "application/json; charset=utf-8" } });
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const b64ToBytes = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));

function safeHeaders(extra = {}) {
  return {
    "x-robots-tag": "noindex, nofollow, noarchive",
    "cache-control": "no-store",
    "referrer-policy": "no-referrer",
    "x-frame-options": "DENY",
    "x-content-type-options": "nosniff",
    ...extra,
  };
}

function gone(msg = "הקישור הזה כבר לא פעיל.") {
  return new Response(
    `<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><meta name=robots content=noindex><title>הקישור לא פעיל</title><body style="font:18px system-ui;display:grid;place-items:center;min-height:100vh;margin:0;background:#111;color:#eee;direction:rtl"><p>${esc(msg)}</p>`,
    { status: 410, headers: safeHeaders({ "content-type": "text/html; charset=utf-8" }) }
  );
}

function passwordPage(token, business, wrong) {
  return new Response(
    `<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><meta name=robots content=noindex><title>תצוגה מקדימה</title>
<body style="font:18px system-ui;display:grid;place-items:center;min-height:100vh;margin:0;background:#111;color:#eee;direction:rtl">
<form method=post style="display:grid;gap:14px;width:min(360px,86vw)">
<h1 style="font-size:24px;margin:0">תצוגה מקדימה${business ? " ל" + esc(business) : ""}</h1>
<input name=password type=password placeholder="סיסמה" autofocus required style="font:inherit;padding:14px;border-radius:8px;border:1px solid #444;background:#1c1c1c;color:#eee">
${wrong ? '<div style="color:#ff8a8a">סיסמה שגויה</div>' : ""}
<button style="font:inherit;padding:14px;border-radius:8px;border:0;background:#fff;color:#111;font-weight:600">כניסה</button></form>`,
    { status: wrong ? 401 : 200, headers: safeHeaders({ "content-type": "text/html; charset=utf-8" }) }
  );
}

function banner(meta, env) {
  const wa = (env.CONTACT_WA || "").replace(/\D/g, "");
  const link = wa ? `https://wa.me/${wa}?text=${encodeURIComponent("היי, ראיתי את התצוגה המקדימה" + (meta.business ? " של " + meta.business : ""))}` : "";
  const label = esc(meta.business || "");
  const mark = `<div aria-hidden="true" style="position:fixed;inset:0;z-index:2147483645;pointer-events:none;opacity:.07;display:grid;grid-template-columns:repeat(3,1fr);grid-auto-rows:220px;overflow:hidden;font:700 26px system-ui;color:#000;transform:rotate(-18deg) scale(1.6)">${Array.from({ length: 36 }, () => "<span>תצוגה מקדימה</span>").join("")}</div>`;
  const bar = `<div dir="rtl" style="position:fixed;inset:auto 0 0 0;z-index:2147483646;display:flex;gap:12px;align-items:center;justify-content:center;flex-wrap:wrap;padding:10px 14px;background:#111;color:#fff;font:15px system-ui">
<span>תצוגה מקדימה בלבד${label ? " · " + label : ""} · לא האתר הסופי</span>${link ? `<a href="${link}" style="color:#111;background:#fff;padding:7px 14px;border-radius:8px;text-decoration:none;font-weight:600">מתעניינים? דברו איתי</a>` : ""}</div>`;
  const guard = `<script>document.addEventListener("contextmenu",function(e){e.preventDefault()});</script>`;
  return mark + bar + guard;
}

async function getMeta(env, token) {
  const raw = await env.PREVIEWS.get("m:" + token);
  return raw ? JSON.parse(raw) : null;
}
const putMeta = (env, token, meta, ttl) =>
  env.PREVIEWS.put("m:" + token, JSON.stringify(meta), ttl ? { expirationTtl: ttl } : undefined);

function cookieKey(token) { return "pv_" + token.slice(0, 12); }
function readCookie(req, name) {
  const m = (req.headers.get("cookie") || "").match(new RegExp("(?:^|; )" + name + "=([^;]*)"));
  return m ? m[1] : "";
}

async function servePublic(req, env, url) {
  const m = url.pathname.match(/^\/p\/([A-Za-z0-9_-]{16,64})(\/.*)?$/);
  if (!m) return new Response("Not found", { status: 404, headers: safeHeaders() });
  const token = m[1];
  if (!m[2]) return Response.redirect(url.origin + "/p/" + token + "/", 301);
  let path = decodeURIComponent(m[2].slice(1)) || "index.html";
  if (path.endsWith("/")) path += "index.html";
  if (path.includes("..")) return new Response("Bad path", { status: 400, headers: safeHeaders() });

  const meta = await getMeta(env, token);
  if (!meta || meta.revoked || (meta.expiresAt && Date.now() > meta.expiresAt)) return gone();

  if (meta.pwHash) {
    const expect = await sha256(meta.pwHash + ":" + env.ADMIN_KEY);
    const have = readCookie(req, cookieKey(token));
    if (have !== expect) {
      if ((meta.fails || 0) >= MAX_FAILS) return gone("יותר מדי ניסיונות. בקשו קישור חדש.");
      if (req.method === "POST") {
        const pw = String((await req.formData()).get("password") || "");
        if ((await sha256(token + ":" + pw)) === meta.pwHash) {
          return new Response(null, {
            status: 303,
            headers: safeHeaders({ location: url.pathname, "set-cookie": `${cookieKey(token)}=${expect}; Path=/p/${token}/; HttpOnly; Secure; SameSite=Lax; Max-Age=86400` }),
          });
        }
        meta.fails = (meta.fails || 0) + 1;
        await putMeta(env, token, meta);
        return passwordPage(token, meta.business, true);
      }
      return passwordPage(token, meta.business, false);
    }
  }

  const { value, metadata } = await env.PREVIEWS.getWithMetadata("f:" + token + ":" + path);
  if (value == null) return new Response("Not found", { status: 404, headers: safeHeaders() });
  const type = (metadata && metadata.type) || "application/octet-stream";

  if (path === "index.html" || /^text\/html/.test(type)) {
    meta.views = (meta.views || 0) + 1;
    meta.lastView = Date.now();
    if (!meta.firstView) meta.firstView = meta.lastView;
    await putMeta(env, token, meta);
    let html = new TextDecoder().decode(b64ToBytes(value));
    const inj = banner(meta, env);
    html = /<\/body>/i.test(html) ? html.replace(/<\/body>/i, inj + "</body>") : html + inj;
    return new Response(html, { headers: safeHeaders({ "content-type": "text/html; charset=utf-8" }) });
  }
  return new Response(b64ToBytes(value), { headers: safeHeaders({ "content-type": type }) });
}

async function admin(req, env, url) {
  const auth = req.headers.get("authorization") || "";
  if (!env.ADMIN_KEY || auth !== "Bearer " + env.ADMIN_KEY) return json({ error: "unauthorized" }, 401);
  const parts = url.pathname.split("/").filter(Boolean); // admin sites [token] [action]
  if (parts[1] !== "sites") return json({ error: "not found" }, 404);
  const token = parts[2];

  if (!token && req.method === "GET") {
    const list = await env.PREVIEWS.list({ prefix: "m:" });
    const out = [];
    for (const k of list.keys) {
      const meta = JSON.parse((await env.PREVIEWS.get(k.name)) || "null");
      if (meta) out.push({ token: k.name.slice(2), ...meta, pwHash: undefined, status: meta.revoked ? "revoked" : meta.expiresAt && Date.now() > meta.expiresAt ? "expired" : "active" });
    }
    return json(out);
  }
  if (!/^[A-Za-z0-9_-]{16,64}$/.test(token || "")) return json({ error: "bad token" }, 400);

  if (req.method === "PUT" && !parts[3]) {
    const body = await req.json();
    const days = Number(body.expiresDays ?? env.DEFAULT_EXPIRY_DAYS ?? 7);
    const meta = {
      business: body.business || "",
      phone: body.phone || "",
      note: body.note || "",
      createdAt: Date.now(),
      expiresAt: days > 0 ? Date.now() + days * 864e5 : 0,
      pwHash: body.password ? await sha256(token + ":" + body.password) : "",
      revoked: false, views: 0, fails: 0,
    };
    const ttl = days > 0 ? Math.max(60, Math.ceil(days * 86400) + 86400) : undefined;
    for (const [path, f] of Object.entries(body.files || {})) {
      await env.PREVIEWS.put("f:" + token + ":" + path, f.b64, { metadata: { type: f.type }, ...(ttl ? { expirationTtl: ttl } : {}) });
    }
    await putMeta(env, token, meta, ttl);
    return json({ ok: true, token, url: `${url.origin}/p/${token}/`, expiresAt: meta.expiresAt });
  }
  const meta = await getMeta(env, token);
  if (!meta) return json({ error: "not found" }, 404);

  if (req.method === "GET" && !parts[3]) return json({ token, ...meta, pwHash: undefined });
  if (req.method === "POST" && parts[3] === "revoke") {
    meta.revoked = true; meta.revokedAt = Date.now();
    await putMeta(env, token, meta);
    return json({ ok: true, status: "revoked" });
  }
  if (req.method === "POST" && parts[3] === "extend") {
    const days = Number((await req.json()).days || 7);
    meta.expiresAt = Date.now() + days * 864e5; meta.revoked = false;
    await putMeta(env, token, meta);
    return json({ ok: true, expiresAt: meta.expiresAt });
  }
  if (req.method === "DELETE") {
    const list = await env.PREVIEWS.list({ prefix: "f:" + token + ":" });
    for (const k of list.keys) await env.PREVIEWS.delete(k.name);
    await env.PREVIEWS.delete("m:" + token);
    return json({ ok: true, deleted: list.keys.length });
  }
  return json({ error: "not found" }, 404);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname.startsWith("/admin/")) return admin(req, env, url);
    if (url.pathname.startsWith("/p/")) return servePublic(req, env, url);
    if (url.pathname === "/robots.txt") return new Response("User-agent: *\nDisallow: /\n", { headers: { "content-type": "text/plain" } });
    return new Response("", { status: 404, headers: safeHeaders() });
  },
};
