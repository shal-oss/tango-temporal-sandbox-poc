import asyncio, json, os, uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from temporalio.client import Client
from app.models import RunRequest, RunResponse
from app.workflows import MultiAgentWorkflow

TASK_QUEUE = os.getenv("TASK_QUEUE", "tango-poc-task-queue")
TEMPORAL_ADDRESS = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")

app = FastAPI(title="Tango Temporal Sandbox POC", version="0.1.0")
_client: Client | None = None

async def temporal_client() -> Client:
    global _client
    if _client is None:
        _client = await Client.connect(TEMPORAL_ADDRESS)
    return _client

@app.get("/health")
async def health() -> dict:
    return {"ok": True}

@app.post("/runs", response_model=RunResponse)
async def start_run(req: RunRequest) -> RunResponse:
    client = await temporal_client()
    run_id = str(uuid.uuid4())
    workflow_id = f"tango-poc-{run_id}"
    await client.start_workflow(
        MultiAgentWorkflow.run,
        args=[run_id, req.prompt, req.untrusted_code],
        id=workflow_id,
        task_queue=TASK_QUEUE,
    )
    return RunResponse(run_id=run_id, workflow_id=workflow_id)

@app.get("/runs/{workflow_id}")
async def get_run(workflow_id: str) -> dict:
    client = await temporal_client()
    handle = client.get_workflow_handle(workflow_id)
    try:
        return await handle.query(MultiAgentWorkflow.get_state)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

@app.get("/runs/{workflow_id}/stream")
async def stream_run(workflow_id: str) -> StreamingResponse:
    async def events():
        client = await temporal_client()
        handle = client.get_workflow_handle(workflow_id)
        last = None
        while True:
            state = await handle.query(MultiAgentWorkflow.get_state)
            data = json.dumps(state)
            if data != last:
                yield f"event: status\ndata: {data}\n\n"
                last = data
            if state.get("status") in {"completed", "failed"}:
                break
            await asyncio.sleep(1)
    return StreamingResponse(events(), media_type="text/event-stream")
