# Étape 1 : compiler l'interface React
FROM node:24-slim AS frontend
WORKDIR /build/app
COPY app/package.json app/package-lock.json ./
RUN npm ci
COPY app/ ./
# L'interface importe les fiches de lettres depuis ../corpus
COPY corpus/ /build/corpus/
RUN npm run build

# Étape 2 : API FastAPI, qui sert aussi l'interface compilée
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TF_CPP_MIN_LOG_LEVEL=2 \
    SIGN_LETTER_ACCOUNT_DB=/accounts/accounts.sqlite3

# Bibliothèques système d'OpenCV et de MediaPipe (dépôts en HTTPS : certains réseaux bloquent apt en HTTP)
RUN sed -i 's|http://|https://|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libegl1 libgles2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/sign-letter
COPY requirements-docker.txt ./
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY corpus/ corpus/
COPY data/ data/
COPY models/ models/
COPY src/ src/
COPY api/ api/
COPY --from=frontend /build/app/dist app/dist

# L'application ne tourne pas en root ; seul /accounts est modifiable
RUN useradd --create-home signletter && install -d -o signletter /accounts
USER signletter
VOLUME /accounts

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
