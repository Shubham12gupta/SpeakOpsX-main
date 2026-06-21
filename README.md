# 🎙️ SpeakOpsX

> **Talk to your infrastructure. It listens.**

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-5.0.0-7c4dff.svg)](https://github.com/shubham12gupta/SpeakOpsX)
[![Open Source](https://img.shields.io/badge/Open%20Source-❤️-red.svg)](https://github.com/shubham12gupta/SpeakOpsX)
[![Website](https://img.shields.io/badge/Website-speakopsx.online-0aff8a.svg)](https://www.speakopsx.online)

SpeakOpsX is an open-source, voice-driven DevOps orchestration layer that attaches to any CI/CD pipeline — without rewrites, without migrations. Define your infrastructure commands once in YAML. Execute them with your voice.

🌐 **Website** → [www.speakopsx.online](https://www.speakopsx.online)
📦 **GitHub** → [github.com/shubham12gupta/SpeakOpsX](https://github.com/shubham12gupta/SpeakOpsX)
📖 **API Docs** → `http://localhost:8000/docs`

```bash
$ speakopsx listen

🎙️  Listening...
👤  Voice authenticated — Shubham (0.94 match)
🧠  Intent: scale payment-service to 5 replicas
⚠️   Production environment detected — confirm?
✅  Confirmed — scaling payment-service to 5 replicas
🟢  Done — payment-service scaled successfully
```

---

## The Problem

Every DevOps engineer knows this moment.

It's 3am. Production is down. You're half asleep, trying to remember the exact `kubectl` command, typing it wrong twice, making things worse.

The tools we have today either:
- **Just alert you** — PagerDuty wakes you up but you still have to do everything manually
- **Only work in Slack** — Botkube shows you what's happening but won't act
- **Require a browser** — Rundeck needs you to find the right button while your hands are shaking

**Nobody built the action layer. SpeakOpsX did.**

---

## How It Works

```
Your Voice
    ↓
Whisper STT       —  locally, securely, offline
    ↓
Intent Engine     —  LLM understands what you mean
    ↓
Security Gate     —  7-layer zero trust check
    ↓
Connectors        —  Kubernetes, Jenkins, ArgoCD, Grafana
    ↓
Voice Response    —  tells you what happened
    ↓
Audit Log         —  everything recorded
```

No pipeline rewrites. No new infrastructure. Just attach and talk.

---

## Core Features

### 🎙️ Voice Orchestration
```
"Scale up the payment service"         →  kubectl scale
"Deploy main branch to staging"        →  Jenkins pipeline trigger
"What's broken right now"              →  auto incident diagnosis
"Show me the monitoring dashboard"     →  Grafana opens
"Rollback the last deployment"         →  ArgoCD rollback
"Check pipeline status"                →  Jenkins job status
"Show out of sync apps"                →  ArgoCD diff
```

### 📄 Config-Driven Everything
One YAML file. Engineer defines it once. SpeakOpsX handles the rest.

### 🔐 Voice Biometric Authentication
Your voice is your password. No third-party services. Fully local.
```
Enrollment  →  speak 3 phrases, voice profile stored encrypted locally
Every use   →  voice verified before any command executes
Production  →  strictest threshold (0.92) — no exceptions
```

### 🛡️ 7-Layer Security Gate
```
Layer 1  →  Voice Biometric     who is speaking
Layer 2  →  RBAC                what they can do
Layer 3  →  Environment Check   where they can do it
Layer 4  →  Confirmation Gate   double check on production
Layer 5  →  Blast Radius        block dangerous commands
Layer 6  →  Policy Check        forbidden operations
Layer 7  →  Audit Trail         everything recorded
```

### 🔌 Universal Connectors
```
Kubernetes   →  scale, logs, status, rollback, helm, resource usage
Jenkins      →  trigger, status, cancel, logs, deploy
ArgoCD       →  sync, rollback, health, diff, out-of-sync
Grafana      →  dashboards, metrics, alerts
Datadog      →  monitors, metrics, mute/unmute       [Plugin V5]
Slack        →  notifications, incident alerts        [Plugin V5]
PagerDuty    →  incidents, on-call, acknowledge       [Plugin V5]
New Relic    →  alerts, deployments, APM              [Plugin V5]
```

### 🚨 Incident Response Mode — V4
```
"what is broken" →
  ✗ 2 pods in CrashLoopBackOff
  ✗ 1 pod OOMKilled
  → Suggested: rollback payment-service
  → Suggested: increase memory limits
```

### 🌐 Cloud Platform — V5
```
SSO            →  GitHub + Google OAuth2
Teams          →  multi-member with roles (owner/admin/member/viewer)
Billing        →  Free / Pro / Enterprise plans
Analytics      →  usage trends, top operations, risk distribution
Auto-Responder →  dry-run remediation rules
Web Dashboard  →  full cloud UI with sidebar navigation
```

---

## Versions

```
V1  ✅  Voice + Kubernetes + YAML config + CLI + 7-layer Security
V2  ✅  Jenkins + ArgoCD + Grafana + RBAC + Audit Logs
V3  ✅  FastAPI REST API + Web Terminal UI + Docker + Nginx
V4  ✅  Incident Engine + K8s Watcher + Plugin System + WebSocket
V5  ✅  SSO + Teams + Billing + Analytics + Cloud Dashboard
```

---

## Quick Start

```bash
# Clone
git clone https://github.com/shubham12gupta/SpeakOpsX.git
cd SpeakOpsX

# Install
pip install -r requirements.txt

# Setup environment
cp .env.example .env
# Edit .env with your values

# Validate config
speakopsx validate

# Start API server
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000

# Or start CLI voice mode
speakopsx listen
```

---

## CLI Commands

```bash
speakopsx listen              # voice mode — primary interface
speakopsx run "command"       # text mode — same engine
speakopsx validate            # validate voice.config.yaml
speakopsx dry-run "command"   # preview without executing
speakopsx audit               # view command history
speakopsx status              # cluster + connector health
speakopsx enroll              # voice profile setup
speakopsx env use staging     # switch active environment
speakopsx init                # create voice.config.yaml template
```

---

## REST API

```bash
# Execute command
POST   /api/execute
POST   /api/dry-run

# Status
GET    /api/status
GET    /api/pods
GET    /api/connectors

# Incident — V4
GET    /api/incident/diagnose
GET    /api/incident/alerts
POST   /api/incident/resolve/{id}

# Watch — V4
GET    /api/watch/status
WS     /api/watch/stream

# Plugins — V4
GET    /api/plugins
POST   /api/plugins/{name}/execute

# Auth — V5
POST   /api/auth/register
POST   /api/auth/login
GET    /api/auth/me
GET    /api/auth/github
GET    /api/auth/google

# Teams — V5
POST   /api/teams
GET    /api/teams
POST   /api/teams/{id}/members

# Billing — V5
GET    /api/billing/plans
GET    /api/billing/{team_id}/usage

# Analytics — V5
GET    /api/analytics/dashboard
GET    /api/analytics/trends

# Audit
GET    /api/audit
GET    /api/audit/stats

# Config
GET    /api/config/validate
GET    /api/config/intents
```

**API Docs** → `http://localhost:8000/docs`

---

## Web UI

```
Terminal UI    →  http://localhost:8000/ui
Dashboard      →  http://localhost:8000/ui/dashboard.html
Login          →  http://localhost:8000/ui/login.html
API Docs       →  http://localhost:8000/docs
```

---

## Configuration

```yaml
# voice.config.yaml

meta:
  project_name: my-app
  version: "1.0"

environments:
  staging:
    namespace: staging
    auto_confirm: true
  production:
    namespace: production
    auto_confirm: false
    restrictions:
      - no_delete
      - no_scale_down

connectors:
  kubernetes:
    url: ${KUBE_API_URL}
    api_key: ${KUBE_API_KEY}
  jenkins:
    url: ${JENKINS_URL}
    username: ${JENKINS_USER}
    api_key: ${JENKINS_TOKEN}
  argocd:
    url: ${ARGOCD_URL}
    api_key: ${ARGOCD_TOKEN}
  grafana:
    url: ${GRAFANA_URL}
    api_key: ${GRAFANA_TOKEN}

security:
  voice_auth:
    enabled: true
    enrollment_samples: 3
    similarity_threshold: 0.85
    per_environment:
      production:
        threshold: 0.92

rbac:
  roles:
    junior_engineer:
      allowed: [get_pods, fetch_logs, get_pipeline_status]
    senior_engineer:
      allowed: [get_pods, scale, rollback, trigger_build, trigger_deploy]
      confirm_always: [rollback, trigger_deploy]
    admin:
      allowed: ["*"]
```

---

## Environment Variables

```bash
# Core
SPEAKOPSX_API_KEY=your-api-key
SPEAKOPSX_SECRET_KEY=your-secret-key
SPEAKOPSX_URL=http://localhost:8000

# Kubernetes
KUBE_API_KEY=your-kube-token

# Jenkins
JENKINS_URL=http://localhost:8080
JENKINS_USER=admin
JENKINS_TOKEN=your-token

# ArgoCD
ARGOCD_URL=https://argocd.internal
ARGOCD_TOKEN=your-token

# Grafana
GRAFANA_URL=http://localhost:3000
GRAFANA_TOKEN=your-token

# SSO — V5
GITHUB_CLIENT_ID=your-id
GITHUB_CLIENT_SECRET=your-secret
GOOGLE_CLIENT_ID=your-id
GOOGLE_CLIENT_SECRET=your-secret

# Plugins — V5
DATADOG_API_KEY=your-key
SLACK_WEBHOOK_URL=your-webhook
PAGERDUTY_TOKEN=your-token
NEWRELIC_API_KEY=your-key
```

---

## Docker

```bash
# Full stack
docker-compose up --build

# API only
docker build -t speakopsx .
docker run -p 8000:8000 --env-file .env speakopsx
```

---

## Project Structure

```
SpeakOpsX/
├── speakops/               # V1+V2 Core
│   ├── config/             schema + validation
│   ├── engine/             intent parsing + STT
│   ├── connectors/         kubernetes, jenkins, argocd, grafana
│   ├── security/           7-layer gate + RBAC
│   ├── audit/              JSONL audit logger
│   └── cli/                Click+Rich terminal interface
│
├── api/                    # V3 REST API
│   ├── routes/             execute, status, audit, config
│   ├── models/             request + response models
│   └── middleware/         API key auth
│
├── incident/               # V4 Incident Engine
│   ├── engine.py           auto-diagnosis
│   ├── watcher.py          background K8s monitor
│   └── responder.py        auto-remediation
│
├── watch/                  # V4 Real-time
│   └── monitor.py          WebSocket stream
│
├── plugins/                # V4 Plugin System
│   ├── base.py             plugin base class
│   ├── registry.py         auto-discovery
│   ├── datadog.py          Datadog integration
│   ├── slack.py            Slack notifications
│   ├── pagerduty.py        PagerDuty incidents
│   └── newrelic.py         New Relic APM
│
├── cloud/                  # V5 Cloud Platform
│   ├── auth/               JWT + SSO + permissions
│   ├── teams/              team management + invites
│   ├── billing/            plans + usage tracking
│   └── dashboard/          analytics engine
│
├── web/                    # Web UI
│   ├── index.html          V3 terminal UI
│   ├── login.html          V5 login + SSO
│   └── dashboard.html      V5 cloud dashboard
│
├── voice.config.yaml       main config
├── .env.example            environment template
├── Dockerfile
├── docker-compose.yml
├── nginx.conf
├── requirements.txt
└── pyproject.toml
```

---

## Tech Stack

```
Speech-to-Text    →  faster-whisper (local, offline, CPU)
Intent Engine     →  Regex + Claude API LLM fallback
Voice Auth        →  MFCC-based speaker verification (local)
K8s Client        →  Official Kubernetes Python SDK
API Framework     →  FastAPI + Uvicorn
CLI               →  Click + Rich
Config            →  PyYAML + Pydantic V2
Auth              →  JWT + GitHub/Google OAuth2
Containerization  →  Docker + docker-compose
Reverse Proxy     →  Nginx
```

---

## Comparison

| Feature | Botkube | Rundeck | PagerDuty | **SpeakOpsX** |
|---------|---------|---------|-----------|---------------|
| Voice Input | ✗ | ✗ | ✗ | ✅ |
| Multi-Connector | ✗ | ± | ✗ | ✅ |
| Config-Driven | ± | ✗ | ✗ | ✅ |
| Action Execution | ± | ✅ | ✗ | ✅ |
| Voice Biometric | ✗ | ✗ | ✗ | ✅ |
| Incident Mode | ✗ | ✗ | ✗ | ✅ |
| Zero Trust | ✗ | ± | ✗ | ✅ |
| Open Source | ✅ | ✅ | ✗ | ✅ |
| Free | ± | ✅ | ✗ | ✅ |

---

## Security

- **Voice biometric data** never leaves your machine
- **No credentials** in config files — env vars only
- **All audio** processed locally via Whisper — no cloud STT
- **Every command** logged with voice match score and outcome
- **Dangerous operations** require explicit confirmation always
- **Zero trust** architecture — verify everything, trust nothing

Found a security issue? Open a private security advisory on GitHub.

---

## Contributing

SpeakOpsX is actively developed. All contributions welcome.

- 🐛 **Bug?** Open an issue
- 💡 **Idea?** Start a discussion
- 🔌 **New connector?** Extend `plugins/base.py`
- ⭐ **Like it?** Star the repo — it helps a lot

---

## Built By

**Shubham Gupta** — DevOps & Cloud Engineer
B.Tech IT — Madhav Institute of Technology and Science, Gwalior

[![GitHub](https://img.shields.io/badge/GitHub-shubham12gupta-black?logo=github)](https://github.com/shubham12gupta)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-shubham555tech-blue?logo=linkedin)](https://www.linkedin.com/in/shubham555tech)
[![Instagram](https://img.shields.io/badge/Instagram-its1438049-E1306C?logo=instagram)](https://www.instagram.com/its1438049)
[![Portfolio](https://img.shields.io/badge/Portfolio-Visit-green)](https://portfolio-1d6u.vercel.app)
[![Website](https://img.shields.io/badge/SpeakOpsX-speakopsx.online-7c4dff)](https://www.speakopsx.online)

---

## License

MIT License — free forever, open forever.

---

> *"The tools that make us faster shouldn't slow us down to use."*

🌐 [www.speakopsx.online](https://www.speakopsx.online) · ⭐ [Star on GitHub](https://github.com/shubham12gupta/SpeakOpsX)


