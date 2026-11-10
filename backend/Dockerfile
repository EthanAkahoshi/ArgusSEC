FROM python:3.14-slim
RUN pip install --no-cache-dir uv
WORKDIR /srv
COPY pyproject.toml uv.lock ./
COPY app ./app
RUN uv sync --frozen --no-dev
USER nobody
# keep-alive must outlast the load balancer's idle timeout (docs/cloud.md Step 9), or the ALB returns random 502s.
CMD [".venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-keep-alive", "400"]
