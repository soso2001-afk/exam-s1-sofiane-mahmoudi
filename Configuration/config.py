# ============================================================================
# Configuration Database - Portable
# Ce fichier charge les variables d'environnement
# ============================================================================

import os
from pathlib import Path

# Charger les variables d'environnement depuis .env si présent
def load_env():
    """Charge le fichier .env s'il existe"""
    env_file = Path(__file__).parent / '.env'
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ.setdefault(key.strip(), value.strip())

# Charger automatiquement
load_env()

# Configuration base de données (portable)
DB_CONFIG = {
    'dbname': os.getenv('POSTGRES_DB', 'digitalbank'),
    'user': os.getenv('POSTGRES_USER', 'sofia'),
    'password': os.getenv('POSTGRES_PASSWORD', ''),
    'host': os.getenv('POSTGRES_HOST', 'localhost'),
    'port': os.getenv('POSTGRES_PORT', '5432')
}

# Clé de chiffrement
ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY', 'DigitalBank_SecretKey_2025!@#$%')

# Autres configurations
APP_ENV = os.getenv('APP_ENV', 'production')
DEBUG = os.getenv('DEBUG', 'false').lower() == 'true'
