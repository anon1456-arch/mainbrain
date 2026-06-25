FROM python:3.11-slim

WORKDIR /app

# System dependencies for signal processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    libfftw3-dev \
    libzmq3-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
COPY mainbrain/ mainbrain/
RUN pip install --no-cache-dir .

# Copy config and frontend
COPY config/ config/
COPY frontend/ frontend/

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "mainbrain.visualization.api:app", "--host", "0.0.0.0", "--port", "8000"]
