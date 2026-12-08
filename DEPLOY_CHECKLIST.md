# Quantum Gateway — Production Deploy Checklist

**Status: 6 Dec 2026 — code is production-ready locally; nothing is deployed
live yet.** Builds pass, tests pass, login works, billing works with test
data. This checklist is the remaining path to a live deploy.

## 0. Pre-deploy (both paths)

- [ ] `git status` clean — commit the working tree first (audit + login +
      UI fixes are currently uncommitted on branch `codex`).
- [ ] `NODE_ENV=production npm run build` passes in `apps/dashboard` and
      `apps/admin`; `npx tsc --noEmit` clean in both;
      `.venv/bin/python -m pytest tests/ -q` passes (39 tests, 6 Dec 2026).
- [ ] Copy `.env.example` to `.env` (local) or
      `infrastructure/docker/.env` (Docker) and fill in real values.
      Never commit a filled-in `.env`.
- [ ] Stripe keys are **test mode only** (`sk_test_...` / `pk_test_...`).
      Live keys are never used for testing.
- [ ] Create a real admin user and **disable/remove the dev seed user**
      (`dev@quantum-gateway.local` / `dev-password`, created by
      `scripts/seed_dev.py` for local testing only). Until then anyone
      with the seed script's known password can sign in.
- [ ] JWT keys: use the pair in `infrastructure/docker/secrets/`
      (Docker) or paste PEM content into env vars (Vercel — `file://`
      paths do not work there).
- [ ] Set `CORS_ALLOWED_ORIGINS` and `FRONTEND_URL` to the real domains.
      Local dev needs both `http://localhost:3000` **and**
      `http://127.0.0.1:3000` (plus `:3003` for admin) — browsers treat
      them as different origins, and the API rejects the one that is
      missing.
- [ ] Decide the per-model price table — usage cost currently reports `0`
      (no price table exists yet), so do not show cost to customers.
- [ ] Password reset / forgot-password flow is **not implemented** — users
      who forget a password need an admin to reset it (direct DB update
      for now).

## 1. Recommended path: Docker on the Mac (do this first)

Why first: everything already runs this way today (gateway :8000,
dashboard :3000, admin :3003, Postgres :5432, Redis :6379), the vLLM
providers are optional, and no cloud accounts are needed. Vercel needs
managed Postgres/Redis first (see §2).

```bash
cd /Users/sachin/quantum-gateway/infrastructure/docker
cp ../../.env.example .env
# edit .env: POSTGRES_PASSWORD, STRIPE_* (test), OPENROUTER_API_KEY
#            (optional), CORS_ALLOWED_ORIGINS, FRONTEND_URL

docker compose up -d --build
docker compose ps
curl http://localhost:8000/health        # {"status":"healthy"}
curl http://localhost:8000/ready
curl -s http://localhost:3000/ -o /dev/null -w "%{http_code}
"   # 200
curl -s http://localhost:3003/ -o /dev/null -w "%{http_code}
"   # 200
docker compose logs -f gateway
```

Notes:
- `vllm-*` / `sglang-deepseek` services are behind the `gpu` profile and
  need an NVIDIA GPU host — they do **not** start with a plain
  `docker compose up` and do not run on the Mac. The gateway works
  without them (OpenRouter / Together / ollama-proxy upstreams).
- `docker compose up -d` also starts Prometheus :9090, Grafana :3002,
  Loki :3100. Grafana default login is `admin` / `GF_SECURITY_ADMIN_PASSWORD`.
- To stop: `docker compose down` (add `-v` only if you intend to wipe data).
- The Mac must stay on — this path is not highly available.

## 2. Alternative path: Vercel (later, after managed data services)

Vercel's email (5 Dec 2026) offers one-click import of 3 projects from
GitHub `sachin7x/quantum-gateway`: `apps/admin` (Next.js), `apps/dashboard`
(Next.js), and the root FastAPI. What is still missing:

- [ ] **Postgres host**: provision one (Neon or Supabase) and set
      `DATABASE_URL` in every Vercel project. Vercel does not host Postgres.
- [ ] **Redis host**: provision one (Upstash) and set `REDIS_URL`.
      Usage metering and concurrency limits depend on Redis.
- [ ] **Gateway project**: import the repo root, set all env vars from
      `.env.example` (paste JWT PEM content — no `file://` paths),
      `NEXT_PUBLIC_API_URL` = the deployed gateway URL.
- [ ] **Dashboard / Admin projects**: root directories `apps/dashboard`
      and `apps/admin`; set `NEXT_PUBLIC_API_URL` to the gateway URL.
- [ ] **Stripe webhook**: point it at
      `https://<gateway-domain>/webhooks/stripe` and set
      `STRIPE_WEBHOOK_SECRET` from the new endpoint.
- [ ] **Local models do not work from Vercel**: the Mac's ollama-proxy
      (`:11435`) is not reachable from Vercel — only OpenRouter / Together
      (or another hosted upstream) can serve models there.
- [ ] Vercel serverless limits apply to the FastAPI project (cold starts,
      execution timeouts) — watch `/v1/chat/completions` latency after
      the first deploy.

## 3. After the first live deploy (either path)

- [ ] Sign in with the real admin account; verify `/`, `/billing`,
      API Keys create/revoke, and a real chat completion in Playground.
- [ ] Create a Stripe **test** checkout and confirm the webhook updates
      the subscription (check `/v1/billing/events`).
- [ ] Verify `/v1/billing/usage/summary` counts a real request.
- [ ] Set up backups for Postgres (compose volume `postgres_data` is
      local-only) before any real customer data exists.
