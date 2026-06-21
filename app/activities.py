from temporalio import activity
from app.sandbox import run_untrusted_python
from app.tracing import trace_span

@activity.defn
def planner_agent(run_id: str, prompt: str) -> dict:
    with trace_span(run_id, "planner_agent", {"agent": "planner"}):
        return {
            "goal": prompt,
            "plan": [
                "validate request",
                "execute untrusted step in isolated sandbox",
                "review output and produce final answer",
            ],
        }

@activity.defn
def untrusted_tool_agent(run_id: str, code: str) -> dict:
    with trace_span(run_id, "untrusted_tool_agent", {"agent": "tool", "isolation": "docker-network-none-gvisor-compatible"}):
        result = run_untrusted_python(code)
        return {"stdout": result.stdout, "stderr": result.stderr, "exit_code": result.exit_code}

@activity.defn
def reviewer_agent(run_id: str, plan: dict, sandbox_result: dict) -> dict:
    with trace_span(run_id, "reviewer_agent", {"agent": "reviewer"}):
        return {
            "summary": "Workflow completed with isolated untrusted execution.",
            "planner": plan,
            "sandbox_stdout": sandbox_result.get("stdout", ""),
        }
