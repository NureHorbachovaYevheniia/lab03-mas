import os
from dotenv import load_dotenv
from google.adk.apps import App
from .workflow import build_workflow

load_dotenv(override=True)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

root_agent = build_workflow(MODEL)
app = App(name="app", root_agent=root_agent)
