-- ===============================================
-- TRIGGERS POUR CHIFFREMENT AUTOMATIQUE
-- ===============================================

-- ⚠️ NOTE PÉDAGOGIQUE IMPORTANTE:
-- 
-- Ces triggers ont été créés lors de la phase de migration pour chiffrer
-- automatiquement les données lors des INSERT/UPDATE.
-- 
-- CHRONOLOGIE DU PROCESSUS:
-- 1. Ajout des colonnes chiffrées (_encrypted)
-- 2. Chiffrement des données existantes
-- 3. Création de ces triggers pour automatiser le chiffrement des nouvelles données
-- 4. Suppression des colonnes en clair (email, phone, account_number, etc.)
-- 5. Adaptation: les triggers ne peuvent plus fonctionner (colonnes source supprimées)
--
-- VERSION ACTUELLE: Les triggers sont conservés mais inactifs
-- POUR INSÉRER: Utiliser la fonction insert_customer() ou chiffrer manuellement

-- ===============================================

-- Trigger pour la table customers
-- AVANT: Chiffrait automatiquement email, phone, address, date_of_birth
-- MAINTENANT: Inactif (colonnes supprimées)
CREATE OR REPLACE FUNCTION encrypt_customer_data()
RETURNS TRIGGER AS $$
BEGIN
    -- VERSION ORIGINALE (commentée car les colonnes n'existent plus):
    -- NEW.email_encrypted := pgp_sym_encrypt(NEW.email, 'DigitalBank_SecretKey_2025!@#$%');
    -- NEW.phone_encrypted := pgp_sym_encrypt(NEW.phone, 'DigitalBank_SecretKey_2025!@#$%');
    -- NEW.address_encrypted := pgp_sym_encrypt(NEW.address, 'DigitalBank_SecretKey_2025!@#$%');
    -- NEW.date_of_birth_encrypted := pgp_sym_encrypt(NEW.date_of_birth::text, 'DigitalBank_SecretKey_2025!@#$%');
    
    -- Après suppression des colonnes en clair, le trigger ne fait plus rien
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_encrypt_customer
    BEFORE INSERT OR UPDATE ON customers
    FOR EACH ROW
    EXECUTE FUNCTION encrypt_customer_data();

-- ===============================================

-- Trigger pour la table accounts  
-- AVANT: Chiffrait automatiquement account_number (IBAN)
-- MAINTENANT: Inactif (colonne supprimée)
CREATE OR REPLACE FUNCTION encrypt_account_data()
RETURNS TRIGGER AS $$
BEGIN
    -- VERSION ORIGINALE (commentée):
    -- NEW.account_number_encrypted := pgp_sym_encrypt(NEW.account_number, 'DigitalBank_SecretKey_2025!@#$%');
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_encrypt_account
    BEFORE INSERT OR UPDATE ON accounts
    FOR EACH ROW
    EXECUTE FUNCTION encrypt_account_data();

-- ===============================================

-- Trigger pour la table cards
-- AVANT: Chiffrait automatiquement card_number et cvv
-- MAINTENANT: Inactif (colonnes supprimées)
CREATE OR REPLACE FUNCTION encrypt_card_data()
RETURNS TRIGGER AS $$
BEGIN
    -- VERSION ORIGINALE (commentée):
    -- NEW.card_number_encrypted := pgp_sym_encrypt(NEW.card_number, 'DigitalBank_SecretKey_2025!@#$%');
    -- NEW.cvv_encrypted := pgp_sym_encrypt(NEW.cvv, 'DigitalBank_SecretKey_2025!@#$%');
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_encrypt_card
    BEFORE INSERT OR UPDATE ON cards
    FOR EACH ROW
    EXECUTE FUNCTION encrypt_card_data();

-- ===============================================
-- FIN - Les triggers sont conservés pour montrer le processus complet
-- ===============================================
