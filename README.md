# Tango Temporal Sandbox POC

A compact DevOps/platform POC that runs a toy **multi-agent workflow** on Temporal and executes the untrusted agent step in an isolated sandbox.

The goal is to demonstrate that agentic work can be:

- **Durable**: workflow state is persisted by Temporal.
- **Retryable**: activities have bounded retry policies.
- **Resumable after crash**: API/worker can restart; Temporal replays workflow history and resumes incomplete activities.
- **Isolated**: untrusted code runs in a locked-down container with `--network none`; gVisor is supported when available. Firecracker is described below for production hardening.
- **Observable**: every workflow step emits Langfuse-style JSONL spans.

## Architecture

```text
Client
  -> FastAPI /runs
  -> Temporal Workflow: MultiAgentWorkflow
       1. planner_agent activity
       2. untrusted_tool_agent activity
            -> docker run --network none --read-only --cap-drop ALL ...
       3. reviewer_agent activity
  -> FastAPI /runs/{workflow_id}/stream for SSE status
  -> traces/{run_id}.jsonl for structured spans
```

## Tech stack

- Python 3.11
- FastAPI
- Temporal Python SDK
- Docker Compose
- Docker sandbox with gVisor-compatible runtime option
- Langfuse-style JSONL tracing

## Run locally

Prerequisites:

- Docker Desktop or Docker Engine
- `make`
- Optional: `jq`

```bash
make up
```

Temporal UI: <http://localhost:8233>
API: <http://localhost:8080>

Start a workflow:

```bash
curl -s -X POST http://localhost:8080/runs \
  -H 'content-type: application/json' \
  -d '{
    "prompt": "demo multi-agent sandbox run",
    "untrusted_code": "print({\"answer\": 42})"
  }'
```

The response returns:

```json
{
  "run_id": "...",
  "workflow_id": "tango-poc-..."
}
```

Stream status:

```bash
curl -N http://localhost:8080/runs/<workflow_id>/stream
```

Read traces:

```bash
cat traces/<run_id>.jsonl | jq
```

## Isolation model

This POC uses Docker as the local sandbox because Firecracker requires Linux/KVM setup and more host-level plumbing than is practical for a quick portable demo.

The untrusted step is launched with:

- `--network none` so the step has no host or internet network access.
- `--read-only` filesystem.
- `--cap-drop ALL` to remove Linux capabilities.
- `--security-opt no-new-privileges:true`.
- Non-root user `10001`.
- CPU, memory, and PID limits.
- Bounded execution timeout.
- Optional `SANDBOX_RUNTIME=runsc` for gVisor when installed.

This is acceptable for a local POC, but it is not equivalent to a hardened microVM boundary.

## Firecracker production design

For production, replace `app/sandbox.py` with a Firecracker runner:

1. Pre-build minimal rootfs images per language/tool profile.
2. Create one microVM per untrusted execution using Firecracker jailer.
3. Attach a read-only rootfs and scratch volume.
4. Use a tap device without egress route by default, or no network device at all.
5. Apply cgroup v2 limits for CPU, memory, pids, blkio.
6. Use seccomp and jailer chroot.
7. Destroy VM after each execution.
8. Export stdout/stderr/result through vsock or a mounted result volume.
9. Keep a strict allowlist for tool images and never pass host credentials into the VM.

## Retry and timeout strategy

Temporal workflow code is deterministic and only orchestrates activities.

Activities use:

- `start_to_close_timeout`:
  - planner: 30s
  - untrusted sandbox: 20s
  - reviewer: 30s
- `maximum_attempts=3`
- exponential backoff starting at 2s

The sandbox itself has a separate process timeout. This prevents a hung untrusted step from consuming a Temporal worker indefinitely.

If the worker crashes after the planner step, Temporal keeps the workflow history and schedules the next unfinished activity after the worker returns. If the worker crashes during the sandbox step, Temporal marks the activity attempt incomplete and retries according to policy.

## Multi-tenant hardening checklist

- Use Firecracker/Kata rather than plain Docker for tenant boundaries.
- One microVM per execution, never reused across tenants.
- No default egress; add brokered egress only through policy-controlled proxy.
- Per-tenant namespaces, queues, encryption keys, quotas, and trace partitions.
- Signed sandbox images with SBOM and vulnerability scanning.
- OPA/Kyverno policies for Kubernetes admission control.
- Secrets injected only through short-lived scoped tokens, never environment-wide credentials.
- Store traces and artifacts with tenant IDs and retention policies.
- Add rate limits, budget limits, audit logs, and abuse detection.
- Run workers in isolated node pools with no hostPath except a controlled sandbox runtime socket.

## API

### Start run

`POST /runs`

```json
{
  "prompt": "string",
  "untrusted_code": "print('hello from sandbox')"
}
```

### Get status

`GET /runs/{workflow_id}`

### Stream status

`GET /runs/{workflow_id}/stream`

Returns server-sent events.

## CI

A GitHub Actions workflow is included for Python syntax checks and tests.
