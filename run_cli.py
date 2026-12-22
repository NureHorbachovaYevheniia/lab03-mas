import asyncio
import sys
from pathlib import Path
from datetime import datetime
from google.adk.runners import InMemoryRunner
from google.genai import types
from app.agent import app

async def main(query):
    runner = InMemoryRunner(app=app)

    session = await runner.session_service.create_session(
        app_name=app.name,
        user_id="student"
    )

    Path("runs").mkdir(exist_ok=True)
    path = Path("runs") / datetime.now().strftime("%Y%m%d_%H%M%S.jsonl")

    message = types.Content(
        role="user",
        parts=[types.Part(text=query)]
    )

    with path.open("w", encoding="utf-8") as f:
        async for event in runner.run_async(
            user_id="student",
            session_id=session.id,
            new_message=message
        ):
            f.write(event.model_dump_json(exclude_none=True) + "\n")
            print(f"[{event.author}]")

            if event.content:
                for part in event.content.parts or []:
                    if part.text:
                        print(part.text)

    print(f"Trace saved: {path}")

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
