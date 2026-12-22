import json
import pytest
from typing import ClassVar
from google.genai import types
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.adk.apps import App
from app.workflow import build_workflow
from app.nodes import validate_input, decide

OPTION = {
    "name": "PostgreSQL",
    "advantages": ["ACID"],
    "disadvantages": ["Complex setup"]
}

class FakeModel(BaseLlm):
    model: str = "fake-adr"
    mode: str = "happy"
    calls: ClassVar[list] = []

    @classmethod
    def supported_models(cls):
        return ["fake-adr"]

    async def generate_content_async(self, llm_request, stream=False):
        prompt = str(llm_request.config.system_instruction)

        if "Визнач контекст" in prompt:
            role = "analyst"
            data = {
                "context": "Architecture of an online shop",
                "requirements": ["Reliability"],
                "constraints": []
            }

        elif "Запропонуй 2-4" in prompt:
            role = "expert"
            data = {"options": [
                OPTION, dict(OPTION, name="MongoDB")
            ]}

        elif "Створи ADR" in prompt:
            role = "writer"
            invalid = self.mode == "invalid" and "writer" not in self.calls
            data = {
                "context": "Architecture of an online shop",
                "options": [
                    OPTION,
                    dict(OPTION, name="PostgreSQL" if invalid else "MongoDB")
                ],
                "decision": "PostgreSQL is selected for reliability",
                "consequences": ["Reliable data", "More administration"]
            }

        elif "Перевір ADR" in prompt:
            role = "critic"
            approved = self.mode != "limit" and (
                self.mode != "retry" or "critic" in self.calls
            )
            data = {
                "approved": approved,
                "score": 9 if approved else 5,
                "feedback": "Improve the decision"
            }

        else:
            raise AssertionError("Unknown agent")

        self.calls.append(role)

        yield LlmResponse(content=types.Content(
            role="model",
            parts=[types.Part(text=json.dumps(data))]
        ))

async def run_test(mode, query="Choose database architecture"):
    FakeModel.calls.clear()
    fake = FakeModel(mode=mode)
    app = App(name="test_app", root_agent=build_workflow(fake))
    runner = InMemoryRunner(app=app)

    session = await runner.session_service.create_session(
        app_name=app.name, user_id="tester"
    )

    async for _ in runner.run_async(
        user_id="tester",
        session_id=session.id,
        new_message=types.Content(
            role="user",
            parts=[types.Part(text=query)]
        )
    ):
        pass

    updated = await runner.session_service.get_session(
        app_name=app.name,
        user_id="tester",
        session_id=session.id
    )

    return updated.state, list(FakeModel.calls)


@pytest.mark.asyncio
async def test_happy_path():
    state, calls = await run_test("happy")
    assert state["approved"]
    assert state["iterations"] == 1
    assert len(calls) == 4


@pytest.mark.asyncio
async def test_revision():
    state, calls = await run_test("retry")
    assert state["approved"]
    assert state["iterations"] == 2


@pytest.mark.asyncio
async def test_iteration_limit():
    state, calls = await run_test("limit")
    assert state["iterations"] == 3
    assert not state["approved"]


@pytest.mark.asyncio
async def test_invalid_adr():
    state, calls = await run_test("invalid")
    assert calls.count("writer") == 2
    assert state["approved"]


@pytest.mark.asyncio
async def test_invalid_request():
    state, calls = await run_test("happy", "Hi")
    assert len(calls) == 0


def test_validate_input():
    assert validate_input("Hi").actions.route == "invalid"


def test_valid_input():
    assert validate_input("Choose database architecture").actions.route == "valid"
