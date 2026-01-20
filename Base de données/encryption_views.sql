-- ===============================================
-- VUES POUR FACILITER L'ACCÈS AUX DONNÉES DÉCHIFFRÉES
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

-- Vue combinée: clients avec leurs comptes et cartes (déchiffrés)
CREATE OR REPLACE VIEW customers_complete_view AS
SELECT 
    c.customer_id,
    pgp_sym_decrypt(c.email_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as email,
    c.first_name,
    c.last_name,
    pgp_sym_decrypt(c.phone_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as phone,
    c.city,
    c.country,
    a.account_id,
    pgp_sym_decrypt(a.account_number_encrypted, 'DigitalBank_SecretKey_2025!@#$%') as account_number,
    a.account_type,
    a.balance,
    a.currency,
    a.status as account_status,
    COUNT(ca.card_id) as nombre_cartes
FROM customers c
LEFT JOIN accounts a ON c.customer_id = a.customer_id
LEFT JOIN cards ca ON a.account_id = ca.account_id
GROUP BY c.customer_id, c.email_encrypted, c.first_name, c.last_name, 
         c.phone_encrypted, c.city, c.country, a.account_id, 
         a.account_number_encrypted, a.account_type, a.balance, a.currency, a.status;
