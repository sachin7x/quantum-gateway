# Quantum Gateway — Configuration Notes (for all agents)
# Last updated: 5 Dec 2026 — full configuration pass

## What this project is
OpenAI-compatible multi-provider AI inference gateway (FastAPI + Next.js).
- Gateway API: `apps/gateway/main.py` — `/health`, `/ready`, `/v1/models`,
  `/v1/chat/completions`, `/v1/messages` (Anthropic-compatible), `/metrics`, `/docs`
- Dashboard: `apps/dashboard` (Next.js 14, npm — NOT pnpm)
- Admin panel: `apps/admin` (Next.js 14)
- Docs app: `apps/docs` — EMPTY stub, nothing built yet
- Packages: core, providers, auth, billing, database, observability
- Infra: `infrastructure/docker` (compose), helm, kubernetes, terraform

## Port map (this Mac — checked 5 Dec 2026)
| Service | Port | Notes |
|---|---|---|
| Gateway API | 8000 | no clash |
| Dashboard | 3000 | no clash |
| Admin panel | **3003** | moved from 3001 on 5 Dec 2026 — 3001 is FreeLLMAPI |
| Grafana | 3002 | no clash |
| PostgreSQL | 5432 | no clash |
| Redis | 6379 | no clash |
| Prometheus | 9090 | no clash |
| Loki | 3100 | no clash |
| vLLM / SGLang | 8001–8005 | `gpu` compose profile only — never on this Mac |

Do NOT use these Mac ports — already taken by the local proxy stack:
8080 Antigravity proxy, 8082 FCC proxy, 8085 Puter, 8095 Bifrost, 11435 ollama-proxy, 3001 FreeLLMAPI.

## Environment files
- `infrastructure/docker/.env.example` — template with REPLACE_ME placeholders
- `infrastructure/docker/env.dev` — LIVE dev values (named env.dev, not .env,
  because the Mac agent cannot write dot-env files). Copy to `.env` or pass
  `--env-file env.dev` to docker compose. Provider/Stripe keys are EMPTY.
- `env.local.dev` — LIVE host-dev values (no Docker). Copy to `.env.local` or
  `source` it before running uvicorn / `npm run dev`.
- JWT keypair already exists: `infrastructure/docker/secrets/jwt_private_key.pem`
  + `jwt_public_key.pem` (created 15 Nov 2026). Do NOT regenerate casually —
  issued API keys/JWTs depend on the same keypair. If the secrets are missing,
  the gateway silently generates ephemeral keys on every start (auth breaks
  across restarts).

## Providers actually wired (router.py) — 5 Dec 2026
Registered: vLLM (GLM/Qwen/Llama/Nemotron — disabled, no GPU on this Mac),
OpenRouter, Together, and ONE custom OpenAI-compatible upstream: `ollama-proxy`
(`QG_PROXY_URL`, default enabled, priority 50). The ollama-proxy on this Mac
(port 11435) is the only live model source until a real provider key is added.
NOT wired: Fireworks, DeepSeek, Z.ai — no adapters exist, so their env vars
were removed from docker-compose.yml on 5 Dec 2026. SGLang has no adapter either
(only the compose service definition exists).

## Docker vs host networking — the one thing that bites
Inside Docker, `localhost` = the container itself. The gateway reaches the
Mac's ollama-proxy via `host.docker.internal:11435` (set in compose + env.dev).
On the host (uvicorn), plain `http://localhost:11435/v1` is correct
(set in env.local.dev). Do not swap them.

## Database
No Alembic migrations exist (pyproject points at `packages/database/migrations`,
which does not exist). Tables are created automatically by `init_db()`
(`Base.metadata.create_all`) when the gateway starts. The README's
`pnpm --filter=database migrate:dev` does NOT work — there is no root
package.json / pnpm-workspace. Do not run it.
Seed a dev user + plan + API key: `scripts/seed_dev.py` (dev@quantum-gateway.local,
plan `dev-pro`, OpenRouter model IDs). It prints a fresh API key on each run.

## History (from workspace/learning-journal.md)
- 16 Nov 2026: stack was FULLY OPERATIONAL (postgres + redis + gateway healthy;
  /health, /ready, /v1/models, /metrics verified; semgrep passed).
  Test user test@quantum-gateway.io created (key recorded in the journal).
- 18 Nov 2026: dashboard ui.tsx fixes (duplicate cn/Textarea/Select removed,
  useState import, Card/StatCard exports). Session ended with ALL containers
  STOPPED and removed on Sachin's instruction ("stop Quantum Gateway").
  `npm run build` success was NEVER proven (prerender error noted in transcript).
- 5 Dec 2026: full configuration pass — env files, admin port 3001→3003,
  QG_PROXY_URL host.docker.internal fix, dead Fireworks/DeepSeek/Z.ai vars
  removed, Dockerfile.admin `npm ci` → `npm install` (no lockfile),
  dashboard CSS classes btn-primary/btn-secondary/input added to globals.css.
  Backups: docker-compose.yml.bak-20261205, Dockerfile.admin.bak-20261205.
  Services were NOT started (device tools cannot run shell/Terminal) —
  current live state is UNKNOWN until the runbook is executed.

## Still pending (needs Sachin)
1. Real provider API keys (OpenRouter and/or Together) — without one, only
   ollama-proxy models answer. Add to `.env` / `env.dev`.
2. Stripe TEST keys — only if billing is tested; leave empty otherwise.
3. Run the runbook (see the PDF in Abby's workspace:
   quantum-gateway-config/quantum-gateway-config.pdf):
   deps install → docker up → verify /health, /ready, /v1/models → seed dev user.
4. Prove `npm run build` passes for the dashboard (never verified).
5. Decide: keep the admin panel (port 3003) or drop it from compose.
6. `uv lock` was never run (uv.lock is a placeholder comment).

## Do NOT touch (separate systems)
`~/.claude/settings.json`, `~/.codex/config.toml`, `~/.zshrc`, `~/.local/bin`
launchers, or any proxy config (8080/8082/8085/8095/11435/3001). The gateway
is a separate system from the local Claude/Codex proxy stack.
