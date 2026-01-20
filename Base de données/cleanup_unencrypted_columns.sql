-- ===============================================
-- SUPPRESSION DES COLONNES NON CHIFFRÉES
-- Migration finale: garder uniquement les données chiffrées
-- ===============================================

-- ATTENTION: Cette opération est IRREVERSIBLE!
-- S'assurer que toutes les données sont bien chiffrées avant d'exécuter.

-- ===============================================
-- ÉTAPE 1: VÉRIFICATION AVANT SUPPRESSION
-- ===============================================

-- Vérifier que toutes les colonnes chiffrées contiennent des données
SELECT 'customers' as table_name, 
       COUNT(*) as total_rows,
       COUNT(email_encrypted) as encrypted_emails,
       COUNT(phone_encrypted) as encrypted_phones,
       COUNT(address_encrypted) as encrypted_addresses,
       COUNT(date_of_birth_encrypted) as encrypted_dob
FROM customers
UNION ALL
SELECT 'accounts',
       COUNT(*),
       COUNT(account_number_encrypted),
       NULL, NULL, NULL
FROM accounts
UNION ALL
SELECT 'cards',
       COUNT(*),
       COUNT(card_number_encrypted),
       COUNT(cvv_encrypted),
       NULL, NULL
FROM cards;

-- ===============================================
-- ÉTAPE 2: SUPPRESSION DES COLONNES EN CLAIR
-- ===============================================

-- Table CUSTOMERS: Supprimer email, phone, address, date_of_birth
ALTER TABLE customers 
    DROP COLUMN email,
    DROP COLUMN phone,
    DROP COLUMN address,
    DROP COLUMN date_of_birth;

-- Table ACCOUNTS: Supprimer account_number
ALTER TABLE accounts 
    DROP COLUMN account_number;

-- Table CARDS: Supprimer card_number et cvv
ALTER TABLE cards 
    DROP COLUMN card_number,
    DROP COLUMN cvv;

-- ===============================================
-- NOTES IMPORTANTES
-- ===============================================

-- 1. Les vues créées précédemment (customers_decrypted, etc.) continuent de fonctionner
-- 2. Les triggers continuent de chiffrer automatiquement les nouvelles données
-- 3. Les applications doivent maintenant utiliser les vues pour accéder aux données
-- 4. En production, cette migration se ferait avec un plan de rollback
