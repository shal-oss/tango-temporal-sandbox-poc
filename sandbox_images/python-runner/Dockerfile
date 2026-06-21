FROM python:3.11-alpine
RUN adduser -D -u 10001 runner
USER runner
WORKDIR /work
ENTRYPOINT ["python", "-I", "-c"]
