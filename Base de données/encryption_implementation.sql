-- ===============================================
-- IMPLEMENTATION DU CHIFFREMENT AVEC PGCRYPTO
-- DigitalBank France - Cyberattaque Ransomware
-- ===============================================

-- ===============================================
-- ÉTAPE 1: ACTIVATION DE L'EXTENSION PGCRYPTO
-- ===============================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ===============================================
-- ANALYSE DES DONNÉES SENSIBLES À CHIFFRER
-- ===============================================

-- TABLE: customers
-- Colonnes sensibles identifiées:
--   - email (PII - Informations Personnelles Identifiables)
--   - password_hash (déjà hashé mais peut être renforcé)
--   - phone (PII)
--   - address (PII)
--   - date_of_birth (PII)

-- TABLE: accounts
-- Colonnes sensibles identifiées:
--   - account_number (IBAN - très sensible)

-- TABLE: cards
-- Colonnes sensibles identifiées:
--   - card_number (PCI-DSS Level 1 - très sensible)
--   - cvv (PCI-DSS Level 1 - très sensible)

-- TABLE: transactions
-- Pas de données ultra-sensibles mais on pourrait chiffrer:
--   - merchant_name (pour la confidentialité)

-- ===============================================
-- ÉTAPE 2: MODIFICATION DE LA STRUCTURE DES TABLES
-- ===============================================

-- Ajout de colonnes pour stocker les données chiffrées (type BYTEA)
-- On garde les anciennes colonnes temporairement pour la migration

-- TABLE: customers
ALTER TABLE customers 
    ADD COLUMN IF NOT EXISTS email_encrypted BYTEA,
    ADD COLUMN IF NOT EXISTS phone_encrypted BYTEA,
    ADD COLUMN IF NOT EXISTS address_encrypted BYTEA,
    ADD COLUMN IF NOT EXISTS date_of_birth_encrypted BYTEA;

-- TABLE: accounts
ALTER TABLE accounts 
    ADD COLUMN IF NOT EXISTS account_number_encrypted BYTEA;

-- TABLE: cards
ALTER TABLE cards 
    ADD COLUMN IF NOT EXISTS card_number_encrypted BYTEA,
    ADD COLUMN IF NOT EXISTS cvv_encrypted BYTEA;

-- ===============================================
-- ÉTAPE 3: CLÉ DE CHIFFREMENT
-- ===============================================

-- En production, cette clé serait stockée dans un gestionnaire de secrets (AWS KMS, Azure Key Vault, etc.)
-- Pour l'exercice, on utilise une clé fixe
-- IMPORTANT: NE JAMAIS faire cela en production réelle!

-- La clé sera: 'DigitalBank_SecretKey_2025!@#$%'

-- ===============================================
-- ÉTAPE 4: CHIFFREMENT DES DONNÉES EXISTANTES
-- ===============================================

-- Chiffrement de la table CUSTOMERS
UPDATE customers
SET 
    email_encrypted = pgp_sym_encrypt(email, 'DigitalBank_SecretKey_2025!@#$%'),
    phone_encrypted = pgp_sym_encrypt(phone, 'DigitalBank_SecretKey_2025!@#$%'),
    address_encrypted = pgp_sym_encrypt(address, 'DigitalBank_SecretKey_2025!@#$%'),
    date_of_birth_encrypted = pgp_sym_encrypt(date_of_birth::text, 'DigitalBank_SecretKey_2025!@#$%');

-- Chiffrement de la table ACCOUNTS
UPDATE accounts
SET account_number_encrypted = pgp_sym_encrypt(account_number, 'DigitalBank_SecretKey_2025!@#$%');

-- Chiffrement de la table CARDS
UPDATE cards
SET 
    card_number_encrypted = pgp_sym_encrypt(card_number, 'DigitalBank_SecretKey_2025!@#$%'),
    cvv_encrypted = pgp_sym_encrypt(cvv, 'DigitalBank_SecretKey_2025!@#$%');

-- ===============================================
-- ÉTAPE 5: VÉRIFICATION DU CHIFFREMENT
-- ===============================================

-- Vérifier que les données sont bien chiffrées (apparaissent en binaire)
SELECT customer_id, email, encode(email_encrypted, 'hex') as email_encrypted_hex
FROM customers
LIMIT 3;

-- Vérifier qu'on peut déchiffrer correctement
SELECT customer_id, 
       email as email_original,
       pgp_sym_decrypt(email_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as email_decrypted
FROM customers
LIMIT 3;

-- ===============================================
-- ÉTAPE 6: CRÉATION DE FONCTIONS POUR FACILITER L'UTILISATION
-- ===============================================

-- Fonction pour insérer un nouveau client avec chiffrement automatique
CREATE OR REPLACE FUNCTION insert_customer_encrypted(
    p_email VARCHAR(255),
    p_password_hash VARCHAR(255),
    p_first_name VARCHAR(100),
    p_last_name VARCHAR(100),
    p_date_of_birth DATE,
    p_phone VARCHAR(20),
    p_address TEXT,
    p_city VARCHAR(100),
    p_postal_code VARCHAR(10),
    p_country VARCHAR(50)
) RETURNS INTEGER AS $$
DECLARE
    new_customer_id INTEGER;
BEGIN
    INSERT INTO customers (
        email, password_hash, first_name, last_name, 
        date_of_birth, phone, address, city, postal_code, country,
        email_encrypted, phone_encrypted, address_encrypted, date_of_birth_encrypted
    ) VALUES (
        p_email, p_password_hash, p_first_name, p_last_name,
        p_date_of_birth, p_phone, p_address, p_city, p_postal_code, p_country,
        pgp_sym_encrypt(p_email, 'DigitalBank_SecretKey_2025!@#$%'),
        pgp_sym_encrypt(p_phone, 'DigitalBank_SecretKey_2025!@#$%'),
        pgp_sym_encrypt(p_address, 'DigitalBank_SecretKey_2025!@#$%'),
        pgp_sym_encrypt(p_date_of_birth::text, 'DigitalBank_SecretKey_2025!@#$%')
    ) RETURNING customer_id INTO new_customer_id;
    
    RETURN new_customer_id;
END;
$$ LANGUAGE plpgsql;

-- Fonction pour insérer une nouvelle carte avec chiffrement automatique
CREATE OR REPLACE FUNCTION insert_card_encrypted(
    p_account_id INTEGER,
    p_card_number VARCHAR(19),
    p_card_type VARCHAR(20),
    p_expiry_date DATE,
    p_cvv VARCHAR(3),
    p_daily_limit DECIMAL(10,2)
) RETURNS INTEGER AS $$
DECLARE
    new_card_id INTEGER;
BEGIN
    INSERT INTO cards (
        account_id, card_number, card_type, expiry_date, cvv, daily_limit,
        card_number_encrypted, cvv_encrypted
    ) VALUES (
        p_account_id, p_card_number, p_card_type, p_expiry_date, p_cvv, p_daily_limit,
        pgp_sym_encrypt(p_card_number, 'DigitalBank_SecretKey_2025!@#$%'),
        pgp_sym_encrypt(p_cvv, 'DigitalBank_SecretKey_2025!@#$%')
    ) RETURNING card_id INTO new_card_id;
    
    RETURN new_card_id;
END;
$$ LANGUAGE plpgsql;

-- ===============================================
-- ÉTAPE 7: CRÉATION DE TRIGGERS POUR CHIFFREMENT AUTOMATIQUE
-- ===============================================

-- Trigger pour la table customers
CREATE OR REPLACE FUNCTION encrypt_customer_data()
RETURNS TRIGGER AS $$
BEGIN
    NEW.email_encrypted := pgp_sym_encrypt(NEW.email, 'DigitalBank_SecretKey_2025!@#$%');
    NEW.phone_encrypted := pgp_sym_encrypt(NEW.phone, 'DigitalBank_SecretKey_2025!@#$%');
    NEW.address_encrypted := pgp_sym_encrypt(NEW.address, 'DigitalBank_SecretKey_2025!@#$%');
    NEW.date_of_birth_encrypted := pgp_sym_encrypt(NEW.date_of_birth::text, 'DigitalBank_SecretKey_2025!@#$%');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_encrypt_customer
    BEFORE INSERT OR UPDATE ON customers
    FOR EACH ROW
    EXECUTE FUNCTION encrypt_customer_data();

-- Trigger pour la table accounts
CREATE OR REPLACE FUNCTION encrypt_account_data()
RETURNS TRIGGER AS $$
BEGIN
    NEW.account_number_encrypted := pgp_sym_encrypt(NEW.account_number, 'DigitalBank_SecretKey_2025!@#$%');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_encrypt_account
    BEFORE INSERT OR UPDATE ON accounts
    FOR EACH ROW
    EXECUTE FUNCTION encrypt_account_data();

-- Trigger pour la table cards
CREATE OR REPLACE FUNCTION encrypt_card_data()
RETURNS TRIGGER AS $$
BEGIN
    NEW.card_number_encrypted := pgp_sym_encrypt(NEW.card_number, 'DigitalBank_SecretKey_2025!@#$%');
    NEW.cvv_encrypted := pgp_sym_encrypt(NEW.cvv, 'DigitalBank_SecretKey_2025!@#$%');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_encrypt_card
    BEFORE INSERT OR UPDATE ON cards
    FOR EACH ROW
    EXECUTE FUNCTION encrypt_card_data();

-- ===============================================
-- ÉTAPE 8: CRÉATION DE VUES POUR FACILITER LES REQUÊTES
-- ===============================================

-- Vue pour afficher les clients avec données déchiffrées
CREATE OR REPLACE VIEW customers_decrypted AS
SELECT 
    customer_id,
    pgp_sym_decrypt(email_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as email,
    password_hash,
    first_name,
    last_name,
    pgp_sym_decrypt(date_of_birth_encrypted, 'DigitalBank_SecretKey_2025!@#$%')::date as date_of_birth,
    pgp_sym_decrypt(phone_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as phone,
    pgp_sym_decrypt(address_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as address,
    city,
    postal_code,
    country,
    created_at,
    last_login,
    status
FROM customers;

-- Vue pour afficher les cartes avec données déchiffrées
CREATE OR REPLACE VIEW cards_decrypted AS
SELECT 
    card_id,
    account_id,
    pgp_sym_decrypt(card_number_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as card_number,
    card_type,
    expiry_date,
    pgp_sym_decrypt(cvv_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as cvv,
    daily_limit,
    status,
    issued_at
FROM cards;

-- Vue pour afficher les comptes avec IBAN déchiffré
CREATE OR REPLACE VIEW accounts_decrypted AS
SELECT 
    account_id,
    customer_id,
    pgp_sym_decrypt(account_number_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as account_number,
    account_type,
    balance,
    currency,
    opened_at,
    status
FROM accounts;

-- Vue complète avec toutes les données déchiffrées des clients
CREATE OR REPLACE VIEW customers_complete_view AS
SELECT 
    customer_id,
    pgp_sym_decrypt(email_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as email,
    first_name,
    last_name,
    pgp_sym_decrypt(phone_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as phone,
    pgp_sym_decrypt(address_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as address,
    pgp_sym_decrypt(date_of_birth_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as date_of_birth,
    created_at
FROM customers;

-- ===============================================
-- NOTES IMPORTANTES
-- ===============================================

-- 1. En production, utiliser un gestionnaire de secrets (KMS)
-- 2. Mettre en place une rotation régulière des clés de chiffrement
-- 3. Considérer pgp_pub_encrypt() pour un chiffrement asymétrique
-- 4. Les triggers garantissent que toute nouvelle insertion sera automatiquement chiffrée
-- 5. Les vues facilitent l'accès aux données pour les applications autorisées
-- 6. Envisager de supprimer les colonnes en clair après migration complète
