from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

class RunRequest(BaseModel):
    prompt: str = Field(..., examples=["Summarize the risks in running untrusted code"])
    untrusted_code: str = Field(
        default="print({'risk': 'sandbox escape', 'mitigation': 'network none + seccomp + microVM'})",
        description="Toy untrusted Python step executed in an isolated sandbox"
    )

class RunResponse(BaseModel):
    run_id: str
    workflow_id: str

class StepStatus(BaseModel):
    name: str
    status: str
    output: Optional[Any] = None
    error: Optional[str] = None

class WorkflowState(BaseModel):
    run_id: str
    status: str
    steps: List[StepStatus] = []
