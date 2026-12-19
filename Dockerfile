FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml README.md ./
COPY src ./src
COPY scripts ./scripts
COPY agentcore-cli-project/app/agent ./agentcore-cli-project/app/agent
COPY dashboard ./dashboard
COPY public-site/evaluation.json ./public-evaluation.json
RUN python -m pip install --upgrade pip && python -m pip install -e ".[aws,agents]"
RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /app
USER appuser
EXPOSE 8001
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=3)"
CMD ["uvicorn", "traceguard.api:app", "--host", "0.0.0.0", "--port", "8001"]

