FROM python:3.12.8-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY requirements.txt .

# git is used by updater.py; gcc is only needed to build tgcrypto/uvloop
# when no wheel is available (removed again after pip install)
RUN apt-get update \
    && apt-get install -y --no-install-recommends git gcc libc6-dev \
    && pip install --no-cache-dir -r requirements.txt \
    && apt-get purge -y --auto-remove gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 app

COPY --chown=app:app . .

RUN chmod +x start.sh

USER app

CMD ["./start.sh"]
