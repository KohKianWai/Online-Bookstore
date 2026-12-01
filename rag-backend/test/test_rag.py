import asyncio
import json
from deepeval import evaluate
from deepeval.test_case import LLMTestCase
from deepeval.metrics import (
    FaithfulnessMetric, AnswerRelevancyMetric,
    ContextualPrecisionMetric,
)
from pathlib import Path
from deepeval.evaluate.configs import AsyncConfig, CacheConfig
from test.judge import JudgeLLM
from test.eval_runner import run_bot
from test.test_dataset import TESTCASES
import os

os.environ["DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE"] = "1800"

judge = JudgeLLM()

CACHE_FILE = Path("bot_outputs.json")

metrics = [
    FaithfulnessMetric(model=judge, threshold=0.7),     
    AnswerRelevancyMetric(model=judge, threshold=0.7),
    ContextualPrecisionMetric(model=judge, threshold=0.6),
]

async def run_bot_stage(cases):
    saved = []
    for q, expected in cases:
        answer, ctx = await run_bot(q)
        saved.append({
            "input": q,
            "answer": answer,
            "expected": expected,
            "ctx": [c[:1000] for c in ctx],
        })
        await asyncio.sleep(2)  # respect the chatbot's TPM
    CACHE_FILE.write_text(json.dumps(saved, indent=2), encoding="utf-8")
    return saved

def load_or_run(cases):
    # Delete bot_outputs.json to force a fresh bot run
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    return asyncio.run(run_bot_stage(cases))

def main():
    saved = load_or_run(TESTCASES)

    test_cases = [
        LLMTestCase(
            input=s["input"],
            actual_output=s["answer"],
            expected_output=s["expected"],
            retrieval_context=s["ctx"],
        )
        for s in saved
        if s["ctx"] 
    ]
    print(f"Evaluating {len(test_cases)} cases")

    evaluate(
        test_cases=test_cases,
        metrics=metrics,
        async_config=AsyncConfig(run_async=False),
        cache_config=CacheConfig(write_cache=True, use_cache=True)
    )

if __name__ == "__main__":
    main()