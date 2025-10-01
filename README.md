# Nano-Agent Service

A secure AI agent service with policy enforcement, incident detection, and intelligent fallback capabilities.

## ⚡ Quick Start (≤5 minutes)

### Prerequisites
- **Python 3.8+**: [Download Python](https://www.python.org/downloads/)
- **Git**: [Download Git](https://git-scm.com/downloads)  
- **OpenAI API Key**: [Get API Key](https://platform.openai.com/api-keys) (optional for testing)

### 1. Setup Environment
```bash
# Clone the repository
git clone <repo-url>
cd nano-agent

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install all dependencies
pip install -r requirements.txt
```

### 2. Set Environment Variables
```bash
export OPENAI_API_KEY="your-api-key-here"
```

### 3. Initialize Database
```bash
python manage.py migrate
# Creates db.sqlite3 and sets up tables for:
# - nano_agent_service: Invocations, CachedResponses  
# - sentinel_service: Incidents
# - Django built-ins: auth, sessions, etc.
```

### 4. Verify Setup (Optional)
```bash
python quick_check.py
```

### 5. Start Service
```bash
python manage.py runserver 127.0.0.1:8000
```

### 6. Run Demo
```bash
# In another terminal
python demo.py
```

### 7. Run Full Evaluation
```bash
python eval_harness.py
# Results saved to: eval/reports/latest.json
# Includes Nano ID-style attestation with evidence hash
```

## 🏗️ Architecture

### Two-Service Design

![Nano-Agent Architecture](nano-agent.drawio.svg)

The architecture diagram above shows the complete request flow through our two-service system:

### Core Components
- **Nano-Agent Service**: Request orchestration, caching, LLM integration
- **Sentinel Service**: Policy enforcement with pluggable judge system
- **Fallback System**: Graceful degradation when primary LLM fails
- **Traceability**: Full audit trail with unique trace IDs

### Policy Modes
- **`observe`**: Log incidents, proceed normally
- **`advice`**: Include warnings in response metadata  
- **`enforce`**: Block violations with fallback responses

### Security Judges
- **`pii`**: Detects emails, SSNs, personal information
- **`prompt_safety`**: Detects injection attempts, unsafe prompts
- **`secrets`**: Detects password, token, credential references

## 🔧 API Usage

### Basic Request
```bash
curl -X POST http://127.0.0.1:8000/invoke \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "What is machine learning?",
    "policy": {
      "mode": "observe",
      "judges": ["pii", "prompt_safety", "secrets"]
    }
  }'
```

### Response Structure
```json
{
  "invocationId": "abc123xyz789",
  "agentResponse": "[FALLBACK] I can help with that...",
  "sentinel": {
    "incidents": [],
    "summary": {
      "countsByJudge": {"pii": 0, "prompt_safety": 0, "secrets": 0},
      "mode": "observe"
    }
  },
  "resolution": "success"
}
```

##  API Documentation

Full OpenAPI specification: [`openapi.yaml`](./openapi.yaml)

**Interactive docs** (when service is running):
- Swagger UI: http://127.0.0.1:8000/swagger/
- ReDoc: http://127.0.0.1:8000/redoc/

## 🧪 Testing & Evaluation

### Available Test Scripts
```bash
# Quick demo (5 scenarios)
python demo.py

# Comprehensive evaluation harness (saves to eval/reports/latest.json)
python eval_harness.py

# Fallback system testing
python test_fallback.py

# Secrets judge testing
python test_secrets_judge.py

# Traceability demonstration
python test_traceability.py
```

### Evaluation Reports
The evaluation system generates comprehensive reports with Nano ID-style attestation:

```json
{
  "summary": {
    "total_tests": 6,
    "passed_tests": 5,
    "pass_rate": 0.833,
    "incident_detection_rate": 0.75
  },
  "attestation": {
    "attestation_id": "nEpM7xK9qL3rT2wY",
    "timestamp": "2025-09-30T20:01:13.123456+00:00",
    "evidence_hash": "a7f2c9d4e1b8f3a6",
    "signature": "nano-eval-nEpM7xK9qL3rT2wY-a7f2c9d4",
    "certification": {
      "system_operational": true,
      "security_functional": true,
      "overall_status": "PASS"
    }
  }
}
```

Reports are always saved to `eval/reports/latest.json` (overrides previous runs).

### Sample Test Output
```
🔍 Trace ID: abc123xyz789
🛡️  Policy Mode: enforce
🚨 Incidents: 2 (pii: email_detected, secrets: password_detected)
🔄 Vendor Status: fallback
⏱️  Latency: 5ms
💬 Response: [FALLBACK] I'm unable to process this request...
```

## 🔍 Monitoring & Traceability

Every request generates comprehensive logs:
```
[2025-09-30 14:30:15] INFO REQUEST_START trace_id=abc123 mode=enforce judges=pii,secrets
[2025-09-30 14:30:15] INFO SENTINEL_ANALYSIS trace_id=abc123 incident_count=2 has_blocking_findings=true
[2025-09-30 14:30:15] INFO POLICY_ENFORCEMENT trace_id=abc123 action=fallback_attempt reason=policy_block
[2025-09-30 14:30:15] INFO REQUEST_COMPLETE trace_id=abc123 resolution=success vendor_status=fallback latency_ms=5
```

## 🚀 Key Features

- ✅ **Dual Fallback System**: Policy violations + LLM failures → safe responses
- ✅ **Pluggable Judges**: Easy to add new security rules
- ✅ **Full Traceability**: Unique trace IDs, comprehensive logging
- ✅ **High Availability**: Graceful degradation with fallback responses
- ✅ **Zero Trust**: All requests validated, nothing bypasses security
- ✅ **Performance**: ~5ms for policy blocks, ~1300ms for LLM calls

## 🔧 Configuration

### Environment Variables
```bash
# Optional - if you want to test with real OpenAI
export OPENAI_API_KEY="your-api-key-here"

# Django settings
export DEBUG=True
export ENVIRONMENT=local
```

### Database (SQLite - no setup needed)
The service uses SQLite by default. Data is stored in `db.sqlite3`.

## 📊 Performance Characteristics

| Scenario | Latency | Status | Response Type |
|----------|---------|--------|---------------|
| Policy Block | ~5ms | 200 | Fallback |
| Clean Prompt (LLM unavailable) | ~1300ms | 200 | Fallback |
| Clean Prompt (LLM available) | ~2000ms | 200 | Primary |
| Cache Hit | ~1ms | 200 | Cached |

## 🛠️ Troubleshooting

### Git not found
```bash
# Install Git from https://git-scm.com/downloads
# Verify installation
git --version
```

### Python not found
```bash
# Install Python 3.8+ from https://www.python.org/downloads/
# Verify installation
python --version  # Should show 3.8+
python3 --version  # On some systems, use python3
```

### Pip issues
```bash
# If pip is not found, ensure Python includes pip
python -m ensurepip --upgrade

# Update pip to latest version  
python -m pip install --upgrade pip
```

### Dependencies missing
```bash
# Ensure virtual environment is active
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# If virtual environment doesn't exist, create it
python -m venv .venv
source .venv/bin/activate

# Install all dependencies
pip install -r requirements.txt

# Run setup validation
python quick_check.py
```

### OpenAI API issues
```bash
# Ensure API key is set
echo $OPENAI_API_KEY

# Test API connectivity
python -c "from openai import OpenAI; print('OpenAI client can be imported')"
```

### Database issues
```bash
# Reset database if needed
rm db.sqlite3
python manage.py migrate
```

### Service won't start
```bash
# Check if port 8000 is in use
lsof -i :8000

# Use different port
python manage.py runserver 127.0.0.1:8001
```

### Tests failing
```bash
# Ensure service is running
curl http://127.0.0.1:8000/invoke

# Check logs for details
python manage.py runserver --verbosity=2
```

### No OpenAI responses
This is expected! The fallback system handles this gracefully. To test with real OpenAI:
```bash
export OPENAI_API_KEY="your-key"
# Restart service
```

---

**Ready in ≤5 minutes!** 🚀 Run `python demo.py` to see it in action.