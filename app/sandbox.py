import os, subprocess, tempfile, textwrap
from dataclasses import dataclass

@dataclass
class SandboxResult:
    stdout: str
    stderr: str
    exit_code: int

class SandboxExecutionError(RuntimeError):
    pass

def run_untrusted_python(code: str, timeout_seconds: int = 10) -> SandboxResult:
    """
    Local POC isolation path using Docker/gVisor-compatible flags.
    For gVisor: install runsc and set SANDBOX_RUNTIME=runsc.
    Firecracker production variant would replace this function with a jailer/microVM runner.
    """
    runtime = os.getenv("SANDBOX_RUNTIME", "")
    image = os.getenv("SANDBOX_IMAGE", "tango-python-runner:local")
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [
            "docker", "run", "--rm",
            "--network", "none",
            "--read-only",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges:true",
            "--pids-limit", "64",
            "--memory", "128m",
            "--cpus", "0.5",
            "--user", "10001:10001",
        ]
        if runtime:
            cmd += ["--runtime", runtime]
        cmd += ["python:3.12-slim", "python", "-c", textwrap.dedent(code)]

        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_seconds + 2)
        except subprocess.TimeoutExpired as exc:
            raise SandboxExecutionError(f"sandbox timeout after {timeout_seconds}s") from exc
        result = SandboxResult(proc.stdout[-4000:], proc.stderr[-4000:], proc.returncode)
        if proc.returncode != 0:
            raise SandboxExecutionError(f"sandbox failed exit={proc.returncode}; stderr={result.stderr}")
        return result
