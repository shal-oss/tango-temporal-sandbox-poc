from app.models import RunRequest


def test_run_request_defaults():
    req = RunRequest(prompt="hello")
    assert req.prompt == "hello"
    assert "print" in req.untrusted_code
