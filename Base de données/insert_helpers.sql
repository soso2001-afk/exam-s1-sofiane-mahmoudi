-- ===============================================
-- FONCTION POUR FACILITER L'INSERTION DE CLIENTS
-- ===============================================

CREATE OR REPLACE FUNCTION insert_customer(
    p_email TEXT,
    p_password_hash TEXT,
    p_first_name TEXT,
    p_last_name TEXT,
    p_date_of_birth TEXT,
    p_phone TEXT,
    p_address TEXT,
    p_city TEXT,
    p_postal_code TEXT DEFAULT NULL,
    p_country TEXT DEFAULT 'France'
) RETURNS INTEGER AS $$
DECLARE
    new_id INTEGER;
BEGIN
    INSERT INTO customers (
        first_name, 
        last_name, 
        password_hash,
        email_encrypted, 
        phone_encrypted, 
        address_encrypted, 
        date_of_birth_encrypted,
        city,
        postal_code,
        country
    ) VALUES (
        p_first_name,
        p_last_name,
        p_password_hash,
        pgp_sym_encrypt(p_email, 'DigitalBank_SecretKey_2025!@#$%'),
        pgp_sym_encrypt(p_phone, 'DigitalBank_SecretKey_2025!@#$%'),
        pgp_sym_encrypt(p_address, 'DigitalBank_SecretKey_2025!@#$%'),
        pgp_sym_encrypt(p_date_of_birth, 'DigitalBank_SecretKey_2025!@#$%'),
        p_city,
        p_postal_code,
        p_country
    ) RETURNING customer_id INTO new_id;
    
    RETURN new_id;
END;
$$ LANGUAGE plpgsql;

-- Exemple d'utilisation:
-- SELECT insert_customer('new@email.fr', 'hash789', 'Nouveau', 'Client', '1992-03-20', '0611223344', '789 rue exemple', 'Marseille', '13001', 'France');
