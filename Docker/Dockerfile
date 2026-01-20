# ============================================================================
# Dockerfile - DigitalBank France
# PostgreSQL 18.1 avec données chiffrées et sécurité
# ============================================================================

FROM postgres:18.1

# Métadonnées
LABEL maintainer="Sofia <sofia@digitalbank.fr>"
LABEL description="DigitalBank France - Base de données sécurisée avec chiffrement pgcrypto"
LABEL version="1.0"

# Variables d'environnement
ENV POSTGRES_DB=digitalbank
ENV POSTGRES_USER=sofia
ENV POSTGRES_PASSWORD=DigitalBank2026!
ENV PGDATA=/var/lib/postgresql/data/pgdata

# Installation des dépendances
RUN apt-get update && apt-get install -y \
    postgresql-contrib \
    python3 \
    python3-pip \
    python3-venv \
    python3-dev \
    gcc \
    build-essential \
    cron \
    curl \
    vim \
    && rm -rf /var/lib/apt/lists/*

# Création des répertoires
RUN mkdir -p /docker-entrypoint-initdb.d \
    && mkdir -p /backups \
    && mkdir -p /scripts \
    && mkdir -p /app

# Copie des fichiers SQL d'initialisation
COPY ["Base de données/digitalbank_backup_20251208.sql", "/docker-entrypoint-initdb.d/01-restore.sql"]
COPY ["Base de données/encryption_implementation.sql", "/docker-entrypoint-initdb.d/02-encryption.sql"]
COPY ["Base de données/rbac_implementation.sql", "/docker-entrypoint-initdb.d/03-rbac.sql"]
COPY ["Base de données/rgpd_compliance.sql", "/docker-entrypoint-initdb.d/04-rgpd.sql"]

# Copie des fichiers SQL aussi dans /app pour vérification
COPY ["Base de données/*.sql", "/app/"]

# Copie des scripts Python
COPY ["Scripts Python/*.py", "/app/"]
COPY ["Configuration/requirements.txt", "/app/"]

# Copie de la documentation dans /app
COPY ["Documentation/*.md", "/app/"]
COPY ["Documentation/*.txt", "/app/"]

# Copie des scripts de backup
COPY ["Backup & DRP/automated_backup.sh", "/scripts/"]
COPY ["Backup & DRP/restore_database.sh", "/scripts/"]

# Permissions
RUN chmod +x /scripts/*.sh

# Installation des dépendances Python
WORKDIR /app
RUN pip3 install --break-system-packages --no-cache-dir -r requirements.txt

# Configuration PostgreSQL pour la sécurité
RUN echo "# DigitalBank Security Settings" >> /usr/share/postgresql/postgresql.conf.sample \
    && echo "ssl = off" >> /usr/share/postgresql/postgresql.conf.sample \
    && echo "listen_addresses = '*'" >> /usr/share/postgresql/postgresql.conf.sample \
    && echo "max_connections = 100" >> /usr/share/postgresql/postgresql.conf.sample \
    && echo "shared_buffers = 256MB" >> /usr/share/postgresql/postgresql.conf.sample \
    && echo "logging_collector = on" >> /usr/share/postgresql/postgresql.conf.sample \
    && echo "log_directory = 'log'" >> /usr/share/postgresql/postgresql.conf.sample \
    && echo "log_filename = 'postgresql-%Y-%m-%d.log'" >> /usr/share/postgresql/postgresql.conf.sample \
    && echo "log_statement = 'all'" >> /usr/share/postgresql/postgresql.conf.sample

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD pg_isready -U postgres -d digitalbank || exit 1

# Exposition du port PostgreSQL
EXPOSE 5432

# Volume pour les données et backups
VOLUME ["/var/lib/postgresql/data", "/backups"]

# Point d'entrée
CMD ["postgres"]
