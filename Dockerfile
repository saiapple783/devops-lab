# ---------- Stage 1: builder ----------
FROM python:3.12-slim AS builder
WORKDIR /build
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
# Copy ONLY requirements first, so this layer stays cached until dependencies change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---------- Stage 2: runtime ----------
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"
# Non-root user
RUN useradd --create-home --uid 10001 appuser
WORKDIR /app
# Bring over only the installed packages, not pip caches or build leftovers
COPY --from=builder /opt/venv /opt/venv
COPY app ./app
USER appuser
# Version is set at build time, so /version shows what is deployed
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
EXPOSE 8000
# Exec form: uvicorn runs as PID 1 and receives SIGTERM
ENTRYPOINT ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
