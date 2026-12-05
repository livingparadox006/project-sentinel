# AI Implementation & Evaluation

## Models used

| Role | Model | Why |
|---|---|---|
| Primary diagnosis | Gemini (`gemini-2.0-flash`) | Fast, free tier, JSON mode |
| Fallback diagnosis | Groq (`llama-3.3-70b-versatile`) | Very fast, free tier, different provider |
| Final fallback | Deterministic playbook template | The demo can never die |

The model is selected at runtime from whichever API key is present:
`Gemini → Groq → template`. The UI shows the source of every diagnosis
(`AI`, `AI (fallback model)`, `Template`).

## Where AI is used (meaningfully)

1. **Root-cause explanation** from an evidence pack (not raw logs blindly)
2. **Remediation planning** (ranked action proposals, constrained to the allowlist)
3. **Fuzzy adaptability**: when no playbook matches exactly, the LLM composes a
   diagnosis from the nearest playbooks it is given

AI is **not** used for detection (explainable thresholds/z-score) or risk scoring
(deterministic rules) - this is deliberate.

## Prompt design

Five layers, composed into one system prompt:

1. **Identity** - "You are Sentinel, an AI SRE."
2. **Evidence rules** - cite `E#` for every claim; never invent evidence
3. **Safety rules** - only propose action IDs from the catalog; never lower risk
4. **Output schema** - strict JSON
5. **Examples**

Output schema:

```json
{
  "summary": "…",
  "root_cause": "…",
  "confidence": 0.0,
  "evidence_refs": ["E1"],
  "proposed_actions": [{"action_id": "restart_service", "params": {}, "why": "…"}],
  "needs_human": false
}
```

## Guardrails on AI output

- JSON parsing + schema validation (missing/extra fields handled)
- Evidence references must exist in the pack (invalid ones are dropped)
- Action IDs must be in the allowlist (others are discarded)
- `confidence` clamped to 0…1
- Timeout (12 s), one retry, provider fallback, then template fallback
- The model may only *raise* the risk level, never lower it

## Evaluation

The eval suite (`POST /api/eval/run`) runs 7 real scenarios against the live demo app
and scores each on: **detected · RCA correct · evidence valid · action correct · recovered**.

| Scenario | What it proves |
|---|---|
| CPU loop | Detection + correct playbook + recovery |
| Memory leak | Growth-based detection + recovery |
| Service down | Availability detection + recovery |
| Error burst | Error-rate detection + correct fix |
| Unknown problem | Admits uncertainty instead of hallucinating |
| Change Guard (secret) | Blocks a God-level change |
| God lockdown | Containment + manual unlock |

Latest results (template mode, no API key):

```
detected 7/7 · RCA 7/7 · evidence 7/7 · action 7/7 · recovered 7/7
```

With LLM keys, the same suite measures the model's diagnosis quality too.
This makes the AI claim measurable instead of anecdotal.
