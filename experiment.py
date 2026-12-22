
import asyncio
import csv
import json
import os
import random
import time
from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.runners import InMemoryRunner
from google.genai import types
from app.schemas import ADR
from app.workflow import build_workflow

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

QUESTIONS = [
    "PostgreSQL чи MongoDB для інтернет-магазину?",
    "Моноліт чи мікросервіси для інтернет-магазину?",
    "REST чи GraphQL для клієнтського API?",
    "RabbitMQ чи Kafka для обробки замовлень?",
    "Docker Compose чи Kubernetes для малого вебзастосунку?"
]

RESULTS = Path("runs/experiment")

AGENTS = {
    "context_analyst",
    "options_expert",
    "adr_writer",
    "adr_critic",
    "single_adr"
}


def make_app(system):
    if system == "team":
        root = build_workflow(MODEL)
    else:
        root = LlmAgent(
            name="single_adr",
            model=MODEL,
            instruction=(
                "Сформуй ADR українською мовою. "
                "Наведи Context, Options, Decision, Consequences. "
                "Запропонуй 2-4 альтернативи з перевагами та недоліками. "
                "Наведи 2-8 наслідків рішення."
            ),
            output_schema=ADR,
            output_key="adr"
        )

    return App(name="experiment_app", root_agent=root)


async def run_one(n, system, query):
    runner = InMemoryRunner(app=make_app(system))

    session = await runner.session_service.create_session(
        app_name="experiment_app",
        user_id="student"
    )

    started = time.perf_counter()
    calls = 0
    usage = []

    path = RESULTS / f"q{n}_{system}.jsonl"

    with path.open("w", encoding="utf-8") as f:
        async for event in runner.run_async(
            user_id="student",
            session_id=session.id,
            new_message=types.Content(
                role="user",
                parts=[types.Part(text=query)]
            )
        ):
            f.write(event.model_dump_json(exclude_none=True) + "\n")

            if event.author in AGENTS and not event.partial:
                if event.usage_metadata:
                    calls += 1
                    total = event.usage_metadata.total_token_count
                    if total is not None:
                        usage.append(total)

    elapsed = round(time.perf_counter() - started, 2)

    updated = await runner.session_service.get_session(
        app_name="experiment_app",
        user_id="student",
        session_id=session.id
    )

    if updated.state.get("validation_errors"):
        raise ValueError("ADR validation failed")

    adr = ADR.model_validate(updated.state["adr"])

    return {
        "question_id": n,
        "system": system,
        "model": MODEL,
        "calls": calls if calls else "",
        "tokens": sum(usage) if usage and len(usage) == calls else "",
        "seconds": elapsed,
        "status": "ok"
    }, adr.model_dump()


async def main():
    RESULTS.mkdir(parents=True, exist_ok=True)

    rows = []
    blind = []
    answer_key = []
    scores = []

    for n, query in enumerate(QUESTIONS, 1):
        order = ["team", "single"]
        random.shuffle(order)

        for label, system in zip(["A", "B"], order):

            print(f"Запит {n}/5, варіант {label}", flush=True)

            answer_key.append({
                "question_id": n,
                "label": label,
                "system": system
            })

            scores.append({
                "question_id": n,
                "label": label,
                "quality_0_2": ""
            })

            try:
                metrics, adr = await run_one(n, system, query)
                rows.append(metrics)

                blind.append({
                    "question_id": n,
                    "question": query,
                    "variant": label,
                    "adr": adr
                })

                print("OK", flush=True)

            except Exception as error:
                print(f"Error: {error}", flush=True)

                rows.append({
                    "question_id": n,
                    "system": system,
                    "model": MODEL,
                    "status": str(error)
                })

            with (RESULTS / "metrics.csv").open(
                "w", newline="", encoding="utf-8"
            ) as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=[
                        "question_id",
                        "system",
                        "model",
                        "calls",
                        "tokens",
                        "seconds",
                        "status"
                    ]
                )
                writer.writeheader()
                writer.writerows(rows)

            (RESULTS / "blind_review.json").write_text(
                json.dumps(blind, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )

            (RESULTS / "answer_key.json").write_text(
                json.dumps(answer_key, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )

            with (RESULTS / "scores.csv").open(
                "w", newline="", encoding="utf-8"
            ) as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=["question_id", "label", "quality_0_2"]
                )
                writer.writeheader()
                writer.writerows(scores)

    print("Experiment completed:", RESULTS)


if __name__ == "__main__":
    asyncio.run(main())
