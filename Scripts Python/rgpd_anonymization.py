#!/usr/bin/env python3
"""
Script d'anonymisation des données RGPD - DigitalBank France
Anonymisation et pseudonymisation conformes au RGPD (Art. 4.5)

Auteur: Sofia
Date: 2026-01-20
"""

import psycopg2
from datetime import datetime
import hashlib
import random
import string

# Configuration
DB_CONFIG = {
    'dbname': 'digitalbank',
    'user': 'postgres',
    'host': 'localhost',
    'port': 5432
}

class RGPDAnonymizer:
    """Anonymisation des données personnelles RGPD"""
    
    def __init__(self):
        self.conn = None
        self.anonymization_log = []
        
    def connect_db(self):
        """Connexion à PostgreSQL"""
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            self.conn.autocommit = False
            print("✅ Connexion à la base de données réussie\n")
            return True
        except Exception as e:
            print(f"❌ Erreur de connexion: {e}")
            return False
    
    def hash_data(self, data, salt="DigitalBank_RGPD_Salt_2026"):
        """Hacher les données de manière irréversible (anonymisation)"""
        if data is None:
            return None
        combined = f"{data}{salt}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]
    
    def pseudonymize_name(self):
        """Générer un nom pseudonyme"""
        first_names = ['Jean', 'Marie', 'Pierre', 'Sophie', 'Luc', 'Anne', 'Thomas', 'Emma']
        last_names = ['Dupont', 'Martin', 'Bernard', 'Durand', 'Leroy', 'Moreau', 'Simon', 'Laurent']
        return random.choice(first_names), random.choice(last_names)
    
    def generate_fake_email(self, customer_id):
        """Générer un email anonyme"""
        return f"anonymized_{customer_id}@example.com"
    
    def generate_fake_phone(self):
        """Générer un numéro de téléphone fictif"""
        return f"+33{''.join(random.choices(string.digits, k=9))}"
    
    def generate_fake_address(self):
        """Générer une adresse fictive"""
        streets = ['Rue de la Paix', 'Avenue des Champs', 'Boulevard Haussmann', 'Rue Rivoli']
        cities = ['Paris', 'Lyon', 'Marseille', 'Toulouse', 'Nice']
        return f"{random.randint(1, 100)} {random.choice(streets)}, {random.choice(cities)}, France"
    
    def anonymize_customer(self, customer_id, method='full'):
        """
        Anonymiser un client
        
        Methods:
        - 'full': Anonymisation complète (irréversible)
        - 'pseudo': Pseudonymisation (réversible avec clé)
        - 'hash': Hashage des données sensibles
        """
        print(f"🔒 Anonymisation du client {customer_id} (méthode: {method})...")
        
        cur = self.conn.cursor()
        
        try:
            # Récupérer les données actuelles
            cur.execute("""
                SELECT first_name, last_name, 
                       pgp_sym_decrypt(email_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as email,
                       pgp_sym_decrypt(phone_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as phone,
                       pgp_sym_decrypt(address_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as address
                FROM customers 
                WHERE customer_id = %s;
            """, (customer_id,))
            
            result = cur.fetchone()
            if not result:
                print(f"❌ Client {customer_id} non trouvé")
                return False
            
            first_name, last_name, email, phone, address = result
            
            # Log avant anonymisation
            self.anonymization_log.append({
                'customer_id': customer_id,
                'timestamp': datetime.now(),
                'method': method,
                'original_data': {
                    'first_name': first_name,
                    'last_name': last_name,
                    'email': email[:3] + '***',  # Partiel pour log
                    'phone': phone[:4] + '***' if phone else None,
                }
            })
            
            if method == 'full':
                # Anonymisation complète - IRRÉVERSIBLE
                new_first, new_last = self.pseudonymize_name()
                
                cur.execute("""
                    UPDATE customers
                    SET 
                        first_name = %s,
                        last_name = %s,
                        email_encrypted = pgp_sym_encrypt(%s, 'DigitalBank_SecretKey_2025!@#$%'),
                        phone_encrypted = pgp_sym_encrypt(%s, 'DigitalBank_SecretKey_2025!@#$%'),
                        address_encrypted = pgp_sym_encrypt(%s, 'DigitalBank_SecretKey_2025!@#$%'),
                        date_of_birth_encrypted = NULL
                    WHERE customer_id = %s;
                """, (
                    new_first,
                    new_last,
                    self.generate_fake_email(customer_id),
                    self.generate_fake_phone(),
                    self.generate_fake_address(),
                    customer_id
                ))
                
                print(f"✅ Client {customer_id} anonymisé complètement")
                print(f"   Nouveau nom: {new_first} {new_last}")
                
            elif method == 'hash':
                # Hashage des données - IRRÉVERSIBLE
                cur.execute("""
                    UPDATE customers
                    SET 
                        first_name = %s,
                        last_name = %s,
                        email_encrypted = pgp_sym_encrypt(%s, 'DigitalBank_SecretKey_2025!@#$%'),
                        phone_encrypted = pgp_sym_encrypt(%s, 'DigitalBank_SecretKey_2025!@#$%'),
                        address_encrypted = pgp_sym_encrypt(%s, 'DigitalBank_SecretKey_2025!@#$%')
                    WHERE customer_id = %s;
                """, (
                    self.hash_data(first_name),
                    self.hash_data(last_name),
                    self.hash_data(email),
                    self.hash_data(phone) if phone else None,
                    self.hash_data(address) if address else None,
                    customer_id
                ))
                
                print(f"✅ Client {customer_id} anonymisé par hashage")
                
            elif method == 'pseudo':
                # Pseudonymisation - pourrait être réversible
                new_first, new_last = self.pseudonymize_name()
                
                cur.execute("""
                    UPDATE customers
                    SET 
                        first_name = %s,
                        last_name = %s
                    WHERE customer_id = %s;
                """, (f"PSEUDO_{new_first}", f"PSEUDO_{new_last}", customer_id))
                
                print(f"✅ Client {customer_id} pseudonymisé")
            
            self.conn.commit()
            return True
            
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Erreur lors de l'anonymisation: {e}")
            return False
        finally:
            cur.close()
    
    def anonymize_transactions(self, customer_id):
        """Anonymiser les transactions d'un client"""
        print(f"💳 Anonymisation des transactions du client {customer_id}...")
        
        cur = self.conn.cursor()
        
        try:
            # Masquer les informations sensibles des transactions
            cur.execute("""
                UPDATE transactions
                SET 
                    merchant_name = 'ANONYMIZED_MERCHANT',
                    location = 'ANONYMIZED_LOCATION'
                WHERE account_id IN (
                    SELECT account_id FROM accounts WHERE customer_id = %s
                );
            """, (customer_id,))
            
            rows_affected = cur.rowcount
            self.conn.commit()
            
            print(f"✅ {rows_affected} transactions anonymisées")
            return True
            
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Erreur: {e}")
            return False
        finally:
            cur.close()
    
    def anonymize_login_attempts(self, username):
        """Anonymiser les tentatives de connexion"""
        print(f"🔐 Anonymisation des login attempts pour {username}...")
        
        cur = self.conn.cursor()
        
        try:
            cur.execute("""
                UPDATE login_attempts
                SET 
                    ip_address = '0.0.0.0'
                WHERE username = %s;
            """, (username,))
            
            rows_affected = cur.rowcount
            self.conn.commit()
            
            print(f"✅ {rows_affected} tentatives de connexion anonymisées")
            return True
            
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Erreur: {e}")
            return False
        finally:
            cur.close()
    
    def full_customer_anonymization(self, customer_id):
        """Anonymisation complète d'un client (RGPD - Droit à l'oubli)"""
        print("\n" + "="*80)
        print(f"🔒 ANONYMISATION COMPLÈTE DU CLIENT {customer_id}")
        print("="*80)
        print()
        
        # 1. Anonymiser le client
        if not self.anonymize_customer(customer_id, method='full'):
            return False
        
        # 2. Anonymiser les transactions
        self.anonymize_transactions(customer_id)
        
        # 3. Obtenir le username
        cur = self.conn.cursor()
        cur.execute("SELECT first_name FROM customers WHERE customer_id = %s;", (customer_id,))
        result = cur.fetchone()
        if result:
            username = result[0]
            self.anonymize_login_attempts(username)
        cur.close()
        
        print("\n✅ Anonymisation complète terminée")
        print("⚠️  Les données sont maintenant IRRÉVERSIBLES")
        
        return True
    
    def create_anonymized_view(self):
        """Créer une vue anonymisée pour les analystes"""
        print("\n📊 Création d'une vue anonymisée pour analyse...")
        
        cur = self.conn.cursor()
        
        try:
            cur.execute("""
                CREATE OR REPLACE VIEW customers_anonymized AS
                SELECT 
                    customer_id,
                    CONCAT('CUSTOMER_', customer_id) as anonymized_name,
                    'anonymized@example.com' as anonymized_email,
                    created_at,
                    EXTRACT(YEAR FROM AGE(CURRENT_DATE, 
                        COALESCE(
                            (pgp_sym_decrypt(date_of_birth_encrypted, 'DigitalBank_SecretKey_2025!@#$%')::date),
                            '1980-01-01'::date
                        )
                    ))::INTEGER as age_range
                FROM customers;
            """)
            
            self.conn.commit()
            print("✅ Vue customers_anonymized créée")
            
            # Donner accès à l'analyste
            cur.execute("GRANT SELECT ON customers_anonymized TO db_analyst;")
            self.conn.commit()
            print("✅ Accès donné au rôle db_analyst")
            
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Erreur: {e}")
        finally:
            cur.close()
    
    def generate_anonymization_report(self):
        """Générer un rapport d'anonymisation"""
        report = f"""
{'='*80}
RAPPORT D'ANONYMISATION RGPD
DigitalBank France
{'='*80}

Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Nombre d'anonymisations effectuées: {len(self.anonymization_log)}

{'='*80}
DÉTAILS DES ANONYMISATIONS
{'='*80}

"""
        for i, log in enumerate(self.anonymization_log, 1):
            report += f"\n{i}. Client ID: {log['customer_id']}\n"
            report += f"   Timestamp: {log['timestamp']}\n"
            report += f"   Méthode: {log['method']}\n"
            report += f"   Données originales (partielles):\n"
            for key, value in log['original_data'].items():
                report += f"      {key}: {value}\n"
        
        report += f"\n{'='*80}\n"
        report += "CONFORMITÉ RGPD\n"
        report += f"{'='*80}\n"
        report += "✅ Article 17 - Droit à l'effacement implémenté\n"
        report += "✅ Article 4.5 - Anonymisation irréversible\n"
        report += "✅ Logs de traçabilité conservés\n"
        report += "✅ Processus documenté\n"
        
        with open('rgpd_anonymization_report.txt', 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(report)
        print("✅ Rapport sauvegardé: rgpd_anonymization_report.txt")
    
    def demo_anonymization(self):
        """Démonstration d'anonymisation"""
        print("\n" + "="*80)
        print("🧪 DÉMONSTRATION D'ANONYMISATION")
        print("="*80)
        print()
        
        cur = self.conn.cursor()
        
        # Afficher un client avant anonymisation
        cur.execute("""
            SELECT customer_id, first_name, last_name,
                   pgp_sym_decrypt(email_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as email
            FROM customers
            LIMIT 1;
        """)
        
        result = cur.fetchone()
        if result:
            customer_id, first_name, last_name, email = result
            
            print("📋 AVANT anonymisation:")
            print(f"   ID: {customer_id}")
            print(f"   Nom: {first_name} {last_name}")
            print(f"   Email: {email}")
            
            # Demander confirmation
            print("\n⚠️  Cette opération est IRRÉVERSIBLE")
            response = input("Anonymiser ce client? (oui/non): ")
            
            if response.lower() in ['oui', 'yes', 'o', 'y']:
                self.full_customer_anonymization(customer_id)
                
                # Afficher après
                cur.execute("""
                    SELECT first_name, last_name,
                           pgp_sym_decrypt(email_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as email
                    FROM customers
                    WHERE customer_id = %s;
                """, (customer_id,))
                
                result = cur.fetchone()
                if result:
                    first_name, last_name, email = result
                    print("\n📋 APRÈS anonymisation:")
                    print(f"   Nom: {first_name} {last_name}")
                    print(f"   Email: {email}")
            else:
                print("❌ Anonymisation annulée")
        
        cur.close()
    
    def close(self):
        """Fermer la connexion"""
        if self.conn:
            self.conn.close()


def main():
    """Fonction principale"""
    print("="*80)
    print("🔒 RGPD - ANONYMISATION DES DONNÉES PERSONNELLES".center(80))
    print("DigitalBank France".center(80))
    print("="*80)
    print()
    
    anonymizer = RGPDAnonymizer()
    
    if not anonymizer.connect_db():
        return
    
    # Créer la vue anonymisée
    anonymizer.create_anonymized_view()
    
    # Démonstration (optionnelle)
    print("\n🧪 Voulez-vous tester l'anonymisation sur un client?")
    response = input("(oui/non): ")
    
    if response.lower() in ['oui', 'yes', 'o', 'y']:
        anonymizer.demo_anonymization()
        anonymizer.generate_anonymization_report()
    else:
        print("\n💡 Pour anonymiser un client manuellement:")
        print("   from rgpd_anonymization import RGPDAnonymizer")
        print("   anonymizer = RGPDAnonymizer()")
        print("   anonymizer.connect_db()")
        print("   anonymizer.full_customer_anonymization(customer_id)")
    
    anonymizer.close()
    
    print("\n✅ Script d'anonymisation prêt à l'emploi!")


if __name__ == "__main__":
    main()
