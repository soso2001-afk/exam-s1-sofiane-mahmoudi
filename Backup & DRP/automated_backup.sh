#!/bin/bash
# ============================================================================
# Script de Backup Automatique - DigitalBank France
# Sauvegarde quotidienne de la base de données PostgreSQL
# ============================================================================

set -e

# Configuration
BACKUP_DIR="/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
DB_NAME="digitalbank"
DB_USER="sofia"
DB_HOST="${POSTGRES_HOST:-localhost}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"

# Fichiers de sortie
BACKUP_FILE="${BACKUP_DIR}/digitalbank_backup_${TIMESTAMP}.sql"
BACKUP_COMPRESSED="${BACKUP_DIR}/digitalbank_backup_${TIMESTAMP}.sql.gz"
BACKUP_LOG="${BACKUP_DIR}/backup_log.txt"

# Couleurs pour l'affichage
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# ============================================================================
# Fonctions
# ============================================================================

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "${BACKUP_LOG}"
}

error() {
    echo -e "${RED}[ERREUR]${NC} $1" | tee -a "${BACKUP_LOG}"
}

success() {
    echo -e "${GREEN}[SUCCÈS]${NC} $1" | tee -a "${BACKUP_LOG}"
}

warning() {
    echo -e "${YELLOW}[ATTENTION]${NC} $1" | tee -a "${BACKUP_LOG}"
}

# ============================================================================
# Début du backup
# ============================================================================

log "================================================================"
log "Début du backup automatique - DigitalBank France"
log "================================================================"

# Vérifier que le répertoire de backup existe
if [ ! -d "${BACKUP_DIR}" ]; then
    log "Création du répertoire de backup: ${BACKUP_DIR}"
    mkdir -p "${BACKUP_DIR}"
fi

# Vérifier la connexion à la base de données
log "Vérification de la connexion à PostgreSQL..."
if pg_isready -h "${DB_HOST}" -U "${DB_USER}" -d "${DB_NAME}" > /dev/null 2>&1; then
    success "Connexion à PostgreSQL réussie"
else
    error "Impossible de se connecter à PostgreSQL"
    exit 1
fi

# ============================================================================
# Backup de la base de données
# ============================================================================

log "Début du dump de la base de données ${DB_NAME}..."

if PGPASSWORD="${POSTGRES_PASSWORD}" pg_dump \
    -h "${DB_HOST}" \
    -U "${DB_USER}" \
    -d "${DB_NAME}" \
    -F plain \
    --no-owner \
    --no-acl \
    --verbose \
    > "${BACKUP_FILE}" 2>> "${BACKUP_LOG}"; then
    
    success "Dump de la base de données réussi"
    
    # Taille du fichier
    BACKUP_SIZE=$(du -h "${BACKUP_FILE}" | cut -f1)
    log "Taille du backup: ${BACKUP_SIZE}"
else
    error "Échec du dump de la base de données"
    rm -f "${BACKUP_FILE}"
    exit 1
fi

# ============================================================================
# Compression du backup
# ============================================================================

log "Compression du backup..."

if gzip -c "${BACKUP_FILE}" > "${BACKUP_COMPRESSED}"; then
    success "Compression réussie"
    
    # Taille compressée
    COMPRESSED_SIZE=$(du -h "${BACKUP_COMPRESSED}" | cut -f1)
    log "Taille compressée: ${COMPRESSED_SIZE}"
    
    # Suppression du fichier non compressé
    rm -f "${BACKUP_FILE}"
    log "Fichier non compressé supprimé"
else
    error "Échec de la compression"
    exit 1
fi

# ============================================================================
# Backup des fichiers de configuration RGPD
# ============================================================================

log "Sauvegarde des fichiers RGPD..."

RGPD_BACKUP_DIR="${BACKUP_DIR}/rgpd_${TIMESTAMP}"
mkdir -p "${RGPD_BACKUP_DIR}"

# Copie des fichiers RGPD générés
if [ -d "/app" ]; then
    cp -f /app/rgpd_data_mapping_report.txt "${RGPD_BACKUP_DIR}/" 2>/dev/null || true
    cp -f /app/rgpd_data_mapping.json "${RGPD_BACKUP_DIR}/" 2>/dev/null || true
    success "Fichiers RGPD sauvegardés"
fi

# ============================================================================
# Calcul du checksum
# ============================================================================

log "Calcul du checksum SHA256..."

CHECKSUM=$(sha256sum "${BACKUP_COMPRESSED}" | cut -d' ' -f1)
echo "${CHECKSUM}  $(basename ${BACKUP_COMPRESSED})" > "${BACKUP_COMPRESSED}.sha256"

success "Checksum: ${CHECKSUM}"

# ============================================================================
# Backup des modèles ML
# ============================================================================

log "Sauvegarde des modèles ML..."

ML_BACKUP_DIR="${BACKUP_DIR}/ml_models_${TIMESTAMP}"
mkdir -p "${ML_BACKUP_DIR}"

if [ -d "/models" ]; then
    cp -f /models/*.pkl "${ML_BACKUP_DIR}/" 2>/dev/null || true
    success "Modèles ML sauvegardés"
fi

# ============================================================================
# Nettoyage des anciens backups
# ============================================================================

log "Nettoyage des backups de plus de ${RETENTION_DAYS} jours..."

OLD_BACKUPS=$(find "${BACKUP_DIR}" -name "digitalbank_backup_*.sql.gz" -mtime +${RETENTION_DAYS} 2>/dev/null)

if [ -n "${OLD_BACKUPS}" ]; then
    COUNT=0
    while IFS= read -r file; do
        log "Suppression: $(basename ${file})"
        rm -f "${file}"
        rm -f "${file}.sha256"
        ((COUNT++))
    done <<< "${OLD_BACKUPS}"
    
    success "${COUNT} ancien(s) backup(s) supprimé(s)"
else
    log "Aucun ancien backup à supprimer"
fi

# Nettoyage des anciens dossiers RGPD
find "${BACKUP_DIR}" -type d -name "rgpd_*" -mtime +${RETENTION_DAYS} -exec rm -rf {} \; 2>/dev/null || true
find "${BACKUP_DIR}" -type d -name "ml_models_*" -mtime +${RETENTION_DAYS} -exec rm -rf {} \; 2>/dev/null || true

# ============================================================================
# Statistiques finales
# ============================================================================

TOTAL_BACKUPS=$(find "${BACKUP_DIR}" -name "digitalbank_backup_*.sql.gz" | wc -l)
TOTAL_SIZE=$(du -sh "${BACKUP_DIR}" | cut -f1)

log "================================================================"
log "Statistiques des backups:"
log "  - Nombre total de backups: ${TOTAL_BACKUPS}"
log "  - Espace total utilisé: ${TOTAL_SIZE}"
log "  - Backup le plus récent: $(basename ${BACKUP_COMPRESSED})"
log "  - Checksum: ${CHECKSUM}"
log "================================================================"

success "Backup automatique terminé avec succès"

# ============================================================================
# Notification (optionnel)
# ============================================================================

# Envoyer un email de notification si configuré
if [ -n "${NOTIFICATION_EMAIL}" ]; then
    echo "Backup DigitalBank réussi - ${TIMESTAMP}" | \
    mail -s "Backup Database Success" "${NOTIFICATION_EMAIL}"
fi

# ============================================================================
# Générer un rapport JSON
# ============================================================================

cat > "${BACKUP_DIR}/backup_report_${TIMESTAMP}.json" <<EOF
{
  "timestamp": "${TIMESTAMP}",
  "database": "${DB_NAME}",
  "backup_file": "$(basename ${BACKUP_COMPRESSED})",
  "original_size": "${BACKUP_SIZE}",
  "compressed_size": "${COMPRESSED_SIZE}",
  "checksum": "${CHECKSUM}",
  "retention_days": ${RETENTION_DAYS},
  "total_backups": ${TOTAL_BACKUPS},
  "status": "success"
}
EOF

log "Rapport JSON généré: backup_report_${TIMESTAMP}.json"

exit 0
