import asyncio, os
from temporalio.client import Client
from temporalio.worker import Worker
from app.activities import planner_agent, untrusted_tool_agent, reviewer_agent
from app.workflows import MultiAgentWorkflow

TASK_QUEUE = os.getenv("TASK_QUEUE", "tango-poc-task-queue")
TEMPORAL_ADDRESS = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")

async def main() -> None:
    client = await Client.connect(TEMPORAL_ADDRESS)
    worker = Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=[MultiAgentWorkflow],
        activities=[planner_agent, untrusted_tool_agent, reviewer_agent],
    )
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())
