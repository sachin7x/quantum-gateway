# Quantum Gateway - Deployment Guide

## Quick Start (Docker Compose)

```bash
# Clone repo
git clone https://github.com/sachin7x/quantum-gateway
cd quantum-gateway/infrastructure/docker

# Copy and edit environment
cp .env.example .env
# Edit .env with your API keys:
# - OPENROUTER_API_KEY
# - TOGETHER_API_KEY
# - STRIPE_SECRET_KEY (test mode)
# - POSTGRES_PASSWORD

# Start stack
docker compose up -d

# Verify
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

## CLI Wrapper (qg)

```bash
# Install from source
pip install -e .

# Or run directly
python scripts/qg doctor

# Configure
qg configure --base-url http://localhost:8000 --api-key qg_live_xxx

# Use
qg health
qg ready
qg models
qg chat --model gemini/gemini-2.5-flash --message "Hello"
qg metrics
qg up    # Start docker stack
qg down  # Stop docker stack
qg logs  # Follow gateway logs
```

---

## Cloud Deployment Options

### 1. Railway (Easiest Docker Deploy)

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login and link
railway login
railway link

# Deploy
railway up

# Set environment variables in Railway dashboard
# Or via CLI:
railway variables set OPENROUTER_API_KEY=sk-or-xxx
railway variables set TOGETHER_API_KEY=sk-xxx
railway variables set STRIPE_SECRET_KEY=sk_test_xxx
railway variables set POSTGRES_PASSWORD=secure_password
```

### 2. Fly.io (Global Edge)

```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Launch (creates fly.toml)
fly launch --dockerfile infrastructure/docker/Dockerfile.gateway

# Set secrets
fly secrets set OPENROUTER_API_KEY=sk-or-xxx
fly secrets set TOGETHER_API_KEY=sk-xxx
fly secrets set STRIPE_SECRET_KEY=sk_test_xxx
fly secrets set DATABASE_URL=postgresql://...
fly secrets set REDIS_URL=redis://...

# Deploy
fly deploy

# Scale
fly scale count 2 --region iad,lax
```

### 3. Render (Docker + Managed DB)

1. Create PostgreSQL and Redis in Render dashboard
2. Create Web Service → Docker
3. Set build context to repo root, Dockerfile: `infrastructure/docker/Dockerfile.gateway`
4. Add environment variables
5. Deploy

### 4. Google Cloud Run (Serverless Containers)

```bash
# Build and push
gcloud builds submit --tag gcr.io/PROJECT_ID/quantum-gateway \
  --dockerfile infrastructure/docker/Dockerfile.gateway .

# Deploy
gcloud run deploy quantum-gateway \
  --image gcr.io/PROJECT_ID/quantum-gateway \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars OPENROUTER_API_KEY=xxx,TOGETHER_API_KEY=xxx,STRIPE_SECRET_KEY=xxx \
  --set-cloudsql-instances PROJECT_ID:REGION:INSTANCE \
  --memory 2Gi --cpu 2
```

### 5. AWS ECS/Fargate (Production)

```bash
# Use AWS Copilot or CDK
# See infrastructure/terraform/ for IaC templates

# Quick: ECS CLI
ecs-cli configure --project quantum-gateway --region us-east-1
ecs-cli up --keypair your-key --capability-iam --size 2 --instance-type t3.medium
ecs-cli compose --file infrastructure/docker/docker-compose.yml service up
```

### 6. DigitalOcean App Platform

```yaml
# .do/app.yaml
name: quantum-gateway
services:
- name: gateway
  dockerfile_path: infrastructure/docker/Dockerfile.gateway
  source_dir: /
  github:
    repo: sachin7x/quantum-gateway
    branch: main
  environment_slug: docker
  instance_count: 1
  instance_size_slug: basic-xxs
  envs:
  - key: OPENROUTER_API_KEY
    value: ${OPENROUTER_API_KEY}
    type: SECRET
  - key: TOGETHER_API_KEY
    value: ${TOGETHER_API_KEY}
    type: SECRET
  - key: DATABASE_URL
    value: ${db.DATABASE_URL}
  - key: REDIS_URL
    value: ${redis.REDIS_URL}
databases:
- name: db
  engine: PG
  version: "16"
- name: redis
  engine: REDIS
  version: "7"
```

---

## Self-Hosted VPS (Docker Compose)

```bash
# On your VPS (Ubuntu 22.04+)
sudo apt update && sudo apt install -y docker.io docker-compose-plugin git

# Clone and deploy
git clone https://github.com/sachin7x/quantum-gateway
cd quantum-gateway/infrastructure/docker
cp .env.example .env
# Edit .env with production values
docker compose up -d

# Add reverse proxy (nginx/Caddy)
# See infrastructure/docker/Caddyfile.example
```

---

## Required Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENROUTER_API_KEY` | Yes | OpenRouter API key |
| `TOGETHER_API_KEY` | Yes | Together.ai API key |
| `STRIPE_SECRET_KEY` | Yes | Stripe test secret key |
| `STRIPE_PUBLISHABLE_KEY` | Yes | Stripe test publishable key |
| `STRIPE_WEBHOOK_SECRET` | For webhooks | `stripe listen` secret |
| `POSTGRES_PASSWORD` | Yes | PostgreSQL password |
| `DATABASE_URL` | Auto | `postgresql+asyncpg://quantum:PASS@host:5432/quantum_gateway` |
| `REDIS_URL` | Auto | `redis://host:6379/0` |
| `JWT_PRIVATE_KEY` | Yes | RSA private key (file) |
| `JWT_PUBLIC_KEY` | Yes | RSA public key (file) |
| `QG_PROXY_URL` | No | Local ollama-proxy URL |
| `HF_TOKEN` | For GPU models | HuggingFace token for vLLM/SGLang |

---

## Generate JWT Keys

```bash
mkdir -p infrastructure/docker/secrets
openssl genrsa -out infrastructure/docker/secrets/jwt_private_key.pem 2048
openssl rsa -in infrastructure/docker/secrets/jwt_private_key.pem -pubout -out infrastructure/docker/secrets/jwt_public_key.pem
chmod 600 infrastructure/docker/secrets/jwt_private_key.pem
```

---

## Stripe Webhook Setup

```bash
# Local development
stripe listen --forward-to localhost:8000/webhooks/stripe

# Production - add webhook endpoint in Stripe dashboard:
# URL: https://your-domain.com/webhooks/stripe
# Events: invoice.paid, subscription.created, subscription.updated, subscription.deleted
```

---

## Monitoring Stack

```bash
# Start full stack with monitoring
docker compose -f infrastructure/docker/docker-compose.yml up -d

# Access:
# Grafana: http://localhost:3002 (admin / GRAFANA_PASSWORD)
# Prometheus: http://localhost:9090
# Loki: http://localhost:3100
```

---

## Production Checklist

- [ ] Use strong `POSTGRES_PASSWORD` and `JWT` keys
- [ ] Set `API_KEY_HMAC_SECRET` to 32+ random bytes
- [ ] Configure `CORS_ALLOWED_ORIGINS` to your domain only
- [ ] Enable `SQL_ECHO=false`
- [ ] Use Stripe live keys (after testing)
- [ ] Set up SSL/TLS (Caddy/Traefik/nginx)
- [ ] Configure backup for PostgreSQL
- [ ] Set up log aggregation (Loki/Grafana)
- [ ] Configure alerts (Grafana/Prometheus)
- [ ] Run `qg doctor` to verify
