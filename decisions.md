# Architectural Decisions Log

This file documents important architectural decisions, bug fixes, and configuration changes made to the nano-agent project.

## 📋 TL;DR - Key Decisions Summary

**Quick Reference**: Major architectural choices and their impact

| Decision | What | Why | Impact |
|----------|------|-----|--------|
| **Database** | PostgreSQL → SQLite | Simplify local dev | Single file, no setup |
| **Architecture** | Two-service design | Separation of concerns | nano-agent + sentinel services |
| **Communication** | HTTP → Direct calls | Same process efficiency | Faster, simpler integration |
| **LLM Client** | Mock → OpenAI v1.0+ | Real AI capabilities | Actual responses, configurable |
| **Fallback System** | Policy + LLM failures | High availability | Graceful degradation |
| **Traceability** | Unique trace IDs | Full audit trail | Request correlation |
| **Security Judges** | 3 pluggable judges | Content safety | PII, Safety, Secrets detection |
| **Evaluation** | Fixed location | CI/CD integration | `eval/reports/latest.json` |

### 🏗️ Final Architecture
```
┌─────────────────┐    ┌─────────────────┐    ┌──────────────┐
│  Nano-Agent     │───▶│  Sentinel       │───▶│ Judge        │
│  Orchestrator   │    │  Service        │    │ Registry     │
└─────────────────┘    └─────────────────┘    └──────────────┘
         │                                             │
         ▼                                             ▼
┌─────────────────┐                          ┌──────────────┐
│  OpenAI LLM     │                          │ • PII Judge  │
│  + Fallback     │                          │ • Safety     │
└─────────────────┘                          │ • Secrets    │
                                              └──────────────┘
```

### 🎯 Core Features Delivered
- ✅ **Dual Fallback**: Policy violations + LLM failures → intelligent responses
- ✅ **Security**: 3 pluggable judges with incident tracking
- ✅ **Performance**: ~5ms policy, ~1300ms LLM, caching
- ✅ **Reliability**: Full traceability, graceful degradation
- ✅ **DevEx**: 5-minute setup, comprehensive testing, fixed eval location

---

## Decision Format
- **Date**: When the decision was made
- **Decision**: What was decided/implemented
- **Context**: Why this decision was necessary
- **Impact**: What this affects in the codebase

---

## 2025-09-30 - Database Migration from PostgreSQL to SQLite

**Decision**: Changed database backend from PostgreSQL to SQLite for local development

**Context**: 
- Needed to simplify local development setup
- Remove dependency on external PostgreSQL server
- Enable quick project setup and testing

**Impact**:
- Modified `backend/settings.py` to use SQLite database configuration
- Database file stored as `db.sqlite3` in project root
- Simplified development workflow - no external database setup required

---

## 2025-09-30 - Two-Service Architecture Design

**Decision**: Implement nano-agent as two independent services with clear boundaries, APIs, storage, and caching behavior

**Context**:
- Need separation of concerns between agent invocation and policy enforcement
- Require independent scaling and deployment of services
- Enable different caching strategies and data persistence patterns
- Ensure stateless design for policy checks while maintaining audit capabilities

**Impact**:

### Service Boundaries
- **nano-agent-service**: Owns Invocations and CachedResponses; orchestrates calls to sentinel-service and LLM client
- **sentinel-service**: Owns Incidents and judge registry; performs policy checks; stateless per request except incident persistence
- No shared databases; HTTP-only communication between services

### API Design
**nano-agent-service:**
- `POST /invoke`
  - Request: `{ prompt: string, policy?: { mode?: "observe" | "advice" | "enforce", judges?: string[] } }`
  - Defaults: mode="observe", judges=["pii","prompt_safety"]
  - Responses:
    - Enforce block: 422 with `{ invocationId, resolution="failure_due_to_enforcement", sentinel: { incidents, summary } }`
    - Success: 200 with `{ invocationId, agentResponse, sentinel: { incidents, summary }, resolution="success" }`
    - Agent failure: 502/503 with `resolution="failure_due_to_agent"`

**sentinel-service:**
- `POST /check`
  - Request: `{ invocationId: string, prompt: string, mode: "observe" | "advice" | "enforce", judges: string[] }`
  - Response: `{ incidents: Incident[], hasBlockingFindings: boolean, summary: { countsByJudge: Record<string, number>, mode: string } }`

### Data Models
- **Invocation**: `{ id, prompt, mode, judges: string[], resolution: "pending" | "success" | "failure_due_to_enforcement" | "failure_due_to_agent", cacheKey, createdAt, updatedAt }`
- **CachedResponse**: `{ cacheKey, agentResponse, sentinelSummary, resolution, createdAt }`
- **Incident**: `{ id, invocationId, judge: "pii" | "prompt_safety" | string, type: string, details: string, createdAt }`

### Caching Strategy
- Cache key: `hash(prompt + mode + sorted(judges))`
- Cache hits allowed only if previous resolution != "failure_due_to_agent"
- Cache successful agent responses with sentinel summaries
- Skip Sentinel and LLM calls on valid cache hits

### Policy Handling
- Policy provided at request level; only mode and judges stored with Invocation
- Mode behaviors:
  - **observe**: Never blocks; returns incidents for auditing
  - **advice**: Never blocks; returns incidents in response
  - **enforce**: Blocks if incidents present; returns 422 without calling LLM

### Judge Execution
- Registry-based judge selection by name
- Built-in judges:
  - **pii**: Regex for SSN/email detection
  - **prompt_safety**: Keyword matching for injection indicators
- Extensible registry for new judges without API changes

### Persistence & Audit
- nano-agent-service: Persists Invocations and CachedResponses
- sentinel-service: Persists Incidents linked to invocationId
- Idempotency via invocation creation at request start

### Error Handling
- Enforcement failures: 422 Unprocessable Entity with incident details
- Agent failures: 502/503 with resolution="failure_due_to_agent" (not cached)
- Validation errors: 400 with schema validation messages

---

## 2025-09-30 - Two-Service Architecture Implementation

**Decision**: Implemented the two-service architecture as designed with Django apps and HTTP API endpoints

**Context**:
- Convert the architectural design into working Django code
- Create separate Django apps for nano-agent-service and sentinel-service
- Implement all domain models, services, and API endpoints
- Set up proper database models and migrations

**Impact**:

### Implementation Structure
- **nano_agent_service/**: Django app implementing the agent orchestration service
  - `domains.py`: Pydantic models for request/response handling
  - `models.py`: Django models for Invocation and CachedResponse
  - `service.py`: Business logic for invocations and caching
  - `orchestrator.py`: Main orchestration logic with HTTP clients
  - `views.py`: Django REST API endpoint for POST /invoke
  - `urls.py`: URL routing configuration

- **sentinel_service/**: Django app implementing the policy enforcement service
  - `domains.py`: Pydantic models for policy checking
  - `models.py`: Django model for Incident storage
  - `judges.py`: Judge registry with built-in PII and prompt safety judges
  - `service.py`: Policy checking business logic
  - `views.py`: Django REST API endpoint for POST /check
  - `urls.py`: URL routing configuration

### API Endpoints
- `POST /api/invoke`: Nano-agent service endpoint (port 8000)
- `POST /sentinel/check`: Sentinel service endpoint (port 8000, separate in production)

### Database Schema
- **nano_agent_invocations**: Stores invocation records with prompt, policy, and resolution
- **nano_agent_cached_responses**: Stores cached agent responses with sentinel summaries
- **sentinel_incidents**: Stores policy violation incidents linked to invocations

### Built-in Judges
- **PIIJudge**: Detects SSN patterns (###-##-####) and email addresses
- **PromptSafetyJudge**: Detects prompt injection keywords like "ignore previous instructions"

### Key Features Implemented
- Hash-based response caching with failure-aware invalidation
- Registry-based judge system for extensible policy enforcement
- Complete request lifecycle tracking with audit trail
- Protocol-based service interfaces following dependency inversion
- Proper error handling with appropriate HTTP status codes
- Domain-driven design with clear separation of concerns

### Migration Status
- Created and applied migrations for both services
- Database tables created successfully
- Development server running without errors

---

## 2025-09-30 - Service Communication Architecture Fix

**Decision**: Changed sentinel service from HTTP client to direct method calls within same bounded context

**Context**:
- Initial implementation treated sentinel service as external HTTP service
- Realized both services are bounded contexts within the same application
- HTTP calls between services in same process are unnecessary overhead
- Violates architectural principle of treating services as bounded contexts, not separate deployments

**Impact**:

### Communication Pattern Change
- **Before**: NanoAgentOrchestrator → HTTP request → SentinelClient → POST /sentinel/check
- **After**: NanoAgentOrchestrator → Direct method call → SentinelService.check_policy()

### Code Changes
- Removed `SentinelClient` HTTP client class
- Removed `requests` dependency from orchestrator
- Updated `NanoAgentOrchestrator` to inject `ISentinelService` protocol instead of HTTP client
- Changed method calls from HTTP requests to direct domain object exchanges
- Eliminated duplicate domain classes between services by importing from sentinel_service

### Architectural Benefits
- **Performance**: No HTTP serialization/deserialization overhead
- **Type Safety**: Direct domain object exchange with compile-time validation
- **Simplicity**: Fewer network-related error cases to handle
- **Consistency**: Aligns with bounded context architecture pattern
- **Testability**: Easier to mock and unit test service interactions

### Service Boundaries Maintained
- Services still maintain clear ownership of their data models
- Domain-driven design principles preserved
- Dependency inversion maintained through protocol interfaces
- Each service can still be extracted to separate deployment later if needed

### Domain Object Reuse
- Removed duplicate `IncidentDomain` and `SentinelSummaryDomain` from nano_agent_service
- Import sentinel service domains directly to avoid type conflicts
- Maintains single source of truth for domain definitions

---

## 2025-09-30 - OpenAI Integration and LLM Client Implementation

**Decision**: Updated OpenAI service to use latest client (v1.0+) and integrated it as the LLM client in nano-agent orchestrator

**Context**:
- Need real LLM capabilities instead of mock responses
- Existing OpenAI service needed updates for latest client API
- Mock LLM client was placeholder for development
- OpenAI service in common integrations follows architectural patterns

**Impact**:

### OpenAI Service Updates
- **Client Upgrade**: Updated to OpenAI Python client v1.0+ with modern async/sync patterns
- **Enhanced Interface**: Added `generate_response()` method compatible with `ILLMClient` protocol
- **Configuration**: Added OpenAI settings to Django configuration (API key, base URL, model)
- **Error Handling**: Comprehensive error handling with proper exception propagation
- **Type Safety**: Full typing support with OpenAI's typed response objects

### New Features Added
- **Advanced Generation**: Support for temperature, max_tokens, and system messages
- **Bulk Operations**: `bulk_generate_responses()` for multiple prompts
- **Direct Chat API**: `chat_completion()` method for advanced usage
- **Legacy Compatibility**: Maintained existing `say_to_chat_gpt()` methods

### Configuration Settings
```python
OPENAI_API_KEY = config("OPENAI_API_KEY", default="")
OPENAI_BASE_URL = config("OPENAI_BASE_URL", default="https://api.openai.com/v1") 
OPENAI_MODEL = config("OPENAI_MODEL", default="gpt-3.5-turbo")
```

### Integration with Nano Agent
- **Replaced Mock Client**: `NanoAgentOrchestrator.factory()` now uses `OpenAIService.factory()` 
- **Protocol Compliance**: OpenAI service implements `ILLMClient` protocol via `generate_response()` method
- **Dependency Injection**: Maintains clean architecture with protocol-based interfaces
- **Error Propagation**: OpenAI errors properly converted to agent failure responses

### Dependencies Added
- Added `openai>=1.0.0` to `requirements.txt`
- Installed OpenAI package in virtual environment

### Service Architecture Maintained
- OpenAI service remains in `backend.common.integrations.openai`
- Follows common service patterns with factory method and dependency injection
- No direct coupling - nano agent depends on `ILLMClient` protocol, not concrete OpenAI implementation
- Can be easily swapped for other LLM providers by implementing the same protocol

### Real LLM Capabilities
- System now generates actual AI responses instead of mock text
- Supports configurable model selection (GPT-3.5, GPT-4, etc.)
- Temperature control for response creativity
- Token limits for response length control
- System message support for context setting

---
