import json
import os
from openai import OpenAI
from evalguard.schemas import EvalCase, MetricJudgment

SYSTEM_PROMPT = """You are a strict, impartial AI evaluation judge.
Evaluate the provided ANSWER against the QUESTION and RETRIEVED_CONTEXTS.

Scoring rules:
1. faithfulness_score (0.0 to 1.0):
   - Break the ANSWER into factual claims.
   - Check if each claim is strictly supported by RETRIEVED_CONTEXTS.
   - If the ANSWER contradicts the context or adds unsupported facts, lower the score sharply (e.g., 0.0 for direct contradiction).
2. relevance_score (0.0 to 1.0):
   - Does the ANSWER directly answer the QUESTION asked?
   - Penalize vague, partial, or off-topic responses.

Return ONLY a valid JSON object matching this exact schema:
{
  "faithfulness_score": float,
  "faithfulness_reason": string,
  "relevance_score": float,
  "relevance_reason": string
}"""


def build_client() -> tuple[OpenAI, str]:
    base_url = os.getenv("LLM_BASE_URL", "").rstrip("/")
    api_key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()
    auth_header = os.getenv("LLM_AUTH_HEADER", "Authorization").strip()
    api_version = os.getenv("LLM_API_VERSION", "").strip()

    if not base_url or not api_key or not model:
        raise ValueError("Set LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL in .env.")

    default_headers: dict[str, str] = {}
    default_query: dict[str, str] = {}

    if auth_header.lower() != "authorization":
        default_headers[auth_header] = api_key

    if api_version:
        default_query["api-version"] = api_version

    client = OpenAI(
        base_url=base_url,
        api_key=api_key,
        default_headers=default_headers or None,
        default_query=default_query or None,
    )
    return client, model


def score_case(client: OpenAI, model: str, case: EvalCase) -> MetricJudgment:
    context_block = "\n".join(f"- {c}" for c in case.retrieved_contexts)
    user_prompt = (
        f"QUESTION:\n{case.question}\n\n"
        f"RETRIEVED_CONTEXTS:\n{context_block}\n\n"
        f"ANSWER:\n{case.answer}\n\n"
        f"REFERENCE_GROUND_TRUTH:\n{case.ground_truth}"
    )

    temp_env = os.getenv("LLM_TEMPERATURE", "").strip()
    request_kwargs: dict = {
        "model": model,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    if temp_env != "":
        request_kwargs["temperature"] = float(temp_env)

    response = client.chat.completions.create(**request_kwargs)
    raw = response.choices[0].message.content
    return MetricJudgment.model_validate(json.loads(raw))