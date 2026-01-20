#!/usr/bin/env python3
"""
Gestion des droits RGPD - DigitalBank France
Implémentation des droits des personnes concernées (Chapitre III RGPD)

Auteur: Sofia
Date: 2026-01-20
"""

import psycopg2
import json
from datetime import datetime
import csv

# Configuration
DB_CONFIG = {
    'dbname': 'digitalbank',
    'user': 'postgres',
    'host': 'localhost',
    'port': 5432
}

class RGPDRightsManager:
    """Gestion des droits RGPD"""
    
    def __init__(self):
        self.conn = None
        
    def connect_db(self):
        """Connexion à PostgreSQL"""
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            print("✅ Connexion à la base de données réussie\n")
            return True
        except Exception as e:
            print(f"❌ Erreur de connexion: {e}")
            return False
    
    # Article 15 - Droit d'accès
    def right_of_access(self, customer_id):
        """
        Article 15 RGPD - Droit d'accès
        Fournir toutes les données personnelles d'un client
        """
        print("="*80)
        print(f"📋 DROIT D'ACCÈS (Article 15 RGPD) - Client {customer_id}")
        print("="*80)
        print()
        
        cur = self.conn.cursor()
        
        data_export = {
            'request_date': datetime.now().isoformat(),
            'customer_id': customer_id,
            'data_controller': 'DigitalBank France',
            'dpo_contact': 'dpo@digitalbank.fr',
            'personal_data': {}
        }
        
        try:
            # Données du client
            cur.execute("""
                SELECT 
                    customer_id,
                    first_name,
                    last_name,
                    pgp_sym_decrypt(email_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as email,
                    pgp_sym_decrypt(phone_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as phone,
                    pgp_sym_decrypt(address_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as address,
                    pgp_sym_decrypt(date_of_birth_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as date_of_birth,
                    created_at
                FROM customers
                WHERE customer_id = %s;
            """, (customer_id,))
            
            customer = cur.fetchone()
            if not customer:
                print(f"❌ Client {customer_id} non trouvé")
                return None
            
            data_export['personal_data']['customer_info'] = {
                'customer_id': customer[0],
                'first_name': customer[1],
                'last_name': customer[2],
                'email': customer[3],
                'phone': customer[4],
                'address': customer[5],
                'date_of_birth': customer[6],
                'account_created': customer[7].isoformat() if customer[7] else None
            }
            
            # Comptes bancaires
            cur.execute("""
                SELECT 
                    account_id,
                    pgp_sym_decrypt(account_number_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as account_number,
                    account_type,
                    balance,
                    currency,
                    status,
                    created_at
                FROM accounts
                WHERE customer_id = %s;
            """, (customer_id,))
            
            accounts = []
            for account in cur.fetchall():
                accounts.append({
                    'account_id': account[0],
                    'account_number': account[1],
                    'account_type': account[2],
                    'balance': float(account[3]) if account[3] else 0,
                    'currency': account[4],
                    'status': account[5],
                    'created_at': account[6].isoformat() if account[6] else None
                })
            
            data_export['personal_data']['accounts'] = accounts
            
            # Cartes bancaires
            cur.execute("""
                SELECT 
                    c.card_id,
                    pgp_sym_decrypt(c.card_number_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as card_number,
                    c.card_type,
                    c.expiry_date,
                    c.status
                FROM cards c
                JOIN accounts a ON c.account_id = a.account_id
                WHERE a.customer_id = %s;
            """, (customer_id,))
            
            cards = []
            for card in cur.fetchall():
                cards.append({
                    'card_id': card[0],
                    'card_number': card[1][:4] + ' **** **** ' + card[1][-4:] if card[1] else None,
                    'card_type': card[2],
                    'expiry_date': card[3].isoformat() if card[3] else None,
                    'status': card[4]
                })
            
            data_export['personal_data']['cards'] = cards
            
            # Transactions
            cur.execute("""
                SELECT 
                    t.transaction_id,
                    t.transaction_type,
                    t.amount,
                    t.currency,
                    t.merchant_name,
                    t.merchant_category,
                    t.location,
                    t.timestamp,
                    t.status
                FROM transactions t
                JOIN accounts a ON t.account_id = a.account_id
                WHERE a.customer_id = %s
                ORDER BY t.timestamp DESC;
            """, (customer_id,))
            
            transactions = []
            for trans in cur.fetchall():
                transactions.append({
                    'transaction_id': trans[0],
                    'type': trans[1],
                    'amount': float(trans[2]) if trans[2] else 0,
                    'currency': trans[3],
                    'merchant': trans[4],
                    'category': trans[5],
                    'location': trans[6],
                    'timestamp': trans[7].isoformat() if trans[7] else None,
                    'status': trans[8]
                })
            
            data_export['personal_data']['transactions'] = transactions
            data_export['personal_data']['transaction_count'] = len(transactions)
            
            # Tentatives de connexion
            username = customer[1]  # first_name
            cur.execute("""
                SELECT attempt_id, username, ip_address, attempt_time, success
                FROM login_attempts
                WHERE username = %s
                ORDER BY attempt_time DESC
                LIMIT 100;
            """, (username,))
            
            login_attempts = []
            for attempt in cur.fetchall():
                login_attempts.append({
                    'attempt_id': attempt[0],
                    'username': attempt[1],
                    'ip_address': attempt[2],
                    'timestamp': attempt[3].isoformat() if attempt[3] else None,
                    'success': attempt[4]
                })
            
            data_export['personal_data']['login_history'] = login_attempts
            
            # Sauvegarder en JSON
            filename = f'rgpd_access_request_customer_{customer_id}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data_export, f, indent=2, ensure_ascii=False)
            
            print("✅ Données exportées:")
            print(f"   Client: {customer[1]} {customer[2]}")
            print(f"   Comptes: {len(accounts)}")
            print(f"   Cartes: {len(cards)}")
            print(f"   Transactions: {len(transactions)}")
            print(f"   Connexions: {len(login_attempts)}")
            print(f"\n📄 Fichier: {filename}")
            
            return data_export
            
        except Exception as e:
            print(f"❌ Erreur: {e}")
            return None
        finally:
            cur.close()
    
    # Article 16 - Droit de rectification
    def right_of_rectification(self, customer_id, field, new_value):
        """
        Article 16 RGPD - Droit de rectification
        Corriger des données inexactes
        """
        print("="*80)
        print(f"✏️  DROIT DE RECTIFICATION (Article 16 RGPD) - Client {customer_id}")
        print("="*80)
        print()
        
        cur = self.conn.cursor()
        
        allowed_fields = ['first_name', 'last_name', 'email', 'phone', 'address']
        
        if field not in allowed_fields:
            print(f"❌ Champ '{field}' non modifiable")
            print(f"   Champs autorisés: {', '.join(allowed_fields)}")
            return False
        
        try:
            encrypted_fields = ['email', 'phone', 'address']
            
            if field in encrypted_fields:
                # Champs chiffrés
                cur.execute(f"""
                    UPDATE customers
                    SET {field}_encrypted = pgp_sym_encrypt(%s, 'DigitalBank_SecretKey_2025!@#$%')
                    WHERE customer_id = %s;
                """, (new_value, customer_id))
            else:
                # Champs en clair
                cur.execute(f"""
                    UPDATE customers
                    SET {field} = %s
                    WHERE customer_id = %s;
                """, (new_value, customer_id))
            
            self.conn.commit()
            
            print(f"✅ Champ '{field}' modifié avec succès")
            print(f"   Nouvelle valeur: {new_value[:20]}{'...' if len(new_value) > 20 else ''}")
            
            # Logger l'action
            cur.execute("""
                INSERT INTO audit_logs (action, table_name, record_id, performed_by, timestamp)
                VALUES (%s, %s, %s, %s, %s);
            """, (
                f"RGPD_RECTIFICATION:{field}",
                'customers',
                customer_id,
                'RGPD_SYSTEM',
                datetime.now()
            ))
            self.conn.commit()
            
            return True
            
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Erreur: {e}")
            return False
        finally:
            cur.close()
    
    # Article 17 - Droit à l'effacement
    def right_to_erasure(self, customer_id, reason='customer_request'):
        """
        Article 17 RGPD - Droit à l'effacement (droit à l'oubli)
        Supprimer ou anonymiser les données
        """
        print("="*80)
        print(f"🗑️  DROIT À L'EFFACEMENT (Article 17 RGPD) - Client {customer_id}")
        print("="*80)
        print()
        
        print(f"Raison: {reason}")
        print("\n⚠️  AVERTISSEMENT:")
        print("   Cette action va ANONYMISER toutes les données du client")
        print("   Cette opération est IRRÉVERSIBLE")
        
        response = input("\nConfirmer l'effacement? (tapez 'CONFIRMER'): ")
        
        if response != 'CONFIRMER':
            print("❌ Opération annulée")
            return False
        
        cur = self.conn.cursor()
        
        try:
            # Importer le module d'anonymisation
            from rgpd_anonymization import RGPDAnonymizer
            
            anonymizer = RGPDAnonymizer()
            anonymizer.conn = self.conn
            
            # Anonymiser complètement le client
            result = anonymizer.full_customer_anonymization(customer_id)
            
            if result:
                # Logger l'action
                cur.execute("""
                    INSERT INTO audit_logs (action, table_name, record_id, performed_by, timestamp)
                    VALUES (%s, %s, %s, %s, %s);
                """, (
                    f"RGPD_ERASURE:{reason}",
                    'customers',
                    customer_id,
                    'RGPD_SYSTEM',
                    datetime.now()
                ))
                self.conn.commit()
                
                print("\n✅ Droit à l'effacement exercé avec succès")
                print("   Le client a été anonymisé conformément au RGPD")
                
                return True
            else:
                return False
                
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Erreur: {e}")
            return False
        finally:
            cur.close()
    
    # Article 20 - Droit à la portabilité
    def right_to_data_portability(self, customer_id, format='json'):
        """
        Article 20 RGPD - Droit à la portabilité
        Exporter les données dans un format structuré
        """
        print("="*80)
        print(f"📦 DROIT À LA PORTABILITÉ (Article 20 RGPD) - Client {customer_id}")
        print("="*80)
        print()
        
        # Utiliser le droit d'accès pour récupérer les données
        data = self.right_of_access(customer_id)
        
        if not data:
            return False
        
        if format == 'csv':
            # Exporter les transactions en CSV
            filename = f'rgpd_portability_customer_{customer_id}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
            
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # En-têtes
                writer.writerow(['Type', 'Field', 'Value'])
                
                # Informations client
                for key, value in data['personal_data']['customer_info'].items():
                    writer.writerow(['Customer', key, value])
                
                # Comptes
                for i, account in enumerate(data['personal_data']['accounts'], 1):
                    for key, value in account.items():
                        writer.writerow([f'Account_{i}', key, value])
                
                # Transactions
                for i, trans in enumerate(data['personal_data']['transactions'], 1):
                    for key, value in trans.items():
                        writer.writerow([f'Transaction_{i}', key, value])
            
            print(f"📄 Format CSV: {filename}")
        
        print("\n✅ Données exportées pour portabilité")
        print("   Format: Structuré, couramment utilisé, lisible par machine")
        print("   Conforme: Article 20 RGPD")
        
        return True
    
    # Article 18 - Droit à la limitation du traitement
    def right_to_restriction(self, customer_id, reason='customer_request'):
        """
        Article 18 RGPD - Droit à la limitation du traitement
        Limiter l'utilisation des données
        """
        print("="*80)
        print(f"⏸️  DROIT À LA LIMITATION (Article 18 RGPD) - Client {customer_id}")
        print("="*80)
        print()
        
        cur = self.conn.cursor()
        
        try:
            # Ajouter une colonne 'processing_restricted' si elle n'existe pas
            cur.execute("""
                ALTER TABLE customers 
                ADD COLUMN IF NOT EXISTS processing_restricted BOOLEAN DEFAULT FALSE;
            """)
            
            # Marquer le client comme restreint
            cur.execute("""
                UPDATE customers
                SET processing_restricted = TRUE
                WHERE customer_id = %s;
            """, (customer_id,))
            
            self.conn.commit()
            
            # Logger l'action
            cur.execute("""
                INSERT INTO audit_logs (action, table_name, record_id, performed_by, timestamp)
                VALUES (%s, %s, %s, %s, %s);
            """, (
                f"RGPD_RESTRICTION:{reason}",
                'customers',
                customer_id,
                'RGPD_SYSTEM',
                datetime.now()
            ))
            self.conn.commit()
            
            print(f"✅ Limitation du traitement appliquée")
            print(f"   Raison: {reason}")
            print(f"   Les données ne peuvent plus être utilisées sauf exceptions (Art. 18.2)")
            
            return True
            
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Erreur: {e}")
            return False
        finally:
            cur.close()
    
    def generate_rights_report(self):
        """Générer un rapport sur les droits RGPD"""
        report = f"""
{'='*80}
RAPPORT - DROITS DES PERSONNES CONCERNÉES (RGPD)
DigitalBank France
{'='*80}

Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

{'='*80}
DROITS IMPLÉMENTÉS (Chapitre III RGPD)
{'='*80}

✅ Article 15 - Droit d'accès
   Méthode: right_of_access(customer_id)
   Export: JSON avec toutes les données personnelles
   Délai: Immédiat (< 1 seconde)

✅ Article 16 - Droit de rectification
   Méthode: right_of_rectification(customer_id, field, new_value)
   Champs modifiables: first_name, last_name, email, phone, address
   Délai: Immédiat

✅ Article 17 - Droit à l'effacement (droit à l'oubli)
   Méthode: right_to_erasure(customer_id, reason)
   Action: Anonymisation irréversible complète
   Délai: Immédiat (avec confirmation)

✅ Article 18 - Droit à la limitation du traitement
   Méthode: right_to_restriction(customer_id, reason)
   Action: Marquage processing_restricted = TRUE
   Délai: Immédiat

✅ Article 20 - Droit à la portabilité
   Méthode: right_to_data_portability(customer_id, format)
   Formats: JSON, CSV
   Délai: Immédiat

⚠️  Article 21 - Droit d'opposition
   Status: Partiel (services bancaires essentiels)
   Note: Limité par obligations légales (KYC, AML)

{'='*80}
STATISTIQUES D'UTILISATION
{'='*80}

Note: Les statistiques sont disponibles dans la table audit_logs

Commandes pour consulter les logs:
  SELECT * FROM audit_logs WHERE action LIKE 'RGPD_%';
  SELECT action, COUNT(*) FROM audit_logs GROUP BY action;

{'='*80}
PROCÉDURES DE RÉPONSE
{'='*80}

Délai légal de réponse: 1 mois (Art. 12.3)
Extension possible: +2 mois (si complexe)

Procédure de traitement des demandes:
1. Vérifier l'identité du demandeur
2. Exécuter le script Python correspondant
3. Fournir les données au format requis
4. Logger l'action dans audit_logs
5. Confirmer au demandeur

{'='*80}
CONTACT DPO
{'='*80}

Email: dpo@digitalbank.fr
Rôle: Data Protection Officer
Responsabilité: Conformité RGPD

{'='*80}
"""
        
        with open('rgpd_rights_implementation_report.txt', 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(report)
        print("✅ Rapport sauvegardé: rgpd_rights_implementation_report.txt")
    
    def close(self):
        """Fermer la connexion"""
        if self.conn:
            self.conn.close()


def main():
    """Fonction principale"""
    print("="*80)
    print("⚖️  RGPD - GESTION DES DROITS DES PERSONNES CONCERNÉES".center(80))
    print("DigitalBank France".center(80))
    print("="*80)
    print()
    
    manager = RGPDRightsManager()
    
    if not manager.connect_db():
        return
    
    print("📋 Droits RGPD disponibles:")
    print("   1. Article 15 - Droit d'accès")
    print("   2. Article 16 - Droit de rectification")
    print("   3. Article 17 - Droit à l'effacement")
    print("   4. Article 18 - Droit à la limitation")
    print("   5. Article 20 - Droit à la portabilité")
    print("   6. Générer rapport d'implémentation")
    print()
    
    choice = input("Choisissez une option (1-6) ou 'q' pour quitter: ")
    
    if choice == '1':
        customer_id = int(input("ID du client: "))
        manager.right_of_access(customer_id)
    elif choice == '2':
        customer_id = int(input("ID du client: "))
        field = input("Champ à modifier (first_name, last_name, email, phone, address): ")
        new_value = input("Nouvelle valeur: ")
        manager.right_of_rectification(customer_id, field, new_value)
    elif choice == '3':
        customer_id = int(input("ID du client: "))
        reason = input("Raison (customer_request, consent_withdrawn, etc.): ")
        manager.right_to_erasure(customer_id, reason)
    elif choice == '4':
        customer_id = int(input("ID du client: "))
        reason = input("Raison: ")
        manager.right_to_restriction(customer_id, reason)
    elif choice == '5':
        customer_id = int(input("ID du client: "))
        format_choice = input("Format (json/csv): ")
        manager.right_to_data_portability(customer_id, format_choice)
    elif choice == '6':
        manager.generate_rights_report()
    else:
        print("Option non valide ou quitter")
    
    manager.close()
    
    print("\n✅ Gestion des droits RGPD terminée!")


if __name__ == "__main__":
    main()
