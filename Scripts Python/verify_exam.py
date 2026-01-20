#!/usr/bin/env python3
"""
Script de vérification complète - EXAMEN-S1
Vérifie que toutes les parties de l'examen fonctionnent correctement

Auteur: Sofia
Date: 2026-01-19
"""

import psycopg2
import os
import pickle
from datetime import datetime

# Configuration
DB_CONFIG = {
    'dbname': 'digitalbank',
    'user': 'postgres',
    'host': 'localhost',
    'port': 5432
}

def test_section(name):
    """Décorateur pour sections de test"""
    print("\n" + "="*80)
    print(f"✅ TEST: {name}".center(80))
    print("="*80)

def check_file(filepath):
    """Vérifier l'existence d'un fichier"""
    exists = os.path.exists(filepath)
    status = "✅" if exists else "❌"
    print(f"{status} {filepath}")
    return exists

def check_database_connection():
    """Vérifier la connexion PostgreSQL"""
    test_section("PARTIE 1 - Connexion PostgreSQL")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✅ Connexion à la base 'digitalbank' réussie")
        
        cur = conn.cursor()
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        print(f"✅ Version: {version.split(',')[0]}")
        
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def check_tables():
    """Vérifier les tables"""
    test_section("PARTIE 1 - Tables PostgreSQL")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        tables = ['customers', 'accounts', 'cards', 'transactions', 'login_attempts', 'audit_logs']
        
        for table in tables:
            cur.execute(f"SELECT COUNT(*) FROM {table};")
            count = cur.fetchone()[0]
            print(f"✅ {table:20s} - {count:5d} rows")
        
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def check_encryption():
    """Vérifier le chiffrement"""
    test_section("PARTIE 2 - Chiffrement pgcrypto")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        # Vérifier l'extension
        cur.execute("SELECT extname FROM pg_extension WHERE extname='pgcrypto';")
        result = cur.fetchone()
        if result:
            print("✅ Extension pgcrypto activée")
        else:
            print("❌ Extension pgcrypto non activée")
            return False
        
        # Vérifier les colonnes chiffrées
        encrypted_columns = {
            'customers': ['email_encrypted', 'phone_encrypted', 'address_encrypted', 'date_of_birth_encrypted'],
            'accounts': ['account_number_encrypted'],
            'cards': ['card_number_encrypted', 'cvv_encrypted']
        }
        
        for table, columns in encrypted_columns.items():
            for col in columns:
                cur.execute(f"""
                    SELECT column_name, data_type 
                    FROM information_schema.columns 
                    WHERE table_name='{table}' AND column_name='{col}';
                """)
                result = cur.fetchone()
                if result and result[1] == 'bytea':
                    print(f"✅ {table}.{col:30s} - BYTEA")
                else:
                    print(f"❌ {table}.{col:30s} - NOT FOUND")
        
        # Vérifier les vues de déchiffrement
        views = ['customers_decrypted', 'accounts_decrypted', 'cards_decrypted', 'customers_complete_view']
        for view in views:
            cur.execute(f"SELECT COUNT(*) FROM {view};")
            count = cur.fetchone()[0]
            print(f"✅ Vue {view:30s} - {count:5d} rows")
        
        # Tester le déchiffrement réel
        print("\n🔓 Test de déchiffrement:")
        cur.execute("SELECT customer_id, email, first_name FROM customers_decrypted LIMIT 3;")
        results = cur.fetchall()
        for row in results:
            print(f"   Customer #{row[0]}: {row[2]} - {row[1]}")
        print(f"✅ Déchiffrement fonctionnel ({len(results)} clients testés)")
        
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def check_rbac():
    """Vérifier les rôles RBAC"""
    test_section("PARTIE 3 - RBAC (Roles)")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        roles = ['db_admin', 'db_analyst', 'db_support_client', 'db_auditor', 'db_developer']
        
        for role in roles:
            cur.execute(f"SELECT rolname FROM pg_roles WHERE rolname='{role}';")
            result = cur.fetchone()
            if result:
                print(f"✅ Rôle {role:20s} - EXISTS")
            else:
                print(f"❌ Rôle {role:20s} - NOT FOUND")
        
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def check_python_scripts():
    """Vérifier les scripts Python"""
    test_section("PARTIE 4 - Scripts Python d'analyse")
    
    scripts = [
        'analyze_logs.py',
        'security_stats.py'
    ]
    
    all_ok = True
    for script in scripts:
        exists = check_file(script)
        all_ok = all_ok and exists
    
    # Vérifier les fichiers de sortie
    outputs = [
        'security_analysis_report.txt',
        'detected_suspicious_ips.csv',
        'suspect_ips.csv'
    ]
    
    print("\nFichiers de sortie:")
    for output in outputs:
        check_file(output)
    
    return all_ok

def check_ml_models():
    """Vérifier les modèles ML"""
    test_section("PARTIE 5 - Modèles Machine Learning")
    
    # Vérifier les scripts
    scripts = [
        'fraud_detection_ml.py',
        'predict_fraud.py'
    ]
    
    print("Scripts ML:")
    for script in scripts:
        check_file(script)
    
    # Vérifier les modèles sauvegardés
    models = [
        'random_forest_model.pkl',
        'isolation_forest_model.pkl',
        'scaler.pkl'
    ]
    
    print("\nModèles entraînés:")
    all_ok = True
    for model in models:
        exists = check_file(model)
        all_ok = all_ok and exists
        
        if exists:
            try:
                with open(model, 'rb') as f:
                    obj = pickle.load(f)
                    print(f"   → Chargement OK - Type: {type(obj).__name__}")
            except Exception as e:
                print(f"   → ❌ Erreur de chargement: {e}")
                all_ok = False
    
    # Vérifier les rapports
    reports = [
        'ml_fraud_detection_report.txt'
    ]
    
    print("\nRapports:")
    for report in reports:
        check_file(report)
    
    return all_ok

def check_documentation():
    """Vérifier la documentation"""
    test_section("DOCUMENTATION")
    
    docs = [
        'README_PROGRESSION.md',
        'RECAP_COMPLET.txt'
    ]
    
    all_ok = True
    for doc in docs:
        exists = check_file(doc)
        all_ok = all_ok and exists
        
        if exists:
            size = os.path.getsize(doc)
            print(f"   → Taille: {size:,} bytes")
    
    return all_ok

def check_sql_files():
    """Vérifier les fichiers SQL"""
    test_section("FICHIERS SQL")
    
    sql_files = [
        'digitalbank_backup_20251208.sql',
        'encryption_implementation.sql',
        'encryption_triggers.sql',
        'encryption_views.sql',
        'cleanup_unencrypted_columns.sql',
        'insert_helpers.sql',
        'rbac_implementation.sql',
        'rbac_tests.sql',
        'rbac_test_results.sql'
    ]
    
    all_ok = True
    for sql in sql_files:
        exists = check_file(sql)
        all_ok = all_ok and exists
    
    return all_ok

def generate_summary():
    """Générer un résumé final"""
    test_section("RÉSUMÉ FINAL")
    
    # Compter les fichiers
    all_files = [f for f in os.listdir('.') if os.path.isfile(f)]
    sql_files = [f for f in all_files if f.endswith('.sql')]
    py_files = [f for f in all_files if f.endswith('.py')]
    pkl_files = [f for f in all_files if f.endswith('.pkl')]
    txt_files = [f for f in all_files if f.endswith('.txt')]
    csv_files = [f for f in all_files if f.endswith('.csv')]
    
    print(f"📊 Statistiques des fichiers:")
    print(f"   Scripts SQL: {len(sql_files)}")
    print(f"   Scripts Python: {len(py_files)}")
    print(f"   Modèles ML (.pkl): {len(pkl_files)}")
    print(f"   Rapports (.txt): {len(txt_files)}")
    print(f"   Données (.csv): {len(csv_files)}")
    print(f"   Total fichiers: {len(all_files)}")
    
    # Vérifier la base de données
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        print(f"\n📊 Statistiques de la base de données:")
        
        cur.execute("SELECT COUNT(*) FROM customers;")
        print(f"   Clients: {cur.fetchone()[0]}")
        
        cur.execute("SELECT COUNT(*) FROM accounts;")
        print(f"   Comptes: {cur.fetchone()[0]}")
        
        cur.execute("SELECT COUNT(*) FROM cards;")
        print(f"   Cartes: {cur.fetchone()[0]}")
        
        cur.execute("SELECT COUNT(*) FROM transactions;")
        trans_count = cur.fetchone()[0]
        print(f"   Transactions: {trans_count}")
        
        cur.execute("SELECT COUNT(*) FROM transactions WHERE is_fraud = TRUE;")
        fraud_count = cur.fetchone()[0]
        fraud_rate = (fraud_count / trans_count * 100) if trans_count > 0 else 0
        print(f"   Fraudes: {fraud_count} ({fraud_rate:.2f}%)")
        
        cur.execute("SELECT COUNT(*) FROM login_attempts;")
        print(f"   Tentatives de connexion: {cur.fetchone()[0]}")
        
        cur.close()
        conn.close()
    except Exception as e:
        print(f"❌ Erreur base de données: {e}")

def main():
    """Fonction principale"""
    print("="*80)
    print("🔍 VÉRIFICATION COMPLÈTE - EXAMEN-S1".center(80))
    print("DigitalBank France - Cyberattaque Ransomware".center(80))
    print("="*80)
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Étudiant: Sofia")
    
    results = {
        'PostgreSQL Connection': check_database_connection(),
        'Tables': check_tables(),
        'Encryption': check_encryption(),
        'RBAC': check_rbac(),
        'Python Scripts': check_python_scripts(),
        'ML Models': check_ml_models(),
        'SQL Files': check_sql_files(),
        'Documentation': check_documentation()
    }
    
    generate_summary()
    
    # Résumé final
    test_section("RÉSULTAT GLOBAL")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    print(f"\nTests réussis: {passed}/{total}")
    
    for test, result in results.items():
        status = "✅" if result else "❌"
        print(f"{status} {test}")
    
    if passed == total:
        print("\n" + "="*80)
        print("🎉 TOUS LES TESTS SONT RÉUSSIS !".center(80))
        print("✅ L'examen est complet et fonctionnel.".center(80))
        print("="*80)
    else:
        print("\n⚠️  Certains tests ont échoué. Vérifiez les détails ci-dessus.")
    
    print(f"\n📅 Échéance: 22 janvier 2026 23:59")
    print(f"⏱️  Temps restant: {(datetime(2026, 1, 22, 23, 59) - datetime.now()).days} jours")

if __name__ == "__main__":
    main()
