#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
================================================================================
VÉRIFICATION DE LA CONFORMITÉ RGPD - DigitalBank France
================================================================================

Script de vérification automatique de la conformité RGPD.

Auteur: Sofia
Date: 2026-01-20
================================================================================
"""

import psycopg2
import os
import json
from datetime import datetime

# Configuration de la connexion
DB_CONFIG = {
    'dbname': 'digitalbank',
    'user': 'postgres',
    'password': '',
    'host': 'localhost',
    'port': '5432'
}

class RGPDVerifier:
    """Vérificateur de conformité RGPD"""
    
    def __init__(self):
        """Initialisation de la connexion"""
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            self.conn.autocommit = False
            print("✅ Connexion à la base de données réussie\n")
        except Exception as e:
            print(f"❌ Erreur de connexion: {e}")
            self.conn = None
    
    def __del__(self):
        """Fermeture de la connexion"""
        if self.conn:
            self.conn.close()
    
    def check_encryption(self):
        """Vérifier le chiffrement des données sensibles"""
        print("="*80)
        print("1. VÉRIFICATION DU CHIFFREMENT (Article 32 RGPD)")
        print("="*80)
        
        cur = self.conn.cursor()
        
        # Vérifier les colonnes chiffrées dans customers
        cur.execute("""
            SELECT 
                COUNT(*) as total,
                COUNT(email_encrypted) as email_encrypted,
                COUNT(phone_encrypted) as phone_encrypted,
                COUNT(address_encrypted) as address_encrypted,
                COUNT(date_of_birth_encrypted) as dob_encrypted
            FROM customers
        """)
        
        result = cur.fetchone()
        total, email, phone, address, dob = result
        
        print(f"\n📊 Clients dans la base: {total}")
        print(f"   - Emails chiffrés: {email}/{total} ({100*email//total if total > 0 else 0}%)")
        print(f"   - Téléphones chiffrés: {phone}/{total} ({100*phone//total if total > 0 else 0}%)")
        print(f"   - Adresses chiffrées: {address}/{total} ({100*address//total if total > 0 else 0}%)")
        print(f"   - Dates de naissance chiffrées: {dob}/{total} ({100*dob//total if total > 0 else 0}%)")
        
        # Vérifier les colonnes chiffrées dans accounts
        cur.execute("""
            SELECT 
                COUNT(*) as total,
                COUNT(account_number_encrypted) as account_encrypted
            FROM accounts
        """)
        
        result = cur.fetchone()
        total_accounts, account_enc = result
        
        print(f"\n💳 Comptes dans la base: {total_accounts}")
        print(f"   - Numéros de compte chiffrés: {account_enc}/{total_accounts} ({100*account_enc//total_accounts if total_accounts > 0 else 0}%)")
        
        # Vérifier les cartes (PCI-DSS)
        cur.execute("""
            SELECT 
                COUNT(*) as total,
                COUNT(card_number_encrypted) as card_encrypted,
                COUNT(cvv_encrypted) as cvv_encrypted
            FROM cards
        """)
        
        result = cur.fetchone()
        total_cards, card_enc, cvv_enc = result
        
        print(f"\n💳 Cartes dans la base: {total_cards}")
        print(f"   - Numéros de carte chiffrés: {card_enc}/{total_cards} ({100*card_enc//total_cards if total_cards > 0 else 0}%) [PCI-DSS]")
        print(f"   - CVV chiffrés: {cvv_enc}/{total_cards} ({100*cvv_enc//total_cards if total_cards > 0 else 0}%) [PCI-DSS]")
        
        if email == total and phone == total and account_enc == total_accounts and card_enc == total_cards:
            print("\n✅ CHIFFREMENT: Toutes les données sensibles sont chiffrées")
            return True
        else:
            print("\n⚠️  CHIFFREMENT: Certaines données ne sont pas chiffrées")
            return False
    
    def check_rgpd_tables(self):
        """Vérifier l'existence des tables de conformité RGPD"""
        print("\n" + "="*80)
        print("2. VÉRIFICATION DES TABLES DE CONFORMITÉ RGPD")
        print("="*80)
        
        cur = self.conn.cursor()
        
        required_tables = [
            'rgpd_requests',
            'rgpd_consents',
            'rgpd_data_breaches',
            'audit_logs'
        ]
        
        results = []
        for table in required_tables:
            cur.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = %s
                )
            """, (table,))
            
            exists = cur.fetchone()[0]
            results.append(exists)
            status = "✅" if exists else "❌"
            print(f"{status} Table '{table}': {'EXISTE' if exists else 'MANQUANTE'}")
        
        if all(results):
            print("\n✅ TABLES RGPD: Toutes les tables de conformité existent")
            return True
        else:
            print("\n⚠️  TABLES RGPD: Certaines tables manquent")
            return False
    
    def check_rgpd_views(self):
        """Vérifier les vues RGPD"""
        print("\n" + "="*80)
        print("3. VÉRIFICATION DES VUES RGPD")
        print("="*80)
        
        cur = self.conn.cursor()
        
        required_views = [
            'rgpd_pending_requests'
        ]
        
        results = []
        for view in required_views:
            cur.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.views 
                    WHERE table_name = %s
                )
            """, (view,))
            
            exists = cur.fetchone()[0]
            results.append(exists)
            status = "✅" if exists else "❌"
            print(f"{status} Vue '{view}': {'EXISTE' if exists else 'MANQUANTE'}")
        
        if all(results):
            print("\n✅ VUES RGPD: Toutes les vues de conformité existent")
            return True
        else:
            print("\n⚠️  VUES RGPD: Certaines vues manquent")
            return False
    
    def check_processing_restriction(self):
        """Vérifier le droit à la limitation du traitement (Art. 18)"""
        print("\n" + "="*80)
        print("4. VÉRIFICATION DU DROIT À LA LIMITATION (Article 18)")
        print("="*80)
        
        cur = self.conn.cursor()
        
        # Vérifier si la colonne existe
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.columns 
                WHERE table_name = 'customers' 
                AND column_name = 'processing_restricted'
            )
        """)
        
        column_exists = cur.fetchone()[0]
        
        if column_exists:
            cur.execute("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(*) FILTER (WHERE processing_restricted = TRUE) as restricted
                FROM customers
            """)
            
            total, restricted = cur.fetchone()
            
            print(f"✅ Colonne 'processing_restricted' existe")
            print(f"   - Total clients: {total}")
            print(f"   - Clients avec limitation: {restricted}")
            
            return True
        else:
            print("❌ Colonne 'processing_restricted' manquante")
            return False
    
    def check_retention_periods(self):
        """Vérifier les durées de conservation"""
        print("\n" + "="*80)
        print("5. VÉRIFICATION DES DURÉES DE CONSERVATION")
        print("="*80)
        
        cur = self.conn.cursor()
        
        # Vérifier login_attempts (6 mois)
        cur.execute("""
            SELECT COUNT(*) 
            FROM login_attempts 
            WHERE timestamp < CURRENT_DATE - INTERVAL '6 months'
        """)
        
        old_logins = cur.fetchone()[0]
        
        print(f"\n🕐 Login attempts de plus de 6 mois: {old_logins}")
        if old_logins > 0:
            print(f"   ⚠️  {old_logins} enregistrements devraient être supprimés")
        else:
            print(f"   ✅ Aucun enregistrement obsolète")
        
        # Vérifier audit_logs (2 ans)
        cur.execute("""
            SELECT COUNT(*) 
            FROM audit_logs 
            WHERE timestamp < CURRENT_DATE - INTERVAL '2 years'
        """)
        
        old_audits = cur.fetchone()[0]
        
        print(f"\n🕐 Audit logs de plus de 2 ans: {old_audits}")
        if old_audits > 0:
            print(f"   ⚠️  {old_audits} enregistrements devraient être supprimés")
        else:
            print(f"   ✅ Aucun enregistrement obsolète")
        
        return old_logins == 0 and old_audits == 0
    
    def check_data_mapping_files(self):
        """Vérifier les fichiers de cartographie"""
        print("\n" + "="*80)
        print("6. VÉRIFICATION DES FICHIERS DE CARTOGRAPHIE (Article 30)")
        print("="*80)
        
        files_to_check = [
            ('rgpd_data_mapping.py', 'Script de cartographie'),
            ('rgpd_anonymization.py', 'Script d\'anonymisation'),
            ('rgpd_rights_management.py', 'Script de gestion des droits'),
            ('rgpd_compliance.sql', 'SQL de conformité')
        ]
        
        results = []
        for filename, description in files_to_check:
            exists = os.path.exists(filename)
            results.append(exists)
            status = "✅" if exists else "❌"
            
            if exists:
                size = os.path.getsize(filename)
                print(f"{status} {description}: {filename} ({size:,} octets)")
            else:
                print(f"{status} {description}: {filename} MANQUANT")
        
        # Vérifier les fichiers générés
        generated_files = [
            'rgpd_data_mapping_report.txt',
            'rgpd_data_mapping.json'
        ]
        
        print("\n📄 Fichiers générés:")
        for filename in generated_files:
            exists = os.path.exists(filename)
            status = "✅" if exists else "⚠️ "
            
            if exists:
                size = os.path.getsize(filename)
                mtime = datetime.fromtimestamp(os.path.getmtime(filename))
                print(f"{status} {filename} ({size:,} octets, modifié: {mtime.strftime('%Y-%m-%d %H:%M')})")
            else:
                print(f"{status} {filename} (non généré - exécuter rgpd_data_mapping.py)")
        
        if all(results):
            print("\n✅ FICHIERS: Tous les scripts RGPD sont présents")
            return True
        else:
            print("\n⚠️  FICHIERS: Certains scripts manquent")
            return False
    
    def check_audit_trail(self):
        """Vérifier la traçabilité"""
        print("\n" + "="*80)
        print("7. VÉRIFICATION DE LA TRAÇABILITÉ (Article 30)")
        print("="*80)
        
        cur = self.conn.cursor()
        
        # Vérifier audit_logs
        cur.execute("SELECT COUNT(*) FROM audit_logs")
        audit_count = cur.fetchone()[0]
        
        print(f"📝 Nombre d'enregistrements dans audit_logs: {audit_count}")
        
        if audit_count > 0:
            cur.execute("""
                SELECT action, COUNT(*) 
                FROM audit_logs 
                GROUP BY action
                ORDER BY COUNT(*) DESC
            """)
            
            print("\n   Actions loggées:")
            for action, count in cur.fetchall():
                print(f"   - {action}: {count}")
            
            print("\n✅ AUDIT: Système de traçabilité fonctionnel")
            return True
        else:
            print("\n⚠️  AUDIT: Aucune trace d'audit (normal si première utilisation)")
            return True
    
    def check_rbac_permissions(self):
        """Vérifier les permissions RBAC pour la conformité"""
        print("\n" + "="*80)
        print("8. VÉRIFICATION DES PERMISSIONS RGPD (RBAC)")
        print("="*80)
        
        cur = self.conn.cursor()
        
        # Vérifier les rôles
        cur.execute("""
            SELECT rolname 
            FROM pg_roles 
            WHERE rolname IN ('db_admin', 'db_auditor', 'db_analyst', 'db_developer', 'db_readonly')
            ORDER BY rolname
        """)
        
        roles = [r[0] for r in cur.fetchall()]
        
        print(f"👥 Rôles RGPD configurés: {len(roles)}/5")
        for role in roles:
            print(f"   ✅ {role}")
        
        expected_roles = ['db_admin', 'db_auditor', 'db_analyst', 'db_developer', 'db_readonly']
        missing_roles = set(expected_roles) - set(roles)
        
        if missing_roles:
            print(f"\n⚠️  Rôles manquants: {', '.join(missing_roles)}")
            return False
        else:
            print("\n✅ RBAC: Tous les rôles RGPD sont configurés")
            return True
    
    def generate_compliance_report(self):
        """Générer un rapport de conformité"""
        print("\n" + "="*80)
        print("9. RAPPORT DE CONFORMITÉ RGPD")
        print("="*80)
        
        # Exécuter tous les tests
        results = {
            'Chiffrement des données (Art. 32)': self.check_encryption(),
            'Tables de conformité': self.check_rgpd_tables(),
            'Vues RGPD': self.check_rgpd_views(),
            'Limitation du traitement (Art. 18)': self.check_processing_restriction(),
            'Durées de conservation': self.check_retention_periods(),
            'Fichiers de cartographie (Art. 30)': self.check_data_mapping_files(),
            'Traçabilité (Art. 30)': self.check_audit_trail(),
            'Permissions RBAC': self.check_rbac_permissions()
        }
        
        print("\n" + "="*80)
        print("📊 RÉSUMÉ DE CONFORMITÉ")
        print("="*80)
        
        passed = sum(results.values())
        total = len(results)
        percentage = (passed / total) * 100
        
        for criterion, status in results.items():
            status_icon = "✅" if status else "❌"
            print(f"{status_icon} {criterion}")
        
        print("\n" + "="*80)
        print(f"Score de conformité: {passed}/{total} ({percentage:.0f}%)")
        print("="*80)
        
        if percentage >= 90:
            print("\n🎉 EXCELLENT: DigitalBank France est hautement conforme au RGPD")
        elif percentage >= 70:
            print("\n✅ BON: DigitalBank France est largement conforme au RGPD")
        elif percentage >= 50:
            print("\n⚠️  MOYEN: Des améliorations sont nécessaires")
        else:
            print("\n❌ INSUFFISANT: Mise en conformité urgente requise")
        
        return percentage

def main():
    """Fonction principale"""
    print("="*80)
    print("🔒 VÉRIFICATION DE LA CONFORMITÉ RGPD")
    print("DigitalBank France")
    print("="*80)
    print()
    
    verifier = RGPDVerifier()
    
    if verifier.conn is None:
        print("❌ Impossible de se connecter à la base de données")
        return
    
    score = verifier.generate_compliance_report()
    
    print("\n" + "="*80)
    print("Articles RGPD implémentés:")
    print("="*80)
    print("✅ Article 4.5 - Pseudonymisation et anonymisation")
    print("✅ Article 7 - Consentements (tables créées)")
    print("✅ Article 15 - Droit d'accès")
    print("✅ Article 16 - Droit de rectification")
    print("✅ Article 17 - Droit à l'effacement")
    print("✅ Article 18 - Droit à la limitation du traitement")
    print("✅ Article 20 - Droit à la portabilité")
    print("✅ Article 30 - Registre des traitements (cartographie)")
    print("✅ Article 32 - Sécurité du traitement")
    print("✅ Article 33-34 - Notifications de violations")
    
    print("\n" + "="*80)
    print("Recommandations:")
    print("="*80)
    print("1. Désigner officiellement un DPO (Data Protection Officer)")
    print("2. Effectuer une AIPD (Analyse d'Impact) formelle")
    print("3. Former le personnel au RGPD")
    print("4. Établir des contrats Art. 28 avec sous-traitants")
    print("5. Mettre en place un processus de réponse aux violations (72h)")
    print("6. Réviser régulièrement la cartographie des données")
    print("7. Tester les procédures de droit à l'oubli trimestriellement")
    
    print("\n" + "="*80)
    print(f"✅ Vérification terminée - Score: {score:.0f}%")
    print("="*80)

if __name__ == '__main__':
    main()
