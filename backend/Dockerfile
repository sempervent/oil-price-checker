FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd -r optapp && useradd -r -g optapp -u 10001 optapp

COPY pyproject.toml /app/
COPY app /app/app
COPY alembic /app/alembic
COPY alembic.ini /app/alembic.ini
COPY docker-entrypoint.sh /app/docker-entrypoint.sh

RUN pip install --no-cache-dir -e ".[dev]" \
    && chown -R optapp:optapp /app \
    && chmod +x /app/docker-entrypoint.sh

USER optapp

ENV PYTHONPATH=/app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/api/v1/health/live || exit 1

ENTRYPOINT ["/app/docker-entrypoint.sh"]
# Trust X-Forwarded-* from Traefik / nginx (adjust UVICORN_FORWARDED_ALLOW_IPS in prod).
ENV UVICORN_FORWARDED_ALLOW_IPS=*
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips=\"$UVICORN_FORWARDED_ALLOW_IPS\""]
