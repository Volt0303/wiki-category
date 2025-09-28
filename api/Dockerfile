# ===== Stage 1: builder =====
FROM python:3.11-slim AS builder

WORKDIR /app

# Install dependencies for psycopg2 and pgvector
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements.txt and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# ===== Stage 2: runtime (for production) =====
FROM python:3.11-slim AS runtime

WORKDIR /app

# Install runtime dependencies for psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy site-packages and runtime environment from builder
COPY --from=builder /usr/local /usr/local
COPY --from=builder /app /app

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]

# ===== Stage 3: dev (for devcontainer) =====
FROM builder AS dev

# Add development tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    vim \
    less \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Add development libraries
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

# Don't stop by default for devcontainer
CMD ["sleep", "infinity"]
