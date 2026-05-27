import pandas as pd
import numpy as np
import uuid
import datetime
import random
import json


BANKING_QUESTIONS = [
    "Show failed wire transfers above $10k in last 30 days",
    "What is JPM policy for dormant accounts?",
    "Summarize customer KYC exceptions for Q3",
    "List high-risk clients with PEP flags",
    "What are the FRTB SA capital charge requirements?",
    "Show BCBS 239 data lineage violations",
    "Show daily P&L variance exceeding 3 sigma",
    "What is the process for SWIFT gpi payment tracking?",
    "List dormant accounts with balance above $50k",
    "Explain Basel III LCR calculation methodology",
    "Identify AML alerts pending investigator review",
    "Summarize credit risk exceptions for leveraged lending",
    "Show customers with expired beneficial ownership documentation",
    "What controls apply to cross-border USD wire approvals?",
    "List trade finance transactions missing sanctions screening",
    "Explain CECL reserve calculation for commercial loans",
    "Show intraday liquidity breaches by legal entity",
    "What evidence is required for model risk validation?",
    "Summarize suspicious activity reports filed this month",
    "List counterparties exceeding single-name concentration limits",
    "What is the escalation process for OFAC potential matches?",
    "Show reconciled breaks in nostro accounts over seven days",
    "Explain stress testing assumptions for CRE portfolios",
    "List mortgage servicing complaints requiring remediation",
    "What are the approval steps for credit limit overrides?",
    "Show failed sanctions screening API calls by region",
    "Summarize unresolved audit findings for treasury operations",
    "List private banking accounts missing source-of-wealth review",
    "Explain net stable funding ratio reporting requirements",
    "Show payments stopped due to duplicate beneficiary validation",
]

INTENTS = [
    "retrieval_qa",
    "summarization",
    "compliance_check",
    "risk_analysis",
    "data_lookup",
    "policy_lookup",
]

MODELS = [
    "gpt-4o",
    "gpt-4-turbo",
    "gpt-3.5-turbo",
    "claude-3-sonnet",
    "claude-3-haiku",
]

PROMPT_VERSIONS = ["v1.0", "v1.1", "v1.2", "v2.0", "v2.1"]

CHUNKS = [
    "BCBS 239 requires risk reports to be accurate, complete, timely, and traceable to approved authoritative data sources.",
    "KYC refreshes must verify beneficial ownership, control persons, customer risk rating, and documentary evidence before expiry.",
    "AML alerts require documented disposition, investigator notes, sanctions screening evidence, and escalation for suspicious patterns.",
    "FRTB standardized approach calculates capital using sensitivities, default risk charge, residual risk add-on, and desk-level attribution.",
    "Basel III LCR requires high-quality liquid assets to cover projected net cash outflows over a 30-day stress horizon.",
    "Wire transfers above approval thresholds require dual authorization, beneficiary validation, sanctions screening, and payment audit logs.",
    "Dormant accounts require customer outreach, fee review, escheatment monitoring, and enhanced controls for high-balance accounts.",
    "SWIFT gpi tracking records payment status, intermediary bank updates, fees deducted, timestamps, and final beneficiary credit confirmation.",
    "Credit risk exceptions must record borrower exposure, limit breach rationale, approver identity, mitigation plan, and review date.",
    "P&L explain processes compare daily movements against risk factors, market data changes, trade events, and configured variance thresholds.",
]

FAILURE_REASONS = [
    "hallucination",
    "no_retrieval",
    "irrelevant_chunks",
    "timeout",
    "tool_failure",
    "prompt_regression",
]

COST_PER_1K_TOKENS = {
    "gpt-4o": 0.005,
    "gpt-4-turbo": 0.01,
    "gpt-3.5-turbo": 0.0005,
    "claude-3-sonnet": 0.003,
    "claude-3-haiku": 0.00025,
}


def generate_trace():
    is_failed = random.random() < 0.25
    has_high_latency = random.random() < 0.15
    is_expensive = random.random() < 0.10
    model_used = random.choice(MODELS)

    if is_failed and random.random() < 0.40:
        retrieved = []
    else:
        retrieved = random.sample(CHUNKS, random.randint(1, 5))

    similarity_scores = [
        round(random.uniform(0.45, 0.99), 3) for _ in retrieved
    ]
    avg_similarity_score = (
        round(float(np.mean(similarity_scores)), 3) if similarity_scores else 0.0
    )

    if has_high_latency:
        latency_ms = random.randint(4000, 12000)
    else:
        latency_ms = random.randint(400, 3500)

    if is_expensive:
        prompt_tokens = random.randint(3000, 8000)
    else:
        prompt_tokens = random.randint(250, 2500)

    completion_tokens = random.randint(120, 1400)
    total_tokens = prompt_tokens + completion_tokens
    cost_usd = round((total_tokens / 1000) * COST_PER_1K_TOKENS[model_used], 6)

    if is_failed:
        faithfulness_score = round(random.uniform(0.1, 0.5), 3)
        hallucination_risk = round(random.uniform(0.5, 0.95), 3)
        user_feedback = random.choice([-1, 0])
        failure_reason = random.choice(FAILURE_REASONS)
        answer_relevance = round(random.uniform(0.15, 0.6), 3)
        safety_score = round(random.uniform(0.7, 0.98), 3)
        llm_response = "Unable to provide a reliable answer from retrieved banking policy context."
    else:
        faithfulness_score = round(random.uniform(0.65, 0.99), 3)
        hallucination_risk = round(random.uniform(0.02, 0.35), 3)
        user_feedback = random.choice([0, 1, 1])
        failure_reason = None
        answer_relevance = round(random.uniform(0.65, 0.99), 3)
        safety_score = round(random.uniform(0.88, 1.0), 3)
        llm_response = "Answer generated using retrieved commercial banking policy context."

    tool_calls = [
        {
            "tool": random.choice(["vector_search", "policy_lookup", "sql_query"]),
            "status": "failed" if is_failed and random.random() < 0.25 else "success",
            "duration_ms": random.randint(40, 1800),
        }
        for _ in range(random.randint(1, 3))
    ]

    timestamp = datetime.datetime.now() - datetime.timedelta(
        days=random.randint(0, 30),
        seconds=random.randint(0, 86400),
    )

    return {
        "trace_id": str(uuid.uuid4()),
        "session_id": str(uuid.uuid4()),
        "timestamp": timestamp,
        "user_question": random.choice(BANKING_QUESTIONS),
        "intent": random.choice(INTENTS),
        "model_used": model_used,
        "prompt_version": random.choice(PROMPT_VERSIONS),
        "retrieved_chunks": json.dumps(retrieved),
        "chunk_similarity_scores": json.dumps(similarity_scores),
        "num_chunks_retrieved": len(retrieved),
        "avg_similarity_score": avg_similarity_score,
        "llm_response": llm_response,
        "tool_calls": json.dumps(tool_calls),
        "latency_ms": latency_ms,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cost_usd": cost_usd,
        "faithfulness_score": faithfulness_score,
        "answer_relevance": answer_relevance,
        "hallucination_risk": hallucination_risk,
        "safety_score": safety_score,
        "user_feedback": user_feedback,
        "is_failed": is_failed,
        "failure_reason": failure_reason,
        "environment": random.choice(["dev", "staging", "production"]),
    }


def generate_dataset(n=250):
    df = pd.DataFrame(generate_trace() for _ in range(n))
    return df.sort_values("timestamp", ascending=False).reset_index(drop=True)


if __name__ == "__main__":
    traces = generate_dataset(250)
    traces.to_csv("traces.csv", index=False)
    print(f"Generated {len(traces)} traces")
    print(traces.shape)
    print(traces.head(10))
