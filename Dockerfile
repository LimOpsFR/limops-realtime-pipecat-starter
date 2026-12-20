# The base image of Pipecat Cloud
FROM dailyco/pipecat-base:latest-py3.14

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project --no-dev

COPY bot.py bot.py
