#!/usr/bin/env python3
"""
Script de prédiction de fraudes - Utilisation des modèles entraînés
DigitalBank France

Auteur: Sofia
Date: 2026-01-19
"""

import pickle
import pandas as pd
import numpy as np
from datetime import datetime

# Charger les modèles
print("📦 Chargement des modèles...")

with open('random_forest_model.pkl', 'rb') as f:
    rf_model = pickle.load(f)

with open('isolation_forest_model.pkl', 'rb') as f:
    if_model = pickle.load(f)

with open('scaler.pkl', 'rb') as f:
    scaler = pickle.load(f)

print("✅ Modèles chargés avec succès!\n")


def prepare_transaction(transaction_dict):
    """Préparer une transaction pour la prédiction"""
    
    # Extraire features temporelles
    timestamp = transaction_dict.get('timestamp', datetime.now())
    if isinstance(timestamp, str):
        timestamp = datetime.fromisoformat(timestamp)
    
    hour = timestamp.hour
    day_of_week = timestamp.weekday()
    is_weekend = 1 if day_of_week in [5, 6] else 0
    is_night = 1 if (hour >= 22 or hour <= 6) else 0
    
    # Features montant
    amount = abs(transaction_dict['amount'])
    is_large_amount = 1 if amount > 1000 else 0
    
    # Features catégorielles
    merchant = transaction_dict.get('merchant_name', '')
    category = transaction_dict.get('merchant_category', '')
    location = transaction_dict.get('location', '')
    
    suspicious_merchants = ['Unknown', 'Gift Cards', 'Bitcoin', 'Casino', 'Wire Transfer']
    is_suspicious_merchant = 1 if any(s in merchant for s in suspicious_merchants) else 0
    
    suspicious_categories = ['Unknown', 'Gambling', 'Cryptocurrency']
    is_suspicious_category = 1 if category in suspicious_categories else 0
    
    suspicious_locations = ['Dubai', 'Hong Kong', 'Nigeria', 'Russia', 'Unknown', 'Las Vegas', 'Macao']
    is_suspicious_location = 1 if any(s in location for s in suspicious_locations) else 0
    
    is_online = 1 if location == 'Online' else 0
    
    # Encodage simplifié (à adapter selon vos label encoders)
    transaction_types = {'payment': 0, 'deposit': 1, 'transfer': 2, 'withdrawal': 3, 'fee': 4}
    transaction_type_encoded = transaction_types.get(transaction_dict.get('transaction_type', 'payment'), 0)
    
    # Créer le vecteur de features
    features = {
        'amount_abs': amount,
        'hour': hour,
        'day_of_week': day_of_week,
        'is_weekend': is_weekend,
        'is_night': is_night,
        'is_large_amount': is_large_amount,
        'is_suspicious_merchant': is_suspicious_merchant,
        'is_suspicious_category': is_suspicious_category,
        'is_suspicious_location': is_suspicious_location,
        'is_online': is_online,
        'transaction_type_encoded': transaction_type_encoded,
        'merchant_category_encoded': 0  # Simplification
    }
    
    return pd.DataFrame([features])


def predict_fraud(transaction_dict):
    """Prédire si une transaction est frauduleuse"""
    
    print("="*80)
    print("🔍 ANALYSE DE TRANSACTION")
    print("="*80)
    
    # Afficher les détails
    print(f"\n📋 Détails de la transaction:")
    print(f"   Type: {transaction_dict.get('transaction_type', 'N/A')}")
    print(f"   Montant: {transaction_dict.get('amount', 0):.2f} {transaction_dict.get('currency', 'EUR')}")
    print(f"   Merchant: {transaction_dict.get('merchant_name', 'N/A')}")
    print(f"   Catégorie: {transaction_dict.get('merchant_category', 'N/A')}")
    print(f"   Location: {transaction_dict.get('location', 'N/A')}")
    print(f"   Timestamp: {transaction_dict.get('timestamp', 'N/A')}")
    
    # Préparer features
    X = prepare_transaction(transaction_dict)
    
    # Normaliser
    X_scaled = scaler.transform(X)
    
    # Prédiction Random Forest
    rf_pred = rf_model.predict(X_scaled)[0]
    rf_proba = rf_model.predict_proba(X_scaled)[0]
    
    # Prédiction Isolation Forest
    if_pred = if_model.predict(X_scaled)[0]
    if_pred_binary = 1 if if_pred == -1 else 0
    
    print(f"\n🤖 Prédictions:")
    print(f"\n   Random Forest:")
    print(f"      Résultat: {'🚨 FRAUDE' if rf_pred == 1 else '✅ NORMAL'}")
    print(f"      Probabilité fraude: {rf_proba[1]*100:.2f}%")
    print(f"      Probabilité normal: {rf_proba[0]*100:.2f}%")
    
    print(f"\n   Isolation Forest:")
    print(f"      Résultat: {'🚨 ANOMALIE' if if_pred_binary == 1 else '✅ NORMAL'}")
    
    # Décision finale
    print(f"\n💡 Décision finale:")
    if rf_pred == 1 or if_pred_binary == 1:
        print(f"   ⚠️  TRANSACTION SUSPECTE - Vérification recommandée")
        if rf_proba[1] > 0.8:
            print(f"   🔴 RISQUE ÉLEVÉ - Bloquer la transaction")
        else:
            print(f"   🟡 RISQUE MOYEN - Authentification supplémentaire")
    else:
        print(f"   ✅ TRANSACTION LÉGITIME - Autoriser")
    
    print("="*80)
    print()


# Exemples de tests
if __name__ == "__main__":
    print("\n" + "="*80)
    print("🤖 SYSTÈME DE DÉTECTION DE FRAUDES - DIGITALBANK".center(80))
    print("="*80 + "\n")
    
    # Test 1: Transaction normale
    print("TEST 1: Transaction normale")
    transaction_normale = {
        'transaction_type': 'payment',
        'amount': -45.50,
        'currency': 'EUR',
        'merchant_name': 'Carrefour',
        'merchant_category': 'Groceries',
        'location': 'Paris, France',
        'timestamp': '2026-01-19 14:30:00'
    }
    predict_fraud(transaction_normale)
    
    # Test 2: Transaction suspecte
    print("\nTEST 2: Transaction suspecte (montant élevé, location risquée)")
    transaction_suspecte = {
        'transaction_type': 'payment',
        'amount': -2500.00,
        'currency': 'EUR',
        'merchant_name': 'Bitcoin ATM',
        'merchant_category': 'Cryptocurrency',
        'location': 'Dubai, UAE',
        'timestamp': '2026-01-19 03:15:00'  # Transaction nocturne
    }
    predict_fraud(transaction_suspecte)
    
    # Test 3: Transaction gambling
    print("\nTEST 3: Transaction gambling (risque moyen)")
    transaction_gambling = {
        'transaction_type': 'payment',
        'amount': -800.00,
        'currency': 'EUR',
        'merchant_name': 'Casino Barriere',
        'merchant_category': 'Gambling',
        'location': 'Las Vegas, USA',
        'timestamp': '2026-01-19 22:45:00'
    }
    predict_fraud(transaction_gambling)
    
    print("\n✅ Tests terminés!")
