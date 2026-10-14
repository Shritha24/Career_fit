# GENESIS STUDENT CAREER INTELLIGENCE PLATFORM
## AI Provider Routing, Multi-Key Policy & Execution Provenance

---

### 1. Default Routing Chain

The Genesis platform implements a resilient multi-key routing and fallback policy:

```mermaid
flowchart TD
    Start[AI Analysis Request] --> TryKey1[Attempt Gemini API Key 1]
    TryKey1 -->|Success| RecordSlot1[Record Telemetry key_slot: GEMINI_KEY_1]
    TryKey1 -->|Transient Error / Rate Limit| RetryKey1[Bounded Retry Slot 1 with Jitter]
    RetryKey1 -->|Success| RecordSlot1
    RetryKey1 -->|Fails / Quota Exceeded| TryKey2[Attempt Gemini API Key 2]
    
    TryKey2 -->|Success| RecordSlot2[Record Telemetry key_slot: GEMINI_KEY_2]
    TryKey2 -->|Transient Error| RetryKey2[Bounded Retry Slot 2 with Jitter]
    RetryKey2 -->|Success| RecordSlot2
    RetryKey2 -->|Fails / Quota Exceeded| CheckFallback{AI_FALLBACK_ENABLED?}
    
    CheckFallback -->|True| TryOpenAI[Attempt OpenAI Fallback]
    CheckFallback -->|False| Fail[Raise Structured AI Provider Error]
    
    TryOpenAI -->|Success| RecordOpenAI[Record Telemetry key_slot: OPENAI_FALLBACK]
    TryOpenAI -->|Fails| Fail
    
    RecordSlot1 --> Output[Structured Pydantic Validation & Save]
    RecordSlot2 --> Output
    RecordOpenAI --> Output
```

---

### 2. Environment Variables Configuration

In `.env`:

```dotenv
# Provider Order
AI_PROVIDER=gemini
AI_PROVIDER_ORDER=gemini,openai
AI_FALLBACK_ENABLED=true

# Google Gemini Credentials
GEMINI_API_KEY_1=AIzaSy...Key1
GEMINI_API_KEY_2=AIzaSy...Key2
GEMINI_MODEL=gemini-2.5-flash-lite
GEMINI_API_BASE_URL=https://generativelanguage.googleapis.com/v1beta

# OpenAI Fallback Credentials
OPENAI_API_KEY=sk-proj-...Key
OPENAI_MODEL=gpt-4o-mini
OPENAI_API_BASE_URL=https://api.openai.com/v1

# Concurrency & Resilience
AI_MAX_CONCURRENT_REQUESTS=3
AI_MAX_RETRIES_PER_KEY=2
AI_RETRY_BASE_DELAY_SECONDS=1
AI_REQUEST_TIMEOUT_SECONDS=60
```

---

### 3. Execution Provenance & Audit Logging

For every AI request, the platform persists an `AIExecution` record containing:
- `provider`: `gemini` / `openai`
- `model`: e.g. `gemini-2.5-flash-lite` / `gpt-4o-mini`
- `key_slot`: `GEMINI_KEY_1` / `GEMINI_KEY_2` / `OPENAI_FALLBACK`
- `operation`: `CAREER_INTELLIGENCE_SYNTHESIS`
- `input_tokens`, `output_tokens`, `total_tokens`
- `latency_ms`
- `attempt_number`
- `fallback_used`: boolean
- `status`: `SUCCESS` / `FAILED`
- `batch_id`, `student_id`, `report_id`
- `created_at`: UTC timestamp

API keys, JWT secrets, and sensitive tokens are strictly masked and never stored in database logs or returned to clients.
