# ============================================================================
# Dockerfile ML - DigitalBank France
# Service de détection de fraude par Machine Learning
# ============================================================================

FROM python:3.10-slim

LABEL maintainer="Sofia <sofia@digitalbank.fr>"
LABEL description="DigitalBank ML Fraud Detection Service"
LABEL version="1.0"

# Installation des dépendances système
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Création des répertoires
WORKDIR /app
RUN mkdir -p /models

# Copie des fichiers
COPY ["Configuration/requirements.txt", "."]
COPY ["Scripts Python/fraud_detection_ml.py", "."]
COPY ["Scripts Python/predict_fraud.py", "."]

# Installation des dépendances Python
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Variables d'environnement
ENV PYTHONUNBUFFERED=1
ENV MODEL_PATH=/models

# Healthcheck
HEALTHCHECK --interval=60s --timeout=10s --start-period=30s --retries=3 \
    CMD python3 -c "import sys; sys.exit(0)" || exit 1

# Exposition du port si API (optionnel)
# EXPOSE 8000

# Commande par défaut
CMD ["python3", "predict_fraud.py"]
