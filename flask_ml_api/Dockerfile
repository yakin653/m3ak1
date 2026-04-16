# Image prête à l'emploi : copier le dossier flask_ml_api et lancer : docker build -t ml-api . && docker run -p 5000:5000 ml-api
FROM python:3.11-slim-bookworm

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PORT=5000

# Dépendances système utiles pour certaines roues (numpy / tf)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY modeles ./modeles

EXPOSE 5000

# Render / Heroku injectent PORT ; par défaut 5000 en local
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 2 --threads 2 --timeout 120 app:app"]
