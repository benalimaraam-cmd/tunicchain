FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dépendances système (psycopg, compilation grpc, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# Dépendances Python via Pipenv (source de vérité du projet).
# --system : installe dans le Python de l'image (pas de virtualenv imbriqué).
RUN pip install --no-cache-dir pipenv
COPY Pipfile ./
RUN pipenv install --system

# Code du projet
COPY . .

EXPOSE 8000 50051

# Par défaut : serveur Django ASGI. docker-compose surcharge la commande par service.
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]
