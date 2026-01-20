# 🚀 DigitalBank France - Guide Docker

## Démarrage Rapide (3 commandes)

```bash
# 1. Cloner/extraire le projet
cd exam-s1/

# 2. Lancer TOUT le projet
docker-compose up -d

# 3. Vérifier (attendre 30 secondes)
docker exec digitalbank-postgres python3 /app/verify_exam.py
```

✅ **C'EST TOUT !** Le projet complet est opérationnel.

---

## Services Déployés

| Service                 | Description                      | Port | Status     |
| ----------------------- | -------------------------------- | ---- | ---------- |
| **digitalbank-db**      | PostgreSQL 18.1 + pgcrypto       | 5432 | 🟢 Running |
| **digitalbank-backup**  | Backup automatique (2h/jour)     | -    | 🟢 Running |
| **digitalbank-ml**      | Machine Learning Fraud Detection | -    | 🟢 Running |
| **digitalbank-monitor** | Monitoring & Tests (1h)          | -    | 🟢 Running |

---

## Architecture

```
┌──────────────────────────────────────────────┐
│          digitalbank-network                 │
│           (172.20.0.0/16)                    │
├──────────────────────────────────────────────┤
│                                              │
│  PostgreSQL DB  →  ML Service  →  Monitor   │
│       ↓                                      │
│  Backup Service                              │
│                                              │
└──────────────────────────────────────────────┘
        │              │              │
        ▼              ▼              ▼
   postgres-data  postgres-backup  ml-models
    (Volume)       (Volume)       (Volume)
```

---

## Vérification Partie par Partie

### Partie 1 - PostgreSQL

```bash
docker exec digitalbank-postgres psql -U sofia -d digitalbank -c "\dt"
```

✅ **Attendu:** 10 tables, 13 clients, 30 transactions

### Partie 2 - Chiffrement

```bash
docker exec digitalbank-postgres psql -U sofia -d digitalbank \
  -c "SELECT COUNT(*) FROM customers WHERE email_encrypted IS NOT NULL;"
```

✅ **Attendu:** 13 emails chiffrés (100%)

### Partie 3 - RBAC

```bash
docker exec digitalbank-postgres psql -U sofia -d postgres -c "\du"
```

✅ **Attendu:** 5 rôles (db_admin, db_analyst, db_auditor, db_developer, db_readonly)

### Partie 4 - Analyse Logs

```bash
docker exec digitalbank-postgres python3 /app/analyze_logs.py
```

✅ **Attendu:** 1 IP suspecte (203.0.113.42 - HIGH)

### Partie 5 - Machine Learning

```bash
docker exec digitalbank-ml python3 /app/fraud_detection_ml.py
```

✅ **Attendu:** 100% accuracy, 50k transactions

### Partie 6 - Réseau

```bash
docker network inspect digitalbank_digitalbank-network
```

✅ **Attendu:** Réseau isolé 172.20.0.0/16

### Partie 7 - RGPD

```bash
docker exec digitalbank-postgres python3 /app/verify_rgpd.py
```

✅ **Attendu:** 88% conformité, 10 articles implémentés

### Partie 8 - Backup/DRP

```bash
docker exec digitalbank-backup ls -lh /backups/
```

✅ **Attendu:** Backups quotidiens, rétention 30 jours

---

## Test Complet (1 commande)

```bash
docker exec digitalbank-postgres python3 /app/verify_exam.py
```

**Score attendu:** 270/280 (96%)

---

## Gestion des Backups

### Lister les backups

```bash
docker exec digitalbank-backup /scripts/restore_database.sh -l
```

### Créer un backup manuel

```bash
docker exec digitalbank-backup /scripts/automated_backup.sh
```

### Restaurer le backup le plus récent

```bash
docker exec digitalbank-backup /scripts/restore_database.sh -a
```

### Restaurer un backup spécifique

```bash
docker exec digitalbank-backup /scripts/restore_database.sh \
  -f digitalbank_backup_20260120_020000.sql.gz
```

---

## Accès Direct à PostgreSQL

```bash
# Connexion interactive
docker exec -it digitalbank-postgres psql -U sofia -d digitalbank

# Commandes SQL utiles
\dt                           # Lister les tables
\dv                           # Lister les vues
\du                           # Lister les rôles

SELECT * FROM customers_decrypted LIMIT 5;
SELECT * FROM rgpd_compliance_stats;
\q                            # Quitter
```

---

## Logs et Monitoring

### Logs en temps réel

```bash
# Tous les services
docker-compose logs -f

# PostgreSQL uniquement
docker-compose logs -f digitalbank-db

# Backup uniquement
docker-compose logs -f digitalbank-backup

# ML uniquement
docker-compose logs -f digitalbank-ml
```

### État des services

```bash
docker-compose ps
```

### Ressources utilisées

```bash
docker stats
```

---

## Gestion du Projet

### Redémarrer tout

```bash
docker-compose restart
```

### Redémarrer un service

```bash
docker-compose restart digitalbank-db
```

### Arrêter tout

```bash
docker-compose down
```

### Arrêter et supprimer volumes

```bash
docker-compose down -v
```

### Reconstruire les images

```bash
docker-compose build --no-cache
docker-compose up -d
```

### Nettoyage complet

```bash
docker-compose down -v
docker system prune -a -f --volumes
```

---

## Dépannage

### PostgreSQL ne démarre pas

```bash
# Voir les logs
docker-compose logs digitalbank-db

# Vérifier le healthcheck
docker inspect digitalbank-postgres | grep Health

# Redémarrer
docker-compose restart digitalbank-db
```

### Port 5432 déjà utilisé

**Solution:** Modifier `docker-compose.yml`

```yaml
ports:
  - "15432:5432" # Changer 5432 en 15432
```

### Données manquantes après restauration

```bash
# Restaurer depuis backup
docker exec digitalbank-backup /scripts/restore_database.sh -a

# Vérifier les tables
docker exec digitalbank-postgres psql -U sofia -d digitalbank -c "\dt"
```

### Permissions denied sur les scripts

```bash
chmod +x *.sh
docker-compose restart
```

---

## Variables d'Environnement

| Variable                | Valeur           | Description            |
| ----------------------- | ---------------- | ---------------------- |
| `POSTGRES_DB`           | digitalbank      | Nom de la base         |
| `POSTGRES_USER`         | sofia            | Utilisateur PostgreSQL |
| `POSTGRES_PASSWORD`     | DigitalBank2026! | Mot de passe           |
| `BACKUP_SCHEDULE`       | 0 2 \* \* \*     | Cron: 2h du matin      |
| `BACKUP_RETENTION_DAYS` | 30               | Rétention en jours     |

---

## Volumes Docker

| Volume             | Contenu                | Taille estimée |
| ------------------ | ---------------------- | -------------- |
| `postgres-data`    | Données PostgreSQL     | ~100 MB        |
| `postgres-backups` | Sauvegardes (30 jours) | ~250 MB        |
| `ml-models`        | Modèles ML             | ~2 MB          |

### Localisation des volumes

```bash
docker volume inspect digitalbank_postgres-data
docker volume inspect digitalbank_postgres-backups
```

### Sauvegarder les volumes

```bash
docker run --rm \
  -v digitalbank_postgres-data:/source \
  -v $(pwd):/backup \
  alpine tar czf /backup/postgres-data.tar.gz -C /source .
```

---

## Sécurité

### Ports exposés

- **5432** : PostgreSQL (localhost uniquement)

### Réseau

- **Réseau isolé** : digitalbank-network
- **Subnet** : 172.20.0.0/16
- **Driver** : bridge

### Healthchecks

- **Intervalle** : 30 secondes
- **Timeout** : 10 secondes
- **Retries** : 3-5 fois

---

## Menu Interactif

Pour un menu interactif complet :

```bash
chmod +x quick_start.sh
./quick_start.sh
```

**Menu :**

1. 🚀 Démarrer TOUT le projet
2. 📊 Vérifier parties individuellement
3. 🔄 Restaurer backup
4. 🧪 Tests automatiques
5. 📋 Logs
6. 🛑 Arrêter
7. 🗑️ Nettoyer
8. ❓ Aide

---

## Documentation Complète

- **README_PROGRESSION.md** : Documentation exhaustive (76 KB)
- **RECAP_COMPLET.txt** : Résumé technique
- **DRP_PLAN_REPRISE.txt** : Plan de reprise d'activité
- **GUIDE_PROFESSEUR.txt** : Guide de vérification complet

---

## Exigences Système

**Minimum :**

- Docker 20.10+
- Docker Compose 1.29+
- 4 GB RAM
- 5 GB espace disque

**Recommandé :**

- Docker 24.0+
- Docker Compose 2.0+
- 8 GB RAM
- 10 GB espace disque

---

## Support

**Étudiant :** Sofia  
**Email :** sofia@digitalbank.fr  
**Projet :** EXAMEN-S1 DigitalBank France  
**Date :** Janvier 2026

---

## Licence

© 2026 DigitalBank France - Projet d'étude
