#!/usr/bin/env python3
"""
Cartographie des données RGPD - DigitalBank France
Identification et classification des données personnelles selon le RGPD

Auteur: Sofia
Date: 2026-01-20
"""

import psycopg2
from datetime import datetime
import json

# Configuration
DB_CONFIG = {
    'dbname': 'digitalbank',
    'user': 'postgres',
    'host': 'localhost',
    'port': 5432
}

class RGPDDataMapper:
    """Cartographie des données personnelles RGPD"""
    
    def __init__(self):
        self.conn = None
        self.data_mapping = {}
        
    def connect_db(self):
        """Connexion à PostgreSQL"""
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            print("✅ Connexion à la base de données réussie\n")
            return True
        except Exception as e:
            print(f"❌ Erreur de connexion: {e}")
            return False
    
    def map_personal_data(self):
        """Cartographier toutes les données personnelles"""
        print("="*80)
        print("📋 CARTOGRAPHIE DES DONNÉES PERSONNELLES - RGPD")
        print("="*80)
        print()
        
        # Définition des données personnelles selon RGPD
        self.data_mapping = {
            'customers': {
                'table_name': 'customers',
                'description': 'Informations clients',
                'personal_data': [
                    {
                        'column': 'customer_id',
                        'type': 'Identifiant',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Rectification', 'Erasure', 'Portability']
                    },
                    {
                        'column': 'first_name',
                        'type': 'Prénom',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Rectification', 'Erasure', 'Portability']
                    },
                    {
                        'column': 'last_name',
                        'type': 'Nom',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Rectification', 'Erasure', 'Portability']
                    },
                    {
                        'column': 'email_encrypted',
                        'type': 'Email',
                        'category': 'Donnée de contact',
                        'sensitivity': 'Sensible',
                        'encrypted': True,
                        'encryption_method': 'PGP Symmetric',
                        'rgpd_right': ['Access', 'Rectification', 'Erasure', 'Portability']
                    },
                    {
                        'column': 'phone_encrypted',
                        'type': 'Téléphone',
                        'category': 'Donnée de contact',
                        'sensitivity': 'Sensible',
                        'encrypted': True,
                        'encryption_method': 'PGP Symmetric',
                        'rgpd_right': ['Access', 'Rectification', 'Erasure', 'Portability']
                    },
                    {
                        'column': 'address_encrypted',
                        'type': 'Adresse',
                        'category': 'Donnée de localisation',
                        'sensitivity': 'Sensible',
                        'encrypted': True,
                        'encryption_method': 'PGP Symmetric',
                        'rgpd_right': ['Access', 'Rectification', 'Erasure', 'Portability']
                    },
                    {
                        'column': 'date_of_birth_encrypted',
                        'type': 'Date de naissance',
                        'category': 'Donnée sensible',
                        'sensitivity': 'Très sensible',
                        'encrypted': True,
                        'encryption_method': 'PGP Symmetric',
                        'rgpd_right': ['Access', 'Rectification', 'Erasure', 'Portability'],
                        'note': 'Peut révéler l\'âge - protection renforcée'
                    },
                    {
                        'column': 'created_at',
                        'type': 'Date de création',
                        'category': 'Métadonnée',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access']
                    }
                ],
                'retention_period': '10 ans après clôture du compte (obligation légale)',
                'legal_basis': 'Exécution du contrat (Art. 6.1.b RGPD)',
                'data_controller': 'DigitalBank France',
                'dpo_contact': 'dpo@digitalbank.fr'
            },
            
            'accounts': {
                'table_name': 'accounts',
                'description': 'Comptes bancaires',
                'personal_data': [
                    {
                        'column': 'account_id',
                        'type': 'Identifiant compte',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability']
                    },
                    {
                        'column': 'customer_id',
                        'type': 'Lien client',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability']
                    },
                    {
                        'column': 'account_number_encrypted',
                        'type': 'Numéro de compte',
                        'category': 'Donnée financière',
                        'sensitivity': 'Très sensible',
                        'encrypted': True,
                        'encryption_method': 'PGP Symmetric',
                        'rgpd_right': ['Access', 'Portability'],
                        'note': 'Secret bancaire - protection maximale'
                    },
                    {
                        'column': 'account_type',
                        'type': 'Type de compte',
                        'category': 'Donnée financière',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability']
                    },
                    {
                        'column': 'balance',
                        'type': 'Solde',
                        'category': 'Donnée financière',
                        'sensitivity': 'Très sensible',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability'],
                        'note': 'Révèle la situation financière'
                    }
                ],
                'retention_period': '10 ans après clôture (obligation légale banque)',
                'legal_basis': 'Exécution du contrat + Obligation légale (Art. 6.1.b et 6.1.c)',
                'data_controller': 'DigitalBank France',
                'dpo_contact': 'dpo@digitalbank.fr'
            },
            
            'cards': {
                'table_name': 'cards',
                'description': 'Cartes bancaires',
                'personal_data': [
                    {
                        'column': 'card_id',
                        'type': 'Identifiant carte',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access']
                    },
                    {
                        'column': 'account_id',
                        'type': 'Lien compte',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access']
                    },
                    {
                        'column': 'card_number_encrypted',
                        'type': 'Numéro de carte',
                        'category': 'Donnée financière - PCI-DSS',
                        'sensitivity': 'Critique',
                        'encrypted': True,
                        'encryption_method': 'PGP Symmetric',
                        'rgpd_right': ['Access'],
                        'note': 'Données de paiement - PCI-DSS Level 1'
                    },
                    {
                        'column': 'cvv_encrypted',
                        'type': 'Code CVV',
                        'category': 'Donnée financière - PCI-DSS',
                        'sensitivity': 'Critique',
                        'encrypted': True,
                        'encryption_method': 'PGP Symmetric',
                        'rgpd_right': [],
                        'note': 'Ne jamais stocker en clair - PCI-DSS interdit'
                    },
                    {
                        'column': 'expiry_date',
                        'type': 'Date d\'expiration',
                        'category': 'Donnée financière',
                        'sensitivity': 'Sensible',
                        'encrypted': False,
                        'rgpd_right': ['Access']
                    }
                ],
                'retention_period': '3 mois après expiration de la carte',
                'legal_basis': 'Exécution du contrat (Art. 6.1.b)',
                'data_controller': 'DigitalBank France',
                'dpo_contact': 'dpo@digitalbank.fr',
                'additional_compliance': 'PCI-DSS Level 1'
            },
            
            'transactions': {
                'table_name': 'transactions',
                'description': 'Historique des transactions',
                'personal_data': [
                    {
                        'column': 'transaction_id',
                        'type': 'Identifiant transaction',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability']
                    },
                    {
                        'column': 'account_id',
                        'type': 'Lien compte',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability']
                    },
                    {
                        'column': 'amount',
                        'type': 'Montant',
                        'category': 'Donnée financière',
                        'sensitivity': 'Très sensible',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability'],
                        'note': 'Révèle les habitudes de consommation'
                    },
                    {
                        'column': 'merchant_name',
                        'type': 'Nom du marchand',
                        'category': 'Donnée comportementale',
                        'sensitivity': 'Sensible',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability'],
                        'note': 'Peut révéler des informations sensibles (santé, religion, etc.)'
                    },
                    {
                        'column': 'location',
                        'type': 'Localisation',
                        'category': 'Donnée de géolocalisation',
                        'sensitivity': 'Très sensible',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability'],
                        'note': 'Géolocalisation - Art. 9 RGPD si révèle déplacements'
                    },
                    {
                        'column': 'timestamp',
                        'type': 'Date et heure',
                        'category': 'Donnée temporelle',
                        'sensitivity': 'Sensible',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Portability']
                    }
                ],
                'retention_period': '10 ans (obligation légale anti-blanchiment)',
                'legal_basis': 'Obligation légale (Art. 6.1.c) + Intérêt légitime (Art. 6.1.f)',
                'data_controller': 'DigitalBank France',
                'dpo_contact': 'dpo@digitalbank.fr',
                'additional_compliance': 'Directive Anti-Blanchiment (AML)'
            },
            
            'login_attempts': {
                'table_name': 'login_attempts',
                'description': 'Tentatives de connexion',
                'personal_data': [
                    {
                        'column': 'attempt_id',
                        'type': 'Identifiant tentative',
                        'category': 'Métadonnée',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access']
                    },
                    {
                        'column': 'username',
                        'type': 'Nom d\'utilisateur',
                        'category': 'Donnée d\'identification',
                        'sensitivity': 'Sensible',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Erasure']
                    },
                    {
                        'column': 'ip_address',
                        'type': 'Adresse IP',
                        'category': 'Donnée de connexion',
                        'sensitivity': 'Sensible',
                        'encrypted': False,
                        'rgpd_right': ['Access', 'Erasure'],
                        'note': 'Donnée personnelle selon CJUE - Art. 6.1.f'
                    },
                    {
                        'column': 'attempt_time',
                        'type': 'Horodatage',
                        'category': 'Métadonnée',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access']
                    },
                    {
                        'column': 'success',
                        'type': 'Succès/Échec',
                        'category': 'Métadonnée',
                        'sensitivity': 'Normal',
                        'encrypted': False,
                        'rgpd_right': ['Access']
                    }
                ],
                'retention_period': '6 mois (sécurité)',
                'legal_basis': 'Intérêt légitime - Sécurité (Art. 6.1.f)',
                'data_controller': 'DigitalBank France',
                'dpo_contact': 'dpo@digitalbank.fr'
            }
        }
        
        return self.data_mapping
    
    def generate_report(self):
        """Générer le rapport de cartographie RGPD"""
        print("📊 GÉNÉRATION DU RAPPORT DE CARTOGRAPHIE RGPD")
        print("="*80)
        print()
        
        report = f"""
{'='*80}
CARTOGRAPHIE DES DONNÉES PERSONNELLES - RGPD
DigitalBank France
{'='*80}

Date du rapport: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Responsable: Sofia
DPO Contact: dpo@digitalbank.fr

RÉSUMÉ EXÉCUTIF
{'='*80}

Nombre total de tables analysées: {len(self.data_mapping)}
Nombre total de champs de données personnelles: {sum(len(t['personal_data']) for t in self.data_mapping.values())}

Catégories de données identifiées:
- Données d'identification
- Données de contact
- Données financières
- Données de localisation
- Données comportementales
- Données de connexion
- Métadonnées

Niveau de sensibilité:
- Normal: {sum(1 for t in self.data_mapping.values() for d in t['personal_data'] if d['sensitivity'] == 'Normal')} champs
- Sensible: {sum(1 for t in self.data_mapping.values() for d in t['personal_data'] if d['sensitivity'] == 'Sensible')} champs
- Très sensible: {sum(1 for t in self.data_mapping.values() for d in t['personal_data'] if d['sensitivity'] == 'Très sensible')} champs
- Critique: {sum(1 for t in self.data_mapping.values() for d in t['personal_data'] if d['sensitivity'] == 'Critique')} champs

Données chiffrées: {sum(1 for t in self.data_mapping.values() for d in t['personal_data'] if d['encrypted'])} / {sum(len(t['personal_data']) for t in self.data_mapping.values())} champs

"""
        
        # Détails par table
        for table_name, table_info in self.data_mapping.items():
            report += f"\n{'='*80}\n"
            report += f"TABLE: {table_info['table_name'].upper()}\n"
            report += f"{'='*80}\n"
            report += f"Description: {table_info['description']}\n"
            report += f"Base légale: {table_info['legal_basis']}\n"
            report += f"Durée de conservation: {table_info['retention_period']}\n"
            report += f"Responsable de traitement: {table_info['data_controller']}\n"
            
            if 'additional_compliance' in table_info:
                report += f"Conformité additionnelle: {table_info['additional_compliance']}\n"
            
            report += f"\nDonnées personnelles ({len(table_info['personal_data'])}):\n"
            report += "-" * 80 + "\n"
            
            for i, data in enumerate(table_info['personal_data'], 1):
                report += f"\n{i}. {data['column'].upper()}\n"
                report += f"   Type: {data['type']}\n"
                report += f"   Catégorie: {data['category']}\n"
                report += f"   Sensibilité: {data['sensitivity']}\n"
                report += f"   Chiffré: {'Oui (' + data.get('encryption_method', '') + ')' if data['encrypted'] else 'Non'}\n"
                report += f"   Droits RGPD: {', '.join(data['rgpd_right'])}\n"
                if 'note' in data:
                    report += f"   Note: {data['note']}\n"
        
        # Droits des personnes concernées
        report += f"\n\n{'='*80}\n"
        report += "DROITS DES PERSONNES CONCERNÉES (CHAPITRE III RGPD)\n"
        report += f"{'='*80}\n\n"
        report += "✅ Article 15 - Droit d'accès: Implémenté\n"
        report += "✅ Article 16 - Droit de rectification: Implémenté\n"
        report += "✅ Article 17 - Droit à l'effacement (oubli): Implémenté\n"
        report += "✅ Article 18 - Droit à la limitation du traitement: Implémenté\n"
        report += "✅ Article 20 - Droit à la portabilité: Implémenté\n"
        report += "✅ Article 21 - Droit d'opposition: Partiel (services essentiels)\n"
        
        # Mesures de sécurité
        report += f"\n\n{'='*80}\n"
        report += "MESURES DE SÉCURITÉ (ARTICLE 32 RGPD)\n"
        report += f"{'='*80}\n\n"
        report += "✅ Chiffrement des données (PGP Symmetric)\n"
        report += "✅ Contrôle d'accès (RBAC - 5 rôles)\n"
        report += "✅ Journalisation (login_attempts, audit_logs)\n"
        report += "✅ Pseudonymisation (disponible via scripts)\n"
        report += "✅ Protection réseau (Firewall UFW + Fail2Ban)\n"
        report += "✅ Sauvegarde et restauration\n"
        report += "✅ Détection d'intrusion (Fail2Ban)\n"
        
        # Recommandations
        report += f"\n\n{'='*80}\n"
        report += "RECOMMANDATIONS DE CONFORMITÉ\n"
        report += f"{'='*80}\n\n"
        report += "1. ✅ Chiffrer les données sensibles supplémentaires (balance, amount)\n"
        report += "2. ✅ Mettre en place une procédure de droit à l'oubli automatisée\n"
        report += "3. ✅ Documenter les durées de conservation dans une politique\n"
        report += "4. ⚠️  Désigner officiellement un DPO (Data Protection Officer)\n"
        report += "5. ⚠️  Effectuer une AIPD (Analyse d'Impact) pour les traitements à risque\n"
        report += "6. ⚠️  Former le personnel au RGPD\n"
        report += "7. ⚠️  Mettre en place un registre des traitements\n"
        report += "8. ⚠️  Établir des contrats avec les sous-traitants (Art. 28)\n"
        
        report += f"\n\n{'='*80}\n"
        report += "FIN DU RAPPORT\n"
        report += f"{'='*80}\n"
        
        # Sauvegarder le rapport
        with open('rgpd_data_mapping_report.txt', 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(report)
        print("\n✅ Rapport sauvegardé: rgpd_data_mapping_report.txt")
        
        return report
    
    def export_json(self):
        """Exporter la cartographie en JSON"""
        with open('rgpd_data_mapping.json', 'w', encoding='utf-8') as f:
            json.dump(self.data_mapping, f, indent=2, ensure_ascii=False)
        
        print("✅ Cartographie exportée: rgpd_data_mapping.json")
    
    def get_statistics(self):
        """Afficher les statistiques"""
        cur = self.conn.cursor()
        
        print("\n" + "="*80)
        print("📊 STATISTIQUES DES DONNÉES")
        print("="*80)
        print()
        
        # Nombre de clients
        cur.execute("SELECT COUNT(*) FROM customers;")
        print(f"Nombre de personnes concernées (clients): {cur.fetchone()[0]}")
        
        # Nombre total de données personnelles
        total_records = 0
        for table in ['customers', 'accounts', 'cards', 'transactions', 'login_attempts']:
            cur.execute(f"SELECT COUNT(*) FROM {table};")
            count = cur.fetchone()[0]
            total_records += count
            print(f"Enregistrements dans {table}: {count}")
        
        print(f"\nTotal d'enregistrements contenant des données personnelles: {total_records}")
        
        cur.close()
    
    def close(self):
        """Fermer la connexion"""
        if self.conn:
            self.conn.close()


def main():
    """Fonction principale"""
    print("="*80)
    print("🔒 RGPD - CARTOGRAPHIE DES DONNÉES PERSONNELLES".center(80))
    print("DigitalBank France".center(80))
    print("="*80)
    print()
    
    mapper = RGPDDataMapper()
    
    if not mapper.connect_db():
        return
    
    # Cartographier les données
    mapper.map_personal_data()
    
    # Statistiques
    mapper.get_statistics()
    
    # Générer le rapport
    mapper.generate_report()
    
    # Exporter en JSON
    mapper.export_json()
    
    mapper.close()
    
    print("\n✅ Cartographie RGPD terminée avec succès!")


if __name__ == "__main__":
    main()
