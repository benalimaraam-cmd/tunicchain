# Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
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
# Pipfile.lock fige les versions exactes -> meme environnement sur les 5 machines.
# --deploy : echoue si le lock n'est plus a jour ; --dev : inclut pytest (tests dans le conteneur).
COPY Pipfile Pipfile.lock ./
RUN pipenv install --system --deploy --dev

# Code du projet
COPY . .

EXPOSE 8000 50051

# Par défaut : serveur Django ASGI. docker-compose surcharge la commande par service.
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]
