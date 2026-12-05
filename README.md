# Quantum Gateway

**OpenAI-compatible multi-provider AI inference gateway**

An independent, self-hostable alternative to proprietary AI API platforms. Built with a provider-agnostic architecture supporting self-hosted models (vLLM, SGLang) and external providers (OpenRouter, Together.ai, Fireworks, official APIs).

## Features

- **Multi-Provider**: vLLM, SGLang, OpenRouter, Together.ai, Fireworks, DeepSeek API, Z.ai API, Ollama
- **OpenAI Compatible**: `/v1/chat/completions`, `/v1/models`, streaming, tools, vision
- **Anthropic Compatible**: `/v1/messages` for Claude Code integration
- **Smart Routing**: Cost, latency, capability, and availability-based routing with automatic fallback
- **Flat-Rate + Usage Billing**: Stripe integration with subscription management
- **Developer Dashboard**: API keys, usage analytics, model playground, billing
- **Self-Hostable**: Docker/Kubernetes deployment with full infrastructure as code
- **Observability**: OpenTelemetry, Prometheus, Grafana, structured logging

## Quick Start

### Local Development

```bash
# Clone and setup
git clone https://github.com/quantum-gateway/quantum-gateway.git
cd quantum-gateway

# Install dependencies
pnpm install --frozen-lockfile
cd apps/gateway && pip install -e .[dev] && cd ../..

# Start infrastructure
docker compose -f infrastructure/docker/docker-compose.yml up -d

# Run migrations
pnpm --filter=database migrate:dev

# Start all services
pnpm dev
```

### Environment Variables

Create `.env.local`:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://quantum:password@localhost:5432/quantum_gateway
REDIS_URL=redis://localhost:6379/0

# Auth
JWT_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----..."
JWT_PUBLIC_KEY="-----BEGIN PUBLIC KEY-----..."

# Stripe
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# External Providers
OPENROUTER_API_KEY=sk-or-...
TOGETHER_API_KEY=sk-tog-...
FIREWORKS_API_KEY=fw-...
DEEPSEEK_API_KEY=sk-ds-...

# Feature Flags
ENABLE_ANTHROPIC_ENDPOINT=true
ENABLE_STREAMING=true
LOG_LEVEL=DEBUG
```

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────────────────┐
│   Client    │────▶│  Quantum Gateway │────▶│      Provider Adapters      │
│  (OpenAI    │     │  (FastAPI/       │     │  ┌─────────────────────┐    │
│   Compatible)│     │   Next.js)       │     │  │ vLLM / SGLang       │    │
└─────────────┘     └────────┬─────────┘     │  │ (Self-hosted)       │    │
                             │               │  └─────────────────────┘    │
                    ┌────────┼────────┐      │  ┌─────────────────────┐    │
                    ▼        ▼        ▼      │  │ Ollama              │    │
            ┌──────────┐ ┌───────┐ ┌───────┐  │  │ (Local/Edge)      │    │
            │  Auth    │ │Billing│ │Router │  │  └─────────────────────┘    │
            │  (JWT/   │ │(Stripe)│ │(Smart)│  │  ┌─────────────────────┐    │
            │   API    │ │       │ │       │  │  │ OpenRouter          │    │
            │   Keys)  │ │       │ │       │  │  │ (Aggregator)        │    │
            └──────────┘ └───────┘ └───────┘  │  └─────────────────────┘    │
                             │               │  ┌─────────────────────┐    │
                    ┌────────┴────────┐      │  │ Official APIs       │    │
                    ▼                 ▼      │  │ (DeepSeek, Z.ai,    │    │
            ┌──────────┐        ┌──────────┐ │  │  Anthropic, etc.)   │    │
            │ PostgreSQL│        │  Redis   │ │  └─────────────────────┘    │
            │  (Users,  │        │ (Cache,  │ └─────────────────────────────┘
            │ Subscriptions,     │  Rate Limit,            
            │  Keys,    │        │  Sessions,            
            │  Usage)   │        │  Queue)  │
            └──────────┘        └──────────┘
```

## Project Structure

```
quantum-gateway/
├── apps/
│   ├── gateway/           # FastAPI gateway service
│   ├── dashboard/         # Next.js developer dashboard
│   ├── admin/             # Next.js admin panel
│   └── docs/              # Documentation site
├── packages/
│   ├── core/              # Shared types, utilities
│   ├── providers/         # Provider adapters
│   ├── auth/              # Auth library
│   ├── billing/           # Stripe integration
│   ├── database/          # Prisma/SQLAlchemy schema
│   └── observability/     # Logging, metrics, tracing
├── infrastructure/
│   ├── docker/            # Dockerfiles
│   ├── kubernetes/        # K8s manifests
│   ├── helm/              # Helm charts
│   └── terraform/         # Cloud infrastructure
└── tests/
    ├── unit/
    ├── integration/
    └── load/
```

## Supported Models

| Model | Provider | Context | License |
|-------|----------|---------|---------|
| GLM-4-Flash | Self-hosted (vLLM) | 262K | Z.ai Open |
| DeepSeek V4.1 Flash | Self-hosted (SGLang) | 262K | MIT |
| Qwen 2.5 72B | Self-hosted (vLLM) | 128K | Apache 2.0 |
| Qwen 2.5 Coder 32B | Self-hosted (vLLM) | 128K | Apache 2.0 |
| Llama 3.1 70B/405B | Self-hosted (vLLM/SGLang) | 128K | Meta |
| Nemotron 3 Ultra | Self-hosted (vLLM) | 128K | NVIDIA |
| 300+ models | OpenRouter | Varies | Various |
| 100+ models | Together.ai | Varies | Various |

## API Endpoints

### Chat Completions (OpenAI Compatible)
```
POST /v1/chat/completions
```

### Models
```
GET /v1/models
```

### Anthropic Compatible (Claude Code)
```
POST /v1/messages
```

### Health
```
GET /health
GET /ready
```

### Metrics
```
GET /metrics
```

## Deployment

### Kubernetes (Helm)

```bash
helm repo add quantum-gateway https://charts.quantum-gateway.io
helm install quantum-gateway quantum-gateway/quantum-gateway \
  --namespace quantum-gateway \
  --create-namespace \
  -f values-production.yaml
```

### Docker Compose (Production)

```bash
docker compose -f infrastructure/docker/docker-compose.prod.yml up -d
```

## Configuration

### Provider Configuration

```yaml
providers:
  vllm:
    glm:
      enabled: true
      model: "Zai/GLM-4-Flash"
      replicaCount: 2
      resources:
        limits:
          nvidia.com/gpu: 2
          memory: "80Gi"
    qwen:
      enabled: true
      model: "Qwen/Qwen2.5-72B-Instruct"
  
  openrouter:
    enabled: true
  
  together:
    enabled: true
```

## Development

### Running Tests

```bash
# Unit tests
pytest tests/unit --cov=packages --cov-fail-under=80

# Integration tests
pytest tests/integration

# Load tests
k6 run tests/load/chat_completion.js

# Contract tests
schemathesis run --checks=all https://api.staging.quantum-gateway.io/v1/openapi.json
```

### Code Quality

```bash
# Lint
ruff check .

# Format
ruff format .

# Type check
mypy packages/
```

## Security

- JWT (RS256) + API Keys (Argon2id)
- Rate limiting (per key, per org, global)
- Input validation (Pydantic v2)
- Security headers (CSP, HSTS, etc.)
- mTLS between services
- Regular dependency scanning
- Container image signing

## License

Apache License 2.0 - see [LICENSE](LICENSE) for details.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Support

- Documentation: https://docs.quantum-gateway.io
- Discord: https://discord.gg/quantum-gateway
- Email: support@quantum-gateway.io
