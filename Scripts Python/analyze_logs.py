#!/usr/bin/env python3
"""
Script d'analyse de logs - DigitalBank France
Détection d'IP suspectes et tentatives de connexion frauduleuses

Auteur: Sofia
Date: 2026-01-19
"""

import psycopg2
import csv
from datetime import datetime
from collections import defaultdict
import sys

# Configuration de la base de données
DB_CONFIG = {
    'dbname': 'digitalbank',
    'user': 'postgres',
    'host': 'localhost',
    'port': 5432
}

# Seuils de détection
THRESHOLD_FAILED_ATTEMPTS = 3  # Nombre de tentatives échouées considérées comme suspectes
THRESHOLD_TIME_WINDOW = 3600   # Fenêtre de temps en secondes (1 heure)

class IPAnalyzer:
    """Classe pour analyser les logs et détecter les IP suspectes"""
    
    def __init__(self):
        self.conn = None
        self.suspect_ips = {}
        self.detected_threats = []
        
    def connect_db(self):
        """Connexion à la base de données PostgreSQL"""
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            print("✅ Connexion à la base de données réussie")
            return True
        except Exception as e:
            print(f"❌ Erreur de connexion à la base: {e}")
            return False
    
    def load_suspect_ips_csv(self, filename='suspect_ips.csv'):
        """Charger la liste des IP suspectes depuis le fichier CSV"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    self.suspect_ips[row['ip_address']] = {
                        'threat_level': row['threat_level'],
                        'reason': row['reason'],
                        'num_attempts': int(row['num_attempts'])
                    }
            print(f"✅ Chargement de {len(self.suspect_ips)} IP suspectes depuis CSV")
            return True
        except FileNotFoundError:
            print(f"⚠️  Fichier {filename} non trouvé")
            return False
        except Exception as e:
            print(f"❌ Erreur lors du chargement du CSV: {e}")
            return False
    
    def analyze_login_attempts(self):
        """Analyser les tentatives de connexion dans la base de données"""
        print("\n🔍 Analyse des tentatives de connexion...")
        
        cursor = self.conn.cursor()
        
        # Requête pour récupérer les tentatives échouées groupées par IP
        query = """
            SELECT 
                ip_address,
                email,
                COUNT(*) as failed_attempts,
                MIN(timestamp) as first_attempt,
                MAX(timestamp) as last_attempt,
                user_agent
            FROM login_attempts
            WHERE success = FALSE
            GROUP BY ip_address, email, user_agent
            HAVING COUNT(*) >= %s
            ORDER BY failed_attempts DESC;
        """
        
        cursor.execute(query, (THRESHOLD_FAILED_ATTEMPTS,))
        results = cursor.fetchall()
        
        print(f"\n📊 IP avec {THRESHOLD_FAILED_ATTEMPTS}+ tentatives échouées:")
        print("-" * 100)
        
        for row in results:
            ip, email, attempts, first, last, user_agent = row
            
            # Déterminer le niveau de menace
            threat_level = self._calculate_threat_level(ip, attempts)
            
            threat = {
                'ip_address': ip,
                'email': email,
                'failed_attempts': attempts,
                'first_attempt': first,
                'last_attempt': last,
                'user_agent': user_agent,
                'threat_level': threat_level,
                'in_csv': ip in self.suspect_ips
            }
            
            self.detected_threats.append(threat)
            
            # Affichage
            csv_marker = "🚨 DANS CSV" if threat['in_csv'] else ""
            print(f"IP: {ip:15} | Tentatives: {attempts:3} | Email: {email:25} | {threat_level:6} {csv_marker}")
            print(f"   User-Agent: {user_agent}")
            print(f"   Période: {first} -> {last}")
            print("-" * 100)
        
        cursor.close()
        return len(results)
    
    def _calculate_threat_level(self, ip, attempts):
        """Calculer le niveau de menace d'une IP"""
        # Si l'IP est dans le CSV, utiliser ce niveau
        if ip in self.suspect_ips:
            return self.suspect_ips[ip]['threat_level']
        
        # Sinon, calculer selon le nombre de tentatives
        if attempts >= 10:
            return "HIGH"
        elif attempts >= 5:
            return "MEDIUM"
        else:
            return "LOW"
    
    def analyze_ip_patterns(self):
        """Analyser les patterns d'IP (ex: IPs non-locales)"""
        print("\n🌐 Analyse des patterns d'IP...")
        
        cursor = self.conn.cursor()
        
        # Trouver les IP qui ne sont pas dans le réseau local
        query = """
            SELECT DISTINCT ip_address, COUNT(*) as total_attempts
            FROM login_attempts
            WHERE ip_address NOT LIKE '192.168.%'
              AND ip_address NOT LIKE '127.%'
              AND ip_address NOT LIKE '10.%'
            GROUP BY ip_address
            ORDER BY total_attempts DESC;
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        print(f"\n📊 IP externes (non-locales):")
        print("-" * 60)
        
        for ip, attempts in results:
            in_csv = "🚨 SUSPECT (CSV)" if ip in self.suspect_ips else "ℹ️  Non référencée"
            print(f"IP: {ip:15} | Tentatives: {attempts:3} | {in_csv}")
        
        cursor.close()
        return len(results)
    
    def check_admin_probing(self):
        """Détecter les tentatives de connexion admin"""
        print("\n👤 Détection de probing sur comptes admin...")
        
        cursor = self.conn.cursor()
        
        query = """
            SELECT 
                ip_address,
                email,
                COUNT(*) as attempts,
                MAX(timestamp) as last_attempt
            FROM login_attempts
            WHERE email LIKE '%admin%' OR email LIKE '%root%'
            GROUP BY ip_address, email
            ORDER BY attempts DESC;
        """
        
        cursor.execute(query)
        results = cursor.fetchall()
        
        if results:
            print(f"\n⚠️  {len(results)} IP(s) ont tenté d'accéder à des comptes admin:")
            print("-" * 80)
            
            for ip, email, attempts, last in results:
                in_csv = "🚨 SUSPECT" if ip in self.suspect_ips else ""
                print(f"IP: {ip:15} | Email: {email:30} | Tentatives: {attempts:3} {in_csv}")
        else:
            print("✅ Aucune tentative d'accès admin détectée")
        
        cursor.close()
        return len(results)
    
    def generate_report(self):
        """Générer un rapport d'analyse"""
        print("\n" + "=" * 100)
        print("📋 RAPPORT D'ANALYSE DE SÉCURITÉ".center(100))
        print("=" * 100)
        
        print(f"\n📅 Date de l'analyse: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🗄️  Base de données: {DB_CONFIG['dbname']}")
        print(f"📁 IP suspectes connues (CSV): {len(self.suspect_ips)}")
        print(f"🚨 Menaces détectées: {len(self.detected_threats)}")
        
        # Statistiques par niveau de menace
        high = sum(1 for t in self.detected_threats if t['threat_level'] == 'HIGH')
        medium = sum(1 for t in self.detected_threats if t['threat_level'] == 'MEDIUM')
        low = sum(1 for t in self.detected_threats if t['threat_level'] == 'LOW')
        
        print(f"\n📊 Répartition par niveau:")
        print(f"   🔴 HIGH:   {high}")
        print(f"   🟠 MEDIUM: {medium}")
        print(f"   🟡 LOW:    {low}")
        
        # TOP 5 des IP les plus suspectes
        if self.detected_threats:
            print(f"\n🏆 TOP 5 IP les plus menaçantes:")
            sorted_threats = sorted(self.detected_threats, 
                                   key=lambda x: x['failed_attempts'], 
                                   reverse=True)[:5]
            
            for i, threat in enumerate(sorted_threats, 1):
                print(f"   {i}. {threat['ip_address']:15} - {threat['failed_attempts']} tentatives - {threat['threat_level']}")
        
        print("\n" + "=" * 100)
    
    def save_report_to_file(self, filename='security_analysis_report.txt'):
        """Sauvegarder le rapport dans un fichier"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("=" * 100 + "\n")
                f.write("RAPPORT D'ANALYSE DE SÉCURITÉ - DigitalBank France\n")
                f.write("=" * 100 + "\n\n")
                f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Analysé par: Sofia\n\n")
                
                f.write(f"📊 STATISTIQUES GLOBALES\n")
                f.write(f"   - IP suspectes connues (CSV): {len(self.suspect_ips)}\n")
                f.write(f"   - Menaces détectées: {len(self.detected_threats)}\n\n")
                
                f.write("🚨 DÉTAILS DES MENACES DÉTECTÉES\n")
                f.write("-" * 100 + "\n")
                
                for threat in self.detected_threats:
                    f.write(f"\nIP: {threat['ip_address']}\n")
                    f.write(f"   Email ciblé: {threat['email']}\n")
                    f.write(f"   Tentatives échouées: {threat['failed_attempts']}\n")
                    f.write(f"   Niveau de menace: {threat['threat_level']}\n")
                    f.write(f"   User-Agent: {threat['user_agent']}\n")
                    f.write(f"   Première tentative: {threat['first_attempt']}\n")
                    f.write(f"   Dernière tentative: {threat['last_attempt']}\n")
                    f.write(f"   Dans CSV suspect: {'OUI' if threat['in_csv'] else 'NON'}\n")
                    f.write("-" * 100 + "\n")
                
            print(f"\n✅ Rapport sauvegardé dans: {filename}")
            return True
        except Exception as e:
            print(f"❌ Erreur lors de la sauvegarde du rapport: {e}")
            return False
    
    def close(self):
        """Fermer la connexion à la base de données"""
        if self.conn:
            self.conn.close()
            print("\n✅ Connexion fermée")


def main():
    """Fonction principale"""
    print("=" * 100)
    print("🔐 DIGITALBANK FRANCE - ANALYSE DE SÉCURITÉ DES LOGS".center(100))
    print("=" * 100)
    
    analyzer = IPAnalyzer()
    
    # Connexion à la base
    if not analyzer.connect_db():
        sys.exit(1)
    
    # Charger les IP suspectes du CSV
    analyzer.load_suspect_ips_csv('suspect_ips.csv')
    
    # Analyses
    analyzer.analyze_login_attempts()
    analyzer.analyze_ip_patterns()
    analyzer.check_admin_probing()
    
    # Rapport
    analyzer.generate_report()
    analyzer.save_report_to_file()
    
    # Fermeture
    analyzer.close()
    
    print("\n✅ Analyse terminée avec succès!")


if __name__ == "__main__":
    main()
