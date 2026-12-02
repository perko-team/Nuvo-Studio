# Client previews (Cloudflare Worker)

Hosts site mock-ups behind a private link: random token, optional password, expiry, instant revoke, view counter, noindex, watermark banner with a WhatsApp button.

## Deploy once (about 10 minutes, free plan is enough)

```bash
cd preview-worker
npm install
npx wrangler login
npx wrangler kv namespace create PREVIEWS      # paste the printed id into wrangler.toml
npx wrangler secret put ADMIN_KEY              # choose a long random string, keep it
npx wrangler deploy                            # prints https://client-previews.<you>.workers.dev
```

Then on the machine that runs the skill:

```bash
export PREVIEW_BASE=https://client-previews.<you>.workers.dev
export PREVIEW_ADMIN_KEY=<the ADMIN_KEY you chose>
```

Optional: attach your own domain (e.g. `preview.yourdomain.co.il`) under Workers → Settings → Domains. A link on your own domain looks more serious than workers.dev.

## Test

```bash
npm test
```

## What protects the site, and what does not

Does: link is unguessable (144 bits), expires in 7 days by default, `revoke` kills it at once, password with lockout after 8 wrong tries, `noindex` so Google never lists it, watermark and a "preview only" bar over every page, right-click disabled, no source or zip download.

Does not: nothing stops a determined person from screenshotting or saving what their own browser rendered. The real protection is that the preview is a draft with the business's name over it and a link that dies. For anything more, keep the final code and assets out of the preview and deliver them only after payment.
