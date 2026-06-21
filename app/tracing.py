import json, os, time, uuid
from contextlib import contextmanager
from typing import Any, Dict

TRACE_DIR = os.getenv("TRACE_DIR", "traces")
os.makedirs(TRACE_DIR, exist_ok=True)

@contextmanager
def trace_span(run_id: str, name: str, metadata: Dict[str, Any] | None = None):
    span_id = str(uuid.uuid4())
    start = time.time()
    event = {
        "trace_id": run_id,
        "span_id": span_id,
        "name": name,
        "type": "workflow_step",
        "start_time_unix_ms": int(start * 1000),
        "metadata": metadata or {},
        "status": "started",
    }
    _write(run_id, event)
    try:
        yield span_id
        event.update({"status": "ok", "end_time_unix_ms": int(time.time() * 1000)})
        _write(run_id, event)
    except Exception as exc:
        event.update({"status": "error", "error": repr(exc), "end_time_unix_ms": int(time.time() * 1000)})
        _write(run_id, event)
        raise

def _write(run_id: str, payload: Dict[str, Any]) -> None:
    path = os.path.join(TRACE_DIR, f"{run_id}.jsonl")
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(payload, sort_keys=True) + "\n")
