FROM python:3.12-slim-bookworm

LABEL org.opencontainers.image.title="Dashboard Pacto pelo Piauí" \
      org.opencontainers.image.description="Ranking municipal com interface e relatórios PDF/PNG locais"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PLAYWRIGHT_BROWSERS_PATH=/opt/playwright \
    HOME=/home/pacto \
    TZ=America/Fortaleza \
    DATABASE_URL=sqlite:////app/data/app.db

WORKDIR /app
COPY requirements.lock ./

# O exportador usa Chromium headless; fontes, CSS e logos pertencem à aplicação.
RUN python -m pip install --no-cache-dir -r requirements.lock \
    && python -m pip check \
    && python -m playwright install --with-deps --only-shell chromium \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 pacto \
    && useradd --uid 10001 --gid pacto --create-home pacto \
    && mkdir -p /app/data \
    && chown pacto:pacto /app/data \
    && chmod -R a+rX /opt/playwright

# Inclui templates compartilhados, Tailwind compilado, fontes/licenças e logo transparente.
COPY --chown=pacto:pacto app/ ./app/
USER pacto:pacto
EXPOSE 8000
STOPSIGNAL SIGTERM
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=3).close()"]
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
