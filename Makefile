.PHONY: sandbox up down test curl

sandbox:
	docker build -t tango-python-runner:local sandbox_images/python-runner

up: sandbox
	docker compose up --build

down:
	docker compose down -v

test:
	pytest -q

curl:
	curl -s -X POST http://localhost:8080/runs \
	  -H 'content-type: application/json' \
	  -d '{"prompt":"demo multi-agent sandbox run","untrusted_code":"print(2+2)"}' | jq
