# ---- Build stage: install deps into a clean prefix ----
FROM python:3.12-slim AS build
WORKDIR /app

# Install dependencies into /install so we can copy just the artifacts forward,
# leaving build tooling behind in this discarded stage.
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- Runtime stage: copy only what we need, run as non-root ----
FROM python:3.12-slim AS runtime
WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Bring over the installed packages, not the toolchain that built them.
COPY --from=build /install /usr/local
COPY main.py .

# Don't run as root. Create an unprivileged user and drop to it.
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
