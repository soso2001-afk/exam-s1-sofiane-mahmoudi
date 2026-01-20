#!/usr/bin/env python3
"""
Machine Learning pour détection de fraudes - DigitalBank France
Entraînement de modèles (Random Forest + Isolation Forest) sur 50k transactions

Auteur: Sofia
Date: 2026-01-19
"""

import psycopg2
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import random
import warnings
warnings.filterwarnings('ignore')

# Configuration
DB_CONFIG = {
    'dbname': 'digitalbank',
    'user': 'postgres',
    'host': 'localhost',
    'port': 5432
}

TARGET_TRANSACTIONS = 50000
FRAUD_RATE = 0.02  # 2% de fraudes (réaliste pour une banque)

class FraudDetectionML:
    """Système de détection de fraudes par Machine Learning"""
    
    def __init__(self):
        self.conn = None
        self.real_data = None
        self.synthetic_data = None
        self.full_dataset = None
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.rf_model = None
        self.if_model = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        
    def connect_db(self):
        """Connexion à PostgreSQL"""
        try:
            self.conn = psycopg2.connect(**DB_CONFIG)
            print("✅ Connexion à la base de données réussie")
            return True
        except Exception as e:
            print(f"❌ Erreur de connexion: {e}")
            return False
    
    def load_real_transactions(self):
        """Charger les vraies transactions depuis la base"""
        print("\n📊 Chargement des transactions réelles...")
        
        query = """
            SELECT 
                transaction_id,
                account_id,
                transaction_type,
                amount,
                currency,
                merchant_name,
                merchant_category,
                location,
                timestamp,
                status,
                is_fraud
            FROM transactions;
        """
        
        self.real_data = pd.read_sql_query(query, self.conn)
        print(f"✅ {len(self.real_data)} transactions réelles chargées")
        print(f"   - Fraudes: {self.real_data['is_fraud'].sum()} ({self.real_data['is_fraud'].mean()*100:.1f}%)")
        
        return self.real_data
    
    def generate_synthetic_transactions(self, n_transactions):
        """Générer des transactions synthétiques réalistes"""
        print(f"\n🔬 Génération de {n_transactions} transactions synthétiques...")
        
        # Paramètres basés sur les données réelles
        transaction_types = ['payment', 'deposit', 'transfer', 'withdrawal', 'fee']
        merchants = [
            'Amazon.fr', 'Carrefour', 'SNCF', 'EDF', 'Orange',
            'Netflix', 'Spotify', 'Uber', 'Deliveroo', 'Fnac',
            'Decathlon', 'Zara', 'H&M', 'Apple Store', 'Google Play',
            'Shell', 'Total', 'Pharmacie', 'Boulangerie', 'Restaurant',
            # Merchants suspects pour fraudes
            'Unknown Merchant', 'Gift Cards Store', 'Bitcoin ATM', 
            'Casino', 'Luxury Goods Store', 'Wire Transfer Service'
        ]
        
        categories = [
            'Groceries', 'Travel', 'Utilities', 'Entertainment', 'Electronics',
            'Clothing', 'Fuel', 'Health', 'Food & Beverage', 'Online Shopping',
            'Transport', 'Telecommunications', 'Unknown', 'Gambling', 'Cryptocurrency'
        ]
        
        locations = [
            'Paris, France', 'Lyon, France', 'Marseille, France', 'Toulouse, France',
            'Nice, France', 'Bordeaux, France', 'Lille, France', 'Strasbourg, France',
            'Online', 'Rennes, France', 'Nantes, France',
            # Locations suspectes pour fraudes
            'Dubai, UAE', 'Hong Kong', 'Nigeria', 'Russia', 'Unknown',
            'Las Vegas, USA', 'Macao, China'
        ]
        
        synthetic = []
        base_date = datetime.now() - timedelta(days=365)
        
        for i in range(n_transactions):
            # Déterminer si c'est une fraude (2% de fraudes)
            is_fraud = random.random() < FRAUD_RATE
            
            if is_fraud:
                # Transaction frauduleuse: patterns suspects
                transaction_type = random.choice(['payment', 'transfer'])
                amount = -random.uniform(500, 5000)  # Montants élevés
                merchant = random.choice(merchants[-6:])  # Merchants suspects
                category = random.choice(categories[-3:])  # Catégories risquées
                location = random.choice(locations[-7:])  # Locations risquées
            else:
                # Transaction normale
                transaction_type = random.choice(transaction_types)
                if transaction_type == 'deposit':
                    amount = random.uniform(100, 3000)
                elif transaction_type == 'withdrawal':
                    amount = -random.uniform(20, 500)
                else:
                    amount = -random.uniform(5, 300)
                
                merchant = random.choice(merchants[:-6])
                category = random.choice(categories[:-3])
                location = random.choice(locations[:-7])
            
            # Générer la transaction
            timestamp = base_date + timedelta(
                days=random.randint(0, 365),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59)
            )
            
            transaction = {
                'transaction_id': 1000 + i,
                'account_id': random.randint(1, 13),
                'transaction_type': transaction_type,
                'amount': round(amount, 2),
                'currency': 'EUR',
                'merchant_name': merchant,
                'merchant_category': category,
                'location': location,
                'timestamp': timestamp,
                'status': 'completed',
                'is_fraud': is_fraud
            }
            
            synthetic.append(transaction)
        
        self.synthetic_data = pd.DataFrame(synthetic)
        
        fraud_count = self.synthetic_data['is_fraud'].sum()
        print(f"✅ {n_transactions} transactions synthétiques générées")
        print(f"   - Fraudes: {fraud_count} ({fraud_count/n_transactions*100:.1f}%)")
        
        return self.synthetic_data
    
    def prepare_features(self, df):
        """Préparer les features pour le ML"""
        print("\n🔧 Préparation des features...")
        
        df = df.copy()
        
        # Features temporelles
        df['hour'] = pd.to_datetime(df['timestamp']).dt.hour
        df['day_of_week'] = pd.to_datetime(df['timestamp']).dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        df['is_night'] = ((df['hour'] >= 22) | (df['hour'] <= 6)).astype(int)
        
        # Features montant
        df['amount_abs'] = df['amount'].abs()
        df['is_large_amount'] = (df['amount_abs'] > 1000).astype(int)
        
        # Features catégorielles
        suspicious_merchants = ['Unknown', 'Gift Cards', 'Bitcoin', 'Casino', 'Wire Transfer']
        df['is_suspicious_merchant'] = df['merchant_name'].apply(
            lambda x: any(s in str(x) for s in suspicious_merchants)
        ).astype(int)
        
        suspicious_categories = ['Unknown', 'Gambling', 'Cryptocurrency']
        df['is_suspicious_category'] = df['merchant_category'].isin(suspicious_categories).astype(int)
        
        suspicious_locations = ['Dubai', 'Hong Kong', 'Nigeria', 'Russia', 'Unknown', 'Las Vegas', 'Macao']
        df['is_suspicious_location'] = df['location'].apply(
            lambda x: any(s in str(x) for s in suspicious_locations)
        ).astype(int)
        
        df['is_online'] = (df['location'] == 'Online').astype(int)
        
        # Encodage des variables catégorielles
        categorical_columns = ['transaction_type', 'merchant_category']
        
        for col in categorical_columns:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                self.label_encoders[col].fit(df[col].astype(str))
            df[f'{col}_encoded'] = self.label_encoders[col].transform(df[col].astype(str))
        
        print(f"✅ Features préparées: {df.shape[1]} colonnes")
        
        return df
    
    def create_dataset(self):
        """Créer le dataset complet"""
        print("\n📦 Création du dataset complet...")
        
        # Combiner données réelles et synthétiques
        self.full_dataset = pd.concat([self.real_data, self.synthetic_data], ignore_index=True)
        
        # Préparer les features
        self.full_dataset = self.prepare_features(self.full_dataset)
        
        print(f"✅ Dataset complet: {len(self.full_dataset)} transactions")
        print(f"   - Réelles: {len(self.real_data)}")
        print(f"   - Synthétiques: {len(self.synthetic_data)}")
        print(f"   - Fraudes totales: {self.full_dataset['is_fraud'].sum()} ({self.full_dataset['is_fraud'].mean()*100:.2f}%)")
        
        return self.full_dataset
    
    def split_data(self):
        """Séparer en train/test"""
        print("\n✂️  Séparation train/test...")
        
        # Features à utiliser pour le modèle
        feature_columns = [
            'amount_abs', 'hour', 'day_of_week', 'is_weekend', 'is_night',
            'is_large_amount', 'is_suspicious_merchant', 'is_suspicious_category',
            'is_suspicious_location', 'is_online',
            'transaction_type_encoded', 'merchant_category_encoded'
        ]
        
        X = self.full_dataset[feature_columns]
        y = self.full_dataset['is_fraud'].astype(int)
        
        # Split 80/20
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Normalisation
        self.X_train = pd.DataFrame(
            self.scaler.fit_transform(self.X_train),
            columns=feature_columns
        )
        self.X_test = pd.DataFrame(
            self.scaler.transform(self.X_test),
            columns=feature_columns
        )
        
        print(f"✅ Train: {len(self.X_train)} samples (fraudes: {self.y_train.sum()})")
        print(f"✅ Test:  {len(self.X_test)} samples (fraudes: {self.y_test.sum()})")
        
        return self.X_train, self.X_test, self.y_train, self.y_test
    
    def train_random_forest(self):
        """Entraîner le modèle Random Forest"""
        print("\n🌲 Entraînement du Random Forest...")
        
        self.rf_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=10,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'  # Important pour données déséquilibrées
        )
        
        self.rf_model.fit(self.X_train, self.y_train)
        
        # Prédictions
        y_pred = self.rf_model.predict(self.X_test)
        y_pred_proba = self.rf_model.predict_proba(self.X_test)[:, 1]
        
        # Métriques
        print("\n📊 Résultats Random Forest:")
        print(classification_report(self.y_test, y_pred, target_names=['Normal', 'Fraude']))
        
        # ROC-AUC
        roc_auc = roc_auc_score(self.y_test, y_pred_proba)
        print(f"\n🎯 ROC-AUC Score: {roc_auc:.4f}")
        
        # Matrice de confusion
        cm = confusion_matrix(self.y_test, y_pred)
        print(f"\n📋 Matrice de confusion:")
        print(f"   TN: {cm[0][0]:5d} | FP: {cm[0][1]:5d}")
        print(f"   FN: {cm[1][0]:5d} | TP: {cm[1][1]:5d}")
        
        # Feature importance
        feature_importance = pd.DataFrame({
            'feature': self.X_train.columns,
            'importance': self.rf_model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        print(f"\n🔝 Top 5 features importantes:")
        for idx, row in feature_importance.head().iterrows():
            print(f"   {row['feature']:30s}: {row['importance']:.4f}")
        
        return self.rf_model, y_pred, y_pred_proba
    
    def train_isolation_forest(self):
        """Entraîner le modèle Isolation Forest (détection d'anomalies)"""
        print("\n🌳 Entraînement de l'Isolation Forest...")
        
        self.if_model = IsolationForest(
            n_estimators=100,
            contamination=FRAUD_RATE,  # Proportion attendue d'anomalies
            random_state=42,
            n_jobs=-1
        )
        
        # Entraîner sur toutes les données (unsupervised)
        self.if_model.fit(self.X_train)
        
        # Prédictions (-1 = anomalie/fraude, 1 = normal)
        y_pred_if = self.if_model.predict(self.X_test)
        y_pred_if = (y_pred_if == -1).astype(int)  # Convertir en 0/1
        
        # Scores d'anomalie
        anomaly_scores = -self.if_model.score_samples(self.X_test)  # Plus le score est élevé, plus c'est anormal
        
        # Métriques
        print("\n📊 Résultats Isolation Forest:")
        print(classification_report(self.y_test, y_pred_if, target_names=['Normal', 'Fraude']))
        
        # ROC-AUC
        roc_auc = roc_auc_score(self.y_test, anomaly_scores)
        print(f"\n🎯 ROC-AUC Score: {roc_auc:.4f}")
        
        return self.if_model, y_pred_if, anomaly_scores
    
    def compare_models(self):
        """Comparer les deux modèles"""
        print("\n" + "="*80)
        print("📊 COMPARAISON DES MODÈLES".center(80))
        print("="*80)
        
        # Random Forest
        rf_pred = self.rf_model.predict(self.X_test)
        rf_proba = self.rf_model.predict_proba(self.X_test)[:, 1]
        
        # Isolation Forest
        if_pred = self.if_model.predict(self.X_test)
        if_pred = (if_pred == -1).astype(int)
        if_scores = -self.if_model.score_samples(self.X_test)
        
        # Métriques
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
        
        models = {
            'Random Forest': (rf_pred, rf_proba),
            'Isolation Forest': (if_pred, if_scores)
        }
        
        results = []
        for name, (pred, scores) in models.items():
            results.append({
                'Modèle': name,
                'Accuracy': f"{accuracy_score(self.y_test, pred):.4f}",
                'Precision': f"{precision_score(self.y_test, pred):.4f}",
                'Recall': f"{recall_score(self.y_test, pred):.4f}",
                'F1-Score': f"{f1_score(self.y_test, pred):.4f}",
                'ROC-AUC': f"{roc_auc_score(self.y_test, scores):.4f}"
            })
        
        df_results = pd.DataFrame(results)
        print(df_results.to_string(index=False))
        
        print("\n💡 Recommandation:")
        if float(df_results.iloc[0]['F1-Score']) > float(df_results.iloc[1]['F1-Score']):
            print("   ✅ Random Forest est plus performant pour ce cas d'usage")
        else:
            print("   ✅ Isolation Forest est plus performant pour ce cas d'usage")
    
    def save_models(self):
        """Sauvegarder les modèles"""
        import pickle
        
        print("\n💾 Sauvegarde des modèles...")
        
        with open('random_forest_model.pkl', 'wb') as f:
            pickle.dump(self.rf_model, f)
        
        with open('isolation_forest_model.pkl', 'wb') as f:
            pickle.dump(self.if_model, f)
        
        with open('scaler.pkl', 'wb') as f:
            pickle.dump(self.scaler, f)
        
        print("✅ Modèles sauvegardés:")
        print("   - random_forest_model.pkl")
        print("   - isolation_forest_model.pkl")
        print("   - scaler.pkl")
    
    def generate_report(self):
        """Générer un rapport complet"""
        report = f"""
{'='*80}
RAPPORT DE DÉTECTION DE FRAUDES - MACHINE LEARNING
DigitalBank France
{'='*80}

📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
👤 Analyste: Sofia

📊 DATASET
   - Transactions totales: {len(self.full_dataset):,}
   - Transactions réelles: {len(self.real_data)}
   - Transactions synthétiques: {len(self.synthetic_data):,}
   - Fraudes totales: {self.full_dataset['is_fraud'].sum()} ({self.full_dataset['is_fraud'].mean()*100:.2f}%)

🧪 DONNÉES D'ENTRAÎNEMENT
   - Train: {len(self.X_train):,} samples
   - Test: {len(self.X_test):,} samples
   - Features: {self.X_train.shape[1]}

🌲 RANDOM FOREST
   - N estimateurs: 100
   - Max depth: 10
   - Class weight: balanced

🌳 ISOLATION FOREST
   - N estimateurs: 100
   - Contamination: {FRAUD_RATE*100:.1f}%

✅ Modèles entraînés et sauvegardés avec succès!
{'='*80}
"""
        
        with open('ml_fraud_detection_report.txt', 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(report)
        print("✅ Rapport sauvegardé: ml_fraud_detection_report.txt")
    
    def close(self):
        """Fermer la connexion"""
        if self.conn:
            self.conn.close()


def main():
    """Fonction principale"""
    print("="*80)
    print("🤖 DIGITALBANK - MACHINE LEARNING POUR DÉTECTION DE FRAUDES".center(80))
    print("="*80)
    
    ml = FraudDetectionML()
    
    # Connexion et chargement
    if not ml.connect_db():
        return
    
    ml.load_real_transactions()
    
    # Générer données synthétiques pour atteindre 50k
    n_synthetic = TARGET_TRANSACTIONS - len(ml.real_data)
    ml.generate_synthetic_transactions(n_synthetic)
    
    # Préparer le dataset
    ml.create_dataset()
    ml.split_data()
    
    # Entraîner les modèles
    ml.train_random_forest()
    ml.train_isolation_forest()
    
    # Comparer
    ml.compare_models()
    
    # Sauvegarder
    ml.save_models()
    ml.generate_report()
    
    ml.close()
    
    print("\n✅ Pipeline ML terminé avec succès!")


if __name__ == "__main__":
    main()
