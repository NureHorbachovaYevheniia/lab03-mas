from google.adk.agents.context import Context
from google.adk.events.event import Event
from .schemas import ADR, Review

MAX_ITERATIONS = 3

def extract_text(value):
    if isinstance(value, str):
        return value.strip()
    return " ".join(
        p.text for p in getattr(value, "parts", [])
        if getattr(p, "text", None)
    ).strip()

def validate_input(node_input):
    text = extract_text(node_input)
    if not 15 <= len(text) <= 3000:
        return Event(output="Invalid request", route="invalid")
    return Event(
        output=text,
        route="valid",
        state={
            "request": text,
            "iterations": 0,
            "review": {},
            "validation_errors": [],
            "approved": False
        }
    )

def reject_input(node_input):
    yield Event(message=node_input)
    yield Event(output=node_input)

def start_analysis(node_input):
    return node_input

def check_adr(ctx: Context, node_input):
    count = ctx.state.get("iterations", 0) + 1
    try:
        adr = ADR.model_validate(node_input)
        names = [o.name.strip().lower() for o in adr.options]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate options")
        return Event(
            output=adr.model_dump(),
            route="valid",
            state={"iterations": count, "validation_errors": []}
        )
    except Exception as error:
        return Event(
            output=str(error),
            route="retry" if count < MAX_ITERATIONS else "stop",
            state={
                "iterations": count,
                "validation_errors": [str(error)],
                "approved": False
            }
        )

def decide(ctx: Context, node_input):
    review = Review.model_validate(node_input)
    approved = review.approved and review.score >= 8
    count = ctx.state.get("iterations", 0)
    route = "finish" if approved or count >= MAX_ITERATIONS else "retry"
    return Event(
        output=review.model_dump(),
        route=route,
        state={"approved": approved}
    )

def final_report(ctx: Context):
    try:
        if ctx.state.get("validation_errors"):
            raise ValueError("Invalid ADR")
        adr = ADR.model_validate(ctx.state.get("adr"))
        options = "\n".join(
            f"- {o.name}: + {', '.join(o.advantages)}; - {', '.join(o.disadvantages)}"
            for o in adr.options
        )
        consequences = "\n".join(
            f"- {item}" for item in adr.consequences
        )
        status = "Схвалено" if ctx.state.get("approved") else "Потребує перевірки"
        report = (
            f"# ADR\n\n"
            f"## Context\n{adr.context}\n\n"
            f"## Options\n{options}\n\n"
            f"## Decision\n{adr.decision}\n\n"
            f"## Consequences\n{consequences}\n\n"
            f"Статус: {status}\n"
            f"Ітерацій: {ctx.state.get('iterations', 0)}"
        )
    except Exception:
        report = "Не вдалося сформувати валідний ADR."
    yield Event(message=report)
    yield Event(output=report)
