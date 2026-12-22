from google.adk.workflow import Workflow, JoinNode, START
from .agents import build_agents
from .nodes import (
    validate_input, reject_input, start_analysis,
    check_adr, decide, final_report
)

def build_workflow(model):
    analyst, expert, writer, critic = build_agents(model)
    join = JoinNode(name="join_analysis")

    return Workflow(
        name="adr_team",
        max_concurrency=2,
        edges=[
            (START, validate_input),
            (validate_input, {
                "invalid": reject_input,
                "valid": start_analysis
            }),
            (start_analysis, (analyst, expert)),
            ((analyst, expert), join),
            (join, writer),
            (writer, check_adr),
            (check_adr, {
                "valid": critic,
                "retry": writer,
                "stop": final_report
            }),
            (critic, decide),
            (decide, {
                "retry": writer,
                "finish": final_report
            })
        ]
    )
