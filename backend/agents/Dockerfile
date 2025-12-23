FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy project files
COPY backend/pyproject.toml ./
COPY backend/agents ./agents

# Install dependencies
RUN uv pip install --system -e .

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV HF_API_TOKEN=""
ENV WEATHER_API_KEY=""

# Expose port for agent service
EXPOSE 8001

# Run the agent service
CMD ["python", "-m", "agents.alex_service"]


