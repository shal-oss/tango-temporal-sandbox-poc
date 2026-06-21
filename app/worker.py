import asyncio
from concurrent.futures import ThreadPoolExecutor

from temporalio.client import Client
from temporalio.worker import Worker

from app.activities import planner_agent, untrusted_tool_agent, reviewer_agent
from app.workflows import MultiAgentWorkflow


async def main():
    client = await Client.connect("localhost:7233")

    activity_executor = ThreadPoolExecutor(max_workers=10)

    worker = Worker(
        client,
        task_queue="tango-poc-task-queue",
        workflows=[MultiAgentWorkflow],
        activities=[
            planner_agent,
            untrusted_tool_agent,
            reviewer_agent,
        ],
        activity_executor=activity_executor,
    )

    print("Worker started")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
