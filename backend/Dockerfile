FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app/backend
COPY backend/pyproject.toml ./
COPY backend/knowledge_agent ./knowledge_agent
COPY backend/migrations ./migrations
RUN pip install --no-cache-dir . && useradd --create-home --uid 10001 app
COPY data /app/data
COPY eval /app/eval
COPY reports /app/reports
RUN mkdir -p /app/var/uploads && chown -R app /app/var
USER app
EXPOSE 8000
CMD ["sh", "-c", "python -m knowledge_agent.cli migrate && uvicorn knowledge_agent.main:app_factory --factory --host 0.0.0.0 --port 8000"]
