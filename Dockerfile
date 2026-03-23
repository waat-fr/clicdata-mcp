FROM python:3.12-slim

# Installe uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

# Copie les fichiers de dépendances en premier (cache Docker)
COPY pyproject.toml .
COPY src/ src/

# Installe les dépendances dans l'environnement système (pas de venv dans Docker)
RUN uv pip install --system -e .

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["python", "-m", "clicdata_mcp.main"]
