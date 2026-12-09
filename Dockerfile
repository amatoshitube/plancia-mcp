FROM python:3.12-slim

LABEL io.modelcontextprotocol.server.name="io.github.amatoshitube/plancia-mcp"
LABEL org.opencontainers.image.source="https://github.com/amatoshitube/plancia-mcp"
LABEL org.opencontainers.image.description="MCP server for Plancia: AI video clips and video translation with real lip sync"
LABEL org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir . && useradd --create-home plancia
USER plancia
WORKDIR /home/plancia

ENTRYPOINT ["plancia-mcp"]
