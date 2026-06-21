from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy
from app.models import WorkflowState, StepStatus

with workflow.unsafe.imports_passed_through():
    from app.activities import planner_agent, untrusted_tool_agent, reviewer_agent

@workflow.defn
class MultiAgentWorkflow:
    def __init__(self) -> None:
        self.state = WorkflowState(run_id="", status="created", steps=[])

    @workflow.query
    def get_state(self) -> dict:
        return self.state.model_dump()

    @workflow.run
    async def run(self, run_id: str, prompt: str, untrusted_code: str) -> dict:
        self.state.run_id = run_id
        self.state.status = "running"
        retry_policy = RetryPolicy(maximum_attempts=3, initial_interval=timedelta(seconds=2), backoff_coefficient=2.0)

        self.state.steps.append(StepStatus(name="planner_agent", status="running"))
        plan = await workflow.execute_activity(
            planner_agent, args=[run_id, prompt], start_to_close_timeout=timedelta(seconds=30), retry_policy=retry_policy
        )
        self.state.steps[-1] = StepStatus(name="planner_agent", status="completed", output=plan)

        self.state.steps.append(StepStatus(name="untrusted_tool_agent", status="running"))
        sandbox_result = await workflow.execute_activity(
            untrusted_tool_agent, args=[run_id, untrusted_code], start_to_close_timeout=timedelta(seconds=20), retry_policy=retry_policy
        )
        self.state.steps[-1] = StepStatus(name="untrusted_tool_agent", status="completed", output=sandbox_result)

        self.state.steps.append(StepStatus(name="reviewer_agent", status="running"))
        final = await workflow.execute_activity(
            reviewer_agent, args=[run_id, plan, sandbox_result], start_to_close_timeout=timedelta(seconds=30), retry_policy=retry_policy
        )
        self.state.steps[-1] = StepStatus(name="reviewer_agent", status="completed", output=final)
        self.state.status = "completed"
        return final
