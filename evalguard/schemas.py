from pydantic import BaseModel, Field


class EvalCase(BaseModel):
    id: str
    question: str
    retrieved_contexts: list[str]
    answer: str
    ground_truth: str


class MetricJudgment(BaseModel):
    faithfulness_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="1.0 if every claim in the answer is directly supported by retrieved_contexts; 0.0 if contradicted or unsupported.",
    )
    faithfulness_reason: str = Field(
        ..., description="Short explanation citing which claims are supported or hallucinated."
    )
    relevance_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="1.0 if the answer directly and completely addresses the question; 0.0 if off-topic.",
    )
    relevance_reason: str = Field(
        ..., description="Short explanation of how well the answer addresses the question."
    )


class CaseResult(BaseModel):
    id: str
    question: str
    judgment: MetricJudgment
    passed: bool