# EvalGuard

**Automated LLM-as-a-Judge evaluation harness and CI regression gate for RAG pipelines.**

EvalGuard brings deterministic CI/CD rigor to probabilistic AI applications. It evaluates a curated golden dataset of questions, retrieved contexts, and answers using a strict Pydantic-validated LLM judge, scores **Faithfulness** and **Answer Relevance**, outputs a terminal report + JSON artifact, and automatically **fails Pull Requests** (`exit 1`) when average quality drops below configured thresholds.

---

## Why EvalGuard?
Unlike traditional software where unit tests assert exact equality, small changes to a prompt template, chunk size, or model version can silently introduce hallucinations or drop relevant facts. EvalGuard acts as a **regression gate**:

- **Catches hallucinations early:** Flags direct contradictions, unsupported extra claims, and numeric errors against retrieved context.
- **Checks abstention & relevance:** Verifies the model says *"not specified"* when context lacks the answer, and penalizes off-topic or partial responses.
- **Blocks bad merges in CI:** Integrates directly with GitHub Actions to fail builds when average scores fall below thresholds.
- **Provider-agnostic:** Works with any OpenAI-compatible endpoint (Groq, Ollama, OpenAI, or enterprise API gateways with custom auth headers and optional `api-version` / `temperature` settings).

---

## How This Helps in Real-World Corporate Environments
In enterprise engineering teams, shipping an AI feature is usually the easy part—**keeping it accurate, auditable, and safe after the first deployment** is where most projects fail. EvalGuard directly addresses five day-to-day corporate pain points:

1. **Preventing Silent Regressions During Routine Updates:**
   Teams frequently tweak system prompts, swap to cheaper/faster LLM models, or adjust document chunking sizes. Without automated evals, a change that fixes one edge case can quietly break ten others. EvalGuard catches those drops in CI before they ever reach end users.
2. **Reducing Liability & Compliance Risk:**
   In regulated or high-stakes workflows—such as HR policy assistants, customer support bots, financial reporting, or **contract milestone & payment extraction**—a single hallucinated number (`20%` instead of `15%`) or fabricated perk (claiming phone support is included when it isn't) creates legal, financial, or reputational damage. Scoring Faithfulness and numeric precision catches these errors automatically.
3. **Enabling Confident Model Cost Optimization:**
   When a company wants to cut API spend by migrating from a large, expensive model to a smaller or locally hosted model (e.g., Ollama / smaller enterprise deployments), leadership asks: *"Will quality drop?"* EvalGuard provides hard, comparable numbers across models on the exact same benchmark dataset so teams can switch models based on data instead of guesswork.
4. **Speeding Up Code Reviews & Eliminating Manual QA:**
   Manual spot-checking of AI responses on 2–3 prompts doesn't scale across sprints. Because EvalGuard runs automatically on every Pull Request and uploads `eval_report.json` as an audit artifact, reviewers spend less time manually testing prompts and more time reviewing concrete failure reasons.
5. **Creating a Permanent Feedback Loop for Production Bugs:**
   When a real user reports a bad AI answer in production, the team adds that anonymized failure to `golden_dataset.json`. Every future release is then automatically tested against that past incident so the same mistake doesn't recur.

---

## Project Structure

```text
evalguard/
├── .env.example                 # Environment variable template
├── .gitignore
├── requirements.txt
├── data/
│   └── golden_dataset.json      # 12 curated test cases across 6+ failure modes
├── evalguard/
│   ├── __init__.py
│   ├── schemas.py               # Strict Pydantic schemas for inputs & judgments
│   ├── judge.py                 # Provider-agnostic LLM-as-a-Judge client
│   └── run_eval.py              # CLI runner, Rich report table & CI exit gate
└── .github/
    └── workflows/
        └── eval_gate.yml        # GitHub Actions PR regression gate
```

---

## What the Golden Dataset Tests
The included `data/golden_dataset.json` contains 12 test cases designed to stress-test common RAG failure modes:

| Category | What It Validates |
| :--- | :--- |
| `exact_fact` / `paraphrase_match` | Grounded factual accuracy across exact and paraphrased phrasing |
| `direct_contradiction` | Rejects answers that contradict the retrieved context |
| `subtle_hallucination` | Penalizes answers that slip in unsupported extra claims |
| `numeric_precision` / `numeric_hallucination` | Catches altered numbers, limits, dates, and percentages |
| `abstention` | Rewards refusing to guess when context lacks the answer |
| `low_relevance` / `partial_answer` | Flags off-topic or incomplete responses |
| `multi_fact` / `policy_boundary` | Ensures multi-part answers and security rules stay intact |

---

## Quick Start

### 1. Clone & Set Up Virtual Environment
```bash
git clone [https://github.com/srishtisenguptaa/evalguard.git](https://github.com/srishtisenguptaa/evalguard.git)
cd evalguard

python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your provider details:

```env
# Option A: Groq (or any OpenAI-compatible API)
LLM_BASE_URL=[https://api.groq.com/openai/v1](https://api.groq.com/openai/v1)
LLM_API_KEY=your_api_key_here
LLM_MODEL=openai/gpt-oss-120b

# Option B: Local Ollama (free & offline)
# LLM_BASE_URL=http://localhost:11434/v1
# LLM_API_KEY=ollama
# LLM_MODEL=mistral-nemo

# Optional gateway overrides (for Azure / enterprise gateways)
LLM_AUTH_HEADER=Authorization
LLM_API_VERSION=
# Leave blank to omit temperature (useful for reasoning models that reject 0)
LLM_TEMPERATURE=

# CI gate minimum average thresholds (0.0 to 1.0)
MIN_FAITHFULNESS=0.80
MIN_RELEVANCE=0.80
```

### 3. Run the Evaluation Gate
```bash
python -m evalguard.run_eval
```

EvalGuard will:
1. Score each case in `data/golden_dataset.json`.
2. Print a color-coded **EvalGuard Report** table with per-case scores, pass/fail status, and concise judge reasoning.
3. Save the full structured output to `eval_report.json`.
4. Exit with code **`0`** (pass) or **`1`** (fail) based on `MIN_FAITHFULNESS` and `MIN_RELEVANCE`.

---

## Example Output
On the default starter dataset (which intentionally includes contradictions, numeric hallucinations, and partial answers to verify the gate catches regressions):

```text
Averages: Faithfulness = 0.72 (min 0.80) | Relevance = 0.87 (min 0.80)
CI GATE FAILED: Evaluation metrics dropped below threshold.
```

---

## GitHub Actions CI Integration
`.github/workflows/eval_gate.yml` runs automatically on every Pull Request targeting `main`:

1. Go to **Settings → Secrets and variables → Actions → New repository secret**.
2. Add `GROQ_API_KEY` (or adapt the workflow env vars to your preferred provider).
3. Open a Pull Request—GitHub Actions runs `python -m evalguard.run_eval` and uploads `eval_report.json` as a build artifact.

---

## Tech Stack
- **Python 3.11+**
- **OpenAI Python SDK** (pointed at configurable `LLM_BASE_URL`)
- **Pydantic v2** (strict JSON schema validation for judge outputs)
- **Rich** (terminal reporting tables)
- **GitHub Actions** (automated PR regression gating)
- **python-dotenv** (environment configuration)

---

## Roadmap
- [ ] Per-category pass/fail breakdown in terminal and JSON reports
- [ ] Live generator target mode (`--prompt v1` vs. `--prompt v2`) for side-by-side prompt regression comparisons
- [ ] Optional caching of unchanged `(question, context, answer)` tuples to lower CI cost at scale

---

## License
MIT