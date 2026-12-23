FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml README.md ./
COPY eval_lab ./eval_lab
RUN pip install --no-cache-dir .

COPY data ./data
RUN mkdir -p reports

CMD ["llm-eval", "run", "data/sample_cases.jsonl", "--responses", "data/sample_responses.json"]
