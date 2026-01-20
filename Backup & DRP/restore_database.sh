#!/bin/bash
# ============================================================================
# Script de Restauration - DigitalBank France
# Restauration depuis un backup avec vérification d'intégrité
# ============================================================================

set -e

# Configuration
BACKUP_DIR="/backups"
DB_NAME="digitalbank"
DB_USER="sofia"
DB_HOST="${POSTGRES_HOST:-localhost}"

# Couleurs
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

# ============================================================================
# Fonctions
# ============================================================================

log() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

success() {
    echo -e "${GREEN}[SUCCÈS]${NC} $1"
}

error() {
    echo -e "${RED}[ERREUR]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[ATTENTION]${NC} $1"
}

# ============================================================================
# Affichage de l'aide
# ============================================================================

show_help() {
    cat << EOF
Usage: $0 [OPTIONS]

Options:
    -f FILE         Fichier de backup à restaurer
    -l              Lister les backups disponibles
    -a              Restaurer le backup le plus récent (automatique)
    -h              Afficher cette aide

Exemples:
    $0 -l                                           # Lister les backups
    $0 -a                                           # Restaurer le plus récent
    $0 -f digitalbank_backup_20260120_020000.sql.gz # Restaurer un fichier spécifique

EOF
    exit 0
}

# ============================================================================
# Lister les backups disponibles
# ============================================================================

list_backups() {
    log "Backups disponibles dans ${BACKUP_DIR}:"
    echo ""
    
    if [ ! -d "${BACKUP_DIR}" ]; then
        error "Répertoire de backup introuvable: ${BACKUP_DIR}"
        exit 1
    fi
    
    BACKUPS=$(find "${BACKUP_DIR}" -name "digitalbank_backup_*.sql.gz" -type f | sort -r)
    
    if [ -z "${BACKUPS}" ]; then
        warning "Aucun backup trouvé"
        exit 0
    fi
    
    echo "────────────────────────────────────────────────────────────────────────────"
    printf "%-40s %-15s %-20s\n" "FICHIER" "TAILLE" "DATE"
    echo "────────────────────────────────────────────────────────────────────────────"
    
    while IFS= read -r backup; do
        FILENAME=$(basename "${backup}")
        SIZE=$(du -h "${backup}" | cut -f1)
        DATE=$(stat -c %y "${backup}" 2>/dev/null || stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "${backup}" 2>/dev/null || echo "N/A")
        
        printf "%-40s %-15s %-20s\n" "${FILENAME}" "${SIZE}" "${DATE}"
        
        # Vérifier si le checksum existe
        if [ -f "${backup}.sha256" ]; then
            echo "  └─ Checksum: $(cat ${backup}.sha256 | cut -d' ' -f1)"
        fi
    done <<< "${BACKUPS}"
    
    echo "────────────────────────────────────────────────────────────────────────────"
    
    TOTAL=$(echo "${BACKUPS}" | wc -l)
    log "Total: ${TOTAL} backup(s) disponible(s)"
}

# ============================================================================
# Vérifier l'intégrité du backup
# ============================================================================

verify_backup() {
    local backup_file="$1"
    
    log "Vérification de l'intégrité du backup..."
    
    # Vérifier que le fichier existe
    if [ ! -f "${backup_file}" ]; then
        error "Fichier de backup introuvable: ${backup_file}"
        return 1
    fi
    
    # Vérifier le checksum si disponible
    if [ -f "${backup_file}.sha256" ]; then
        log "Vérification du checksum SHA256..."
        
        EXPECTED_CHECKSUM=$(cat "${backup_file}.sha256" | cut -d' ' -f1)
        ACTUAL_CHECKSUM=$(sha256sum "${backup_file}" | cut -d' ' -f1)
        
        if [ "${EXPECTED_CHECKSUM}" = "${ACTUAL_CHECKSUM}" ]; then
            success "Checksum valide: ${ACTUAL_CHECKSUM}"
        else
            error "Checksum invalide!"
            error "  Attendu: ${EXPECTED_CHECKSUM}"
            error "  Obtenu:  ${ACTUAL_CHECKSUM}"
            return 1
        fi
    else
        warning "Pas de fichier checksum - vérification ignorée"
    fi
    
    # Vérifier que le fichier est un gzip valide
    if gzip -t "${backup_file}" 2>/dev/null; then
        success "Fichier gzip valide"
    else
        error "Fichier gzip corrompu"
        return 1
    fi
    
    return 0
}

# ============================================================================
# Restaurer le backup
# ============================================================================

restore_backup() {
    local backup_file="$1"
    
    log "================================================================"
    log "Restauration du backup - DigitalBank France"
    log "================================================================"
    
    # Vérifier l'intégrité
    if ! verify_backup "${backup_file}"; then
        error "Échec de la vérification du backup"
        exit 1
    fi
    
    # Confirmation
    warning "Cette opération va SUPPRIMER toutes les données actuelles!"
    read -p "Êtes-vous sûr de vouloir continuer? (oui/non): " confirmation
    
    if [ "${confirmation}" != "oui" ]; then
        log "Restauration annulée par l'utilisateur"
        exit 0
    fi
    
    # Vérifier la connexion
    log "Vérification de la connexion à PostgreSQL..."
    if ! pg_isready -h "${DB_HOST}" -U "${DB_USER}" > /dev/null 2>&1; then
        error "Impossible de se connecter à PostgreSQL"
        exit 1
    fi
    
    # Terminer les connexions existantes
    log "Fermeture des connexions actives..."
    PGPASSWORD="${POSTGRES_PASSWORD}" psql -h "${DB_HOST}" -U "${DB_USER}" -d postgres -c \
        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '${DB_NAME}' AND pid <> pg_backend_pid();" \
        > /dev/null 2>&1 || true
    
    # Supprimer la base de données existante
    log "Suppression de la base de données existante..."
    PGPASSWORD="${POSTGRES_PASSWORD}" dropdb -h "${DB_HOST}" -U "${DB_USER}" --if-exists "${DB_NAME}"
    success "Base de données supprimée"
    
    # Recréer la base de données
    log "Création d'une nouvelle base de données..."
    PGPASSWORD="${POSTGRES_PASSWORD}" createdb -h "${DB_HOST}" -U "${DB_USER}" "${DB_NAME}"
    success "Base de données créée"
    
    # Restaurer depuis le backup
    log "Restauration des données depuis le backup..."
    log "Fichier: $(basename ${backup_file})"
    
    if gunzip -c "${backup_file}" | \
       PGPASSWORD="${POSTGRES_PASSWORD}" psql -h "${DB_HOST}" -U "${DB_USER}" -d "${DB_NAME}" \
       > /dev/null 2>&1; then
        success "Données restaurées avec succès"
    else
        error "Échec de la restauration"
        exit 1
    fi
    
    # Vérification post-restauration
    log "Vérification post-restauration..."
    
    TABLE_COUNT=$(PGPASSWORD="${POSTGRES_PASSWORD}" psql -h "${DB_HOST}" -U "${DB_USER}" -d "${DB_NAME}" -t -c \
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';" | tr -d ' ')
    
    log "Tables restaurées: ${TABLE_COUNT}"
    
    CUSTOMER_COUNT=$(PGPASSWORD="${POSTGRES_PASSWORD}" psql -h "${DB_HOST}" -U "${DB_USER}" -d "${DB_NAME}" -t -c \
        "SELECT COUNT(*) FROM customers;" 2>/dev/null | tr -d ' ' || echo "0")
    
    log "Clients dans la base: ${CUSTOMER_COUNT}"
    
    # Générer un rapport de restauration
    RESTORE_TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
    cat > "${BACKUP_DIR}/restore_report_${RESTORE_TIMESTAMP}.txt" <<EOF
================================================================
Rapport de Restauration - DigitalBank France
================================================================

Date de restauration: $(date '+%Y-%m-%d %H:%M:%S')
Fichier source: $(basename ${backup_file})
Taille du backup: $(du -h ${backup_file} | cut -f1)
Checksum: $(cat ${backup_file}.sha256 2>/dev/null | cut -d' ' -f1 || echo "N/A")

Résultats:
  - Tables restaurées: ${TABLE_COUNT}
  - Clients: ${CUSTOMER_COUNT}
  - Statut: SUCCÈS

Base de données: ${DB_NAME}
Serveur: ${DB_HOST}
Utilisateur: ${DB_USER}

================================================================
EOF
    
    log "================================================================"
    success "Restauration terminée avec succès!"
    log "================================================================"
    log "Rapport sauvegardé: restore_report_${RESTORE_TIMESTAMP}.txt"
}

# ============================================================================
# Main
# ============================================================================

# Vérifier les arguments
if [ $# -eq 0 ]; then
    show_help
fi

# Parser les options
while getopts "f:lah" opt; do
    case ${opt} in
        f)
            BACKUP_FILE="${BACKUP_DIR}/${OPTARG}"
            restore_backup "${BACKUP_FILE}"
            exit 0
            ;;
        l)
            list_backups
            exit 0
            ;;
        a)
            # Trouver le backup le plus récent
            LATEST_BACKUP=$(find "${BACKUP_DIR}" -name "digitalbank_backup_*.sql.gz" -type f | sort -r | head -n 1)
            if [ -z "${LATEST_BACKUP}" ]; then
                error "Aucun backup trouvé"
                exit 1
            fi
            log "Backup le plus récent: $(basename ${LATEST_BACKUP})"
            restore_backup "${LATEST_BACKUP}"
            exit 0
            ;;
        h)
            show_help
            ;;
        \?)
            error "Option invalide: -${OPTARG}"
            show_help
            ;;
    esac
done

show_help
