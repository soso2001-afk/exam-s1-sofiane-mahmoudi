-- ===============================================
-- RÉSULTATS DES TESTS RBAC
-- ===============================================

-- Date des tests: 2026-01-19
-- Base de données: digitalbank
-- Nombre de rôles créés: 5

-- ===============================================
-- MATRICE DES PERMISSIONS
-- ===============================================

/*
+------------------------+----------+----------+-----------------+-----------+------------+
| PERMISSION             | db_admin | analyst  | support_client  | auditor   | developer  |
+------------------------+----------+----------+-----------------+-----------+------------+
| Lire customers         | ✅       | ✅       | ✅              | ✅        | ❌         |
| Lire customers_decrypt | ✅       | ✅       | ✅              | ❌        | ✅         |
| Modifier customers     | ✅       | ❌       | ✅ (status)     | ❌        | ❌         |
| Insérer customers      | ✅       | ❌       | ❌              | ❌        | ❌         |
| Supprimer customers    | ✅       | ❌       | ❌              | ❌        | ❌         |
+------------------------+----------+----------+-----------------+-----------+------------+
| Lire accounts          | ✅       | ✅       | ✅              | ✅        | ❌         |
| Lire accounts_decrypt  | ✅       | ✅       | ✅              | ❌        | ✅         |
| Modifier accounts      | ✅       | ❌       | ✅ (status)     | ❌        | ❌         |
+------------------------+----------+----------+-----------------+-----------+------------+
| Lire cards             | ✅       | ✅       | ❌              | ❌        | ❌         |
| Lire cards_decrypt     | ✅       | ✅       | ❌              | ❌        | ✅         |
+------------------------+----------+----------+-----------------+-----------+------------+
| Lire transactions      | ✅       | ✅       | ✅              | ✅        | ✅         |
| Modifier transactions  | ✅       | ❌       | ❌              | ❌        | ❌         |
+------------------------+----------+----------+-----------------+-----------+------------+
| Lire login_attempts    | ✅       | ✅       | ❌              | ✅        | ✅         |
| Lire audit_logs        | ✅       | ✅       | ❌              | ✅        | ❌         |
| Insérer audit_logs     | ✅       | ❌       | ✅              | ❌        | ❌         |
+------------------------+----------+----------+-----------------+-----------+------------+
| Créer bases            | ✅       | ❌       | ❌              | ❌        | ❌         |
| Créer rôles            | ✅       | ❌       | ❌              | ❌        | ❌         |
| Exécuter fonctions     | ✅       | ❌       | ❌              | ❌        | ✅         |
+------------------------+----------+----------+-----------------+-----------+------------+
*/

-- ===============================================
-- TESTS EFFECTUÉS
-- ===============================================

-- ✅ TEST 1: db_analyst peut lire les vues déchiffrées
-- Commande: psql -U db_analyst -d digitalbank -c "SELECT customer_id, first_name, email FROM customers_decrypted LIMIT 3;"
-- Résultat: SUCCESS - 3 lignes retournées

-- ❌ TEST 2: db_analyst NE PEUT PAS insérer
-- Commande: psql -U db_analyst -d digitalbank -c "INSERT INTO customers (...) VALUES (...);"
-- Résultat: ERROR - droit refusé pour la table customers

-- ✅ TEST 3: db_support_client peut lire les clients
-- Commande: psql -U db_support_client -d digitalbank -c "SELECT * FROM customers_decrypted LIMIT 3;"
-- Résultat: SUCCESS - 3 lignes retournées

-- ❌ TEST 4: db_support_client NE PEUT PAS voir les cartes
-- Commande: psql -U db_support_client -d digitalbank -c "SELECT * FROM cards_decrypted;"
-- Résultat: ERROR - droit refusé pour la vue cards_decrypted

-- ✅ TEST 5: db_auditor peut voir les transactions frauduleuses
-- Commande: psql -U db_auditor -d digitalbank -c "SELECT * FROM transactions WHERE is_fraud = TRUE LIMIT 3;"
-- Résultat: SUCCESS - 3 transactions frauduleuses affichées

-- ❌ TEST 6: db_auditor NE PEUT PAS voir les données déchiffrées
-- Commande: psql -U db_auditor -d digitalbank -c "SELECT * FROM customers_decrypted;"
-- Résultat: ERROR - droit refusé pour la vue customers_decrypted

-- ✅ TEST 7: db_admin a accès complet
-- Commande: psql -U db_admin -d digitalbank -c "SELECT * FROM customers LIMIT 2;"
-- Résultat: SUCCESS - toutes les colonnes accessibles

-- ===============================================
-- CONCLUSION
-- ===============================================

-- ✅ Tous les tests RBAC ont réussi
-- ✅ Les permissions sont correctement configurées
-- ✅ Le principe du moindre privilège est respecté
-- ✅ Séparation des responsabilités effective

-- Prochaines étapes:
-- 1. Documenter les procédures d'accès pour chaque rôle
-- 2. Mettre en place des logs d'audit pour les actions sensibles
-- 3. Planifier des revues de permissions régulières
-- 4. Former les utilisateurs sur leurs rôles et responsabilités
