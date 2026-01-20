#!/usr/bin/env python3
"""
Script de statistiques avancées - DigitalBank France
Génération de rapports et recommandations de sécurité

Auteur: Sofia
Date: 2026-01-19
"""

import psycopg2
from datetime import datetime
from collections import Counter

DB_CONFIG = {
    'dbname': 'digitalbank',
    'user': 'postgres',
    'host': 'localhost',
    'port': 5432
}

class SecurityStats:
    """Génération de statistiques de sécurité"""
    
    def __init__(self):
        self.conn = psycopg2.connect(**DB_CONFIG)
    
    def get_login_stats(self):
        """Statistiques globales sur les connexions"""
        cursor = self.conn.cursor()
        
        print("\n" + "=" * 80)
        print("📊 STATISTIQUES GLOBALES DES CONNEXIONS".center(80))
        print("=" * 80)
        
        # Total des tentatives
        cursor.execute("SELECT COUNT(*) FROM login_attempts;")
        total = cursor.fetchone()[0]
        print(f"\n📌 Total des tentatives: {total}")
        
        # Réussies vs échouées
        cursor.execute("SELECT success, COUNT(*) FROM login_attempts GROUP BY success;")
        for success, count in cursor.fetchall():
            status = "✅ Réussies" if success else "❌ Échouées"
            percentage = (count / total * 100) if total > 0 else 0
            print(f"   {status}: {count} ({percentage:.1f}%)")
        
        # Top 5 des user agents
        print(f"\n🖥️  TOP 5 User-Agents:")
        cursor.execute("""
            SELECT user_agent, COUNT(*) as count 
            FROM login_attempts 
            GROUP BY user_agent 
            ORDER BY count DESC 
            LIMIT 5;
        """)
        for i, (ua, count) in enumerate(cursor.fetchall(), 1):
            print(f"   {i}. {ua[:60]:60} ({count})")
        
        # Raisons d'échec
        print(f"\n❌ Raisons d'échec:")
        cursor.execute("""
            SELECT failure_reason, COUNT(*) as count 
            FROM login_attempts 
            WHERE success = FALSE AND failure_reason IS NOT NULL
            GROUP BY failure_reason 
            ORDER BY count DESC;
        """)
        for reason, count in cursor.fetchall():
            print(f"   • {reason:20} : {count}")
        
        cursor.close()
    
    def analyze_time_patterns(self):
        """Analyser les patterns temporels"""
        cursor = self.conn.cursor()
        
        print("\n" + "=" * 80)
        print("⏰ ANALYSE DES PATTERNS TEMPORELS".center(80))
        print("=" * 80)
        
        # Activité par heure
        cursor.execute("""
            SELECT EXTRACT(HOUR FROM timestamp) as hour, COUNT(*) as attempts
            FROM login_attempts
            GROUP BY hour
            ORDER BY hour;
        """)
        
        print(f"\n📈 Répartition des tentatives par heure:")
        results = cursor.fetchall()
        if results:
            max_attempts = max(count for _, count in results)
            for hour, attempts in results:
                bar_length = int((attempts / max_attempts) * 40) if max_attempts > 0 else 0
                bar = "█" * bar_length
                print(f"   {int(hour):02d}h: {bar} {attempts}")
        
        cursor.close()
    
    def generate_recommendations(self):
        """Générer des recommandations de sécurité"""
        cursor = self.conn.cursor()
        
        print("\n" + "=" * 80)
        print("💡 RECOMMANDATIONS DE SÉCURITÉ".center(80))
        print("=" * 80 + "\n")
        
        recommendations = []
        
        # Vérifier les tentatives de brute force
        cursor.execute("""
            SELECT COUNT(*) FROM (
                SELECT ip_address, COUNT(*) as attempts 
                FROM login_attempts 
                WHERE success = FALSE 
                GROUP BY ip_address 
                HAVING COUNT(*) >= 3
            ) as suspicious_ips;
        """)
        brute_force_ips = cursor.fetchone()[0]
        if brute_force_ips > 0:
            recommendations.append(
                f"🔴 CRITIQUE: {brute_force_ips} IP(s) avec tentatives de brute force détectées\n"
                f"   → Implémenter un système de blocage automatique après 3 tentatives échouées\n"
                f"   → Ajouter un CAPTCHA après 2 échecs"
            )
        
        # Vérifier les tentatives admin
        cursor.execute("""
            SELECT COUNT(*) FROM login_attempts 
            WHERE email LIKE '%admin%' OR email LIKE '%root%';
        """)
        admin_attempts = cursor.fetchone()[0]
        if admin_attempts > 0:
            recommendations.append(
                f"🟠 IMPORTANT: {admin_attempts} tentative(s) d'accès à des comptes admin\n"
                f"   → Renforcer l'authentification des comptes admin (MFA obligatoire)\n"
                f"   → Restreindre l'accès admin à des IP whitelistées"
            )
        
        # Vérifier les connexions externes
        cursor.execute("""
            SELECT COUNT(DISTINCT ip_address) FROM login_attempts 
            WHERE ip_address NOT LIKE '192.168.%' 
              AND ip_address NOT LIKE '10.%'
              AND ip_address NOT LIKE '127.%';
        """)
        external_ips = cursor.fetchone()[0]
        if external_ips > 0:
            recommendations.append(
                f"🟡 ATTENTION: {external_ips} IP(s) externe(s) détectée(s)\n"
                f"   → Implémenter une détection géographique (GeoIP)\n"
                f"   → Alerter les utilisateurs en cas de connexion depuis un nouveau pays"
            )
        
        # Recommandations générales
        recommendations.append(
            f"✅ BONNES PRATIQUES:\n"
            f"   → Activer les logs d'audit détaillés\n"
            f"   → Mettre en place une surveillance en temps réel\n"
            f"   → Implémenter un système de rate limiting\n"
            f"   → Rotation régulière des mots de passe\n"
            f"   → Formation des utilisateurs à la sécurité"
        )
        
        # Affichage
        for i, rec in enumerate(recommendations, 1):
            print(f"{i}. {rec}\n")
        
        cursor.close()
    
    def export_suspicious_ips_to_csv(self, filename='detected_suspicious_ips.csv'):
        """Exporter les IP suspectes détectées vers un CSV"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            SELECT 
                ip_address,
                COUNT(*) as total_attempts,
                SUM(CASE WHEN success = FALSE THEN 1 ELSE 0 END) as failed_attempts,
                MIN(timestamp) as first_seen,
                MAX(timestamp) as last_seen
            FROM login_attempts
            GROUP BY ip_address
            HAVING SUM(CASE WHEN success = FALSE THEN 1 ELSE 0 END) >= 3
            ORDER BY failed_attempts DESC;
        """)
        
        import csv
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['ip_address', 'total_attempts', 'failed_attempts', 
                           'threat_level', 'first_seen', 'last_seen'])
            
            for row in cursor.fetchall():
                ip, total, failed, first, last = row
                # Déterminer le niveau de menace
                if failed >= 10:
                    level = 'HIGH'
                elif failed >= 5:
                    level = 'MEDIUM'
                else:
                    level = 'LOW'
                
                writer.writerow([ip, total, failed, level, first, last])
        
        print(f"\n✅ IP suspectes exportées dans: {filename}")
        cursor.close()
    
    def close(self):
        """Fermer la connexion"""
        if self.conn:
            self.conn.close()


def main():
    print("=" * 80)
    print("📈 DIGITALBANK - STATISTIQUES AVANCÉES DE SÉCURITÉ".center(80))
    print("=" * 80)
    
    stats = SecurityStats()
    
    stats.get_login_stats()
    stats.analyze_time_patterns()
    stats.generate_recommendations()
    stats.export_suspicious_ips_to_csv()
    
    stats.close()
    
    print("\n✅ Analyse statistique terminée!")


if __name__ == "__main__":
    main()
