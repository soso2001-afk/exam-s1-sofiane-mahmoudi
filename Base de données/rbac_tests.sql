-- ===============================================
-- TESTS DES PERMISSIONS RBAC
-- ===============================================

-- ===============================================
-- TEST 1: RÔLE ANALYST (lecture seule)
-- ===============================================

-- Se connecter en tant qu'analyst et tester:
-- psql -U db_analyst -d digitalbank

-- Test 1.1: Lecture autorisée
-- SELECT * FROM customers_decrypted LIMIT 3;
-- ✅ Devrait fonctionner

-- Test 1.2: Écriture interdite
-- INSERT INTO customers (first_name, last_name, password_hash) VALUES ('Test', 'Analyst', 'hash');
-- ❌ Devrait échouer avec "permission denied"

-- Test 1.3: Modification interdite
-- UPDATE customers SET status = 'suspended' WHERE customer_id = 1;
-- ❌ Devrait échouer

-- Test 1.4: Suppression interdite
-- DELETE FROM customers WHERE customer_id = 1;
-- ❌ Devrait échouer

-- ===============================================
-- TEST 2: RÔLE SUPPORT_CLIENT (accès limité)
-- ===============================================

-- Se connecter: psql -U db_support_client -d digitalbank

-- Test 2.1: Lecture clients autorisée
-- SELECT * FROM customers_decrypted LIMIT 3;
-- ✅ Devrait fonctionner

-- Test 2.2: Modification statut autorisée
-- UPDATE customers SET status = 'active' WHERE customer_id = 1;
-- ✅ Devrait fonctionner

-- Test 2.3: Modification email interdite
-- UPDATE customers SET email_encrypted = 'test'::bytea WHERE customer_id = 1;
-- ❌ Devrait échouer

-- Test 2.4: Accès aux cartes interdit
-- SELECT * FROM cards_decrypted;
-- ❌ Devrait échouer

-- ===============================================
-- TEST 3: RÔLE AUDITOR (logs uniquement)
-- ===============================================

-- Se connecter: psql -U db_auditor -d digitalbank

-- Test 3.1: Lecture transactions autorisée
-- SELECT * FROM transactions WHERE is_fraud = TRUE LIMIT 5;
-- ✅ Devrait fonctionner

-- Test 3.2: Lecture login_attempts autorisée
-- SELECT * FROM login_attempts WHERE success = FALSE LIMIT 5;
-- ✅ Devrait fonctionner

-- Test 3.3: Accès aux vues déchiffrées interdit
-- SELECT * FROM customers_decrypted;
-- ❌ Devrait échouer (pas de permission)

-- Test 3.4: Modification interdite
-- UPDATE transactions SET is_fraud = FALSE WHERE transaction_id = 1;
-- ❌ Devrait échouer

-- ===============================================
-- TEST 4: RÔLE DEVELOPER (vues uniquement)
-- ===============================================

-- Se connecter: psql -U db_developer -d digitalbank

-- Test 4.1: Accès aux vues déchiffrées autorisé
-- SELECT * FROM customers_decrypted LIMIT 3;
-- ✅ Devrait fonctionner

-- Test 4.2: Utilisation fonction autorisée
-- SELECT insert_customer('dev@test.fr', 'hash', 'Dev', 'Test', '1990-01-01', '0600000000', 'Adresse', 'Paris');
-- ✅ Devrait fonctionner

-- Test 4.3: Accès direct aux tables chiffrées interdit
-- SELECT * FROM customers;
-- ❌ Devrait échouer

-- Test 4.4: Modification interdite
-- UPDATE customers_decrypted SET status = 'closed';
-- ❌ Devrait échouer (les vues ne sont pas updatable par défaut)

-- ===============================================
-- TEST 5: RÔLE ADMIN (accès complet)
-- ===============================================

-- Se connecter: psql -U db_admin -d digitalbank

-- Test 5.1: Lecture autorisée
-- SELECT * FROM customers LIMIT 3;
-- ✅ Devrait fonctionner

-- Test 5.2: Écriture autorisée
-- INSERT INTO customers (first_name, last_name, password_hash, email_encrypted) 
-- VALUES ('Admin', 'Test', 'hash', pgp_sym_encrypt('admin@test.fr', 'DigitalBank_SecretKey_2025!@#$%'));
-- ✅ Devrait fonctionner

-- Test 5.3: Modification autorisée
-- UPDATE customers SET status = 'active' WHERE first_name = 'Admin';
-- ✅ Devrait fonctionner

-- Test 5.4: Suppression autorisée
-- DELETE FROM customers WHERE first_name = 'Admin';
-- ✅ Devrait fonctionner
