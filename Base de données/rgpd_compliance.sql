-- ============================================================================
-- RGPD - Conformité SQL - DigitalBank France
-- Requêtes et vues pour la conformité RGPD
--
-- Auteur: Sofia
-- Date: 2026-01-20
-- ============================================================================

-- ============================================================================
-- PARTIE 1: Tables de conformité RGPD
-- ============================================================================

-- Table pour logger les demandes RGPD
CREATE TABLE IF NOT EXISTS rgpd_requests (
    request_id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(customer_id),
    request_type VARCHAR(50) NOT NULL,  -- 'access', 'rectification', 'erasure', 'portability', 'restriction'
    request_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_date TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending',  -- 'pending', 'in_progress', 'completed', 'rejected'
    reason TEXT,
    performed_by VARCHAR(100),
    notes TEXT
);

COMMENT ON TABLE rgpd_requests IS 'Traçabilité des demandes d''exercice des droits RGPD';
COMMENT ON COLUMN rgpd_requests.request_type IS 'Type de droit RGPD exercé (Art. 15-21)';

-- Table pour les consentements (Art. 7 RGPD)
CREATE TABLE IF NOT EXISTS rgpd_consents (
    consent_id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(customer_id),
    purpose VARCHAR(200) NOT NULL,  -- 'marketing', 'profiling', 'data_sharing', etc.
    consent_given BOOLEAN DEFAULT FALSE,
    consent_date TIMESTAMP,
    withdrawal_date TIMESTAMP,
    method VARCHAR(50),  -- 'web_form', 'email', 'phone', 'in_person'
    ip_address INET,
    notes TEXT
);

COMMENT ON TABLE rgpd_consents IS 'Gestion des consentements (Art. 7 RGPD)';
COMMENT ON COLUMN rgpd_consents.purpose IS 'Finalité du traitement nécessitant consentement';

-- Table pour les violations de données (Art. 33 RGPD)
CREATE TABLE IF NOT EXISTS rgpd_data_breaches (
    breach_id SERIAL PRIMARY KEY,
    breach_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    detection_date TIMESTAMP,
    notification_date TIMESTAMP,  -- Max 72h après détection
    severity VARCHAR(20),  -- 'low', 'medium', 'high', 'critical'
    affected_customers_count INTEGER,
    data_categories TEXT,
    description TEXT,
    mitigation_actions TEXT,
    cnil_notified BOOLEAN DEFAULT FALSE,  -- Notification CNIL (autorité FR)
    customers_notified BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'investigating'
);

COMMENT ON TABLE rgpd_data_breaches IS 'Registre des violations de données (Art. 33-34 RGPD)';

-- ============================================================================
-- PARTIE 2: Vues pour la conformité RGPD
-- ============================================================================

-- Vue pour les données à supprimer selon les durées de conservation
CREATE OR REPLACE VIEW rgpd_data_to_delete AS
SELECT 
    'customers' as table_name,
    customer_id::TEXT as record_id,
    created_at,
    AGE(CURRENT_DATE, created_at) as age,
    '10 years' as retention_period,
    CASE 
        WHEN AGE(CURRENT_DATE, created_at) > INTERVAL '10 years' THEN TRUE
        ELSE FALSE
    END as should_delete
FROM customers
WHERE status = 'closed'  -- Seulement les comptes fermés

UNION ALL

SELECT 
    'login_attempts' as table_name,
    attempt_id::TEXT as record_id,
    attempt_time as created_at,
    AGE(CURRENT_DATE, attempt_time) as age,
    '6 months' as retention_period,
    CASE 
        WHEN AGE(CURRENT_DATE, attempt_time) > INTERVAL '6 months' THEN TRUE
        ELSE FALSE
    END as should_delete
FROM login_attempts

UNION ALL

SELECT 
    'transactions' as table_name,
    transaction_id::TEXT as record_id,
    timestamp as created_at,
    AGE(CURRENT_DATE, timestamp) as age,
    '10 years' as retention_period,
    CASE 
        WHEN AGE(CURRENT_DATE, timestamp) > INTERVAL '10 years' THEN TRUE
        ELSE FALSE
    END as should_delete
FROM transactions
WHERE account_id IN (
    SELECT account_id FROM accounts WHERE status = 'closed'
);

COMMENT ON VIEW rgpd_data_to_delete IS 'Données dépassant leur durée de conservation légale';

-- Vue pour l'inventaire des données personnelles
CREATE OR REPLACE VIEW rgpd_personal_data_inventory AS
SELECT 
    c.customer_id,
    c.first_name,
    c.last_name,
    COUNT(DISTINCT a.account_id) as account_count,
    COUNT(DISTINCT card.card_id) as card_count,
    COUNT(DISTINCT t.transaction_id) as transaction_count,
    c.created_at as customer_since,
    MAX(t.timestamp) as last_transaction,
    CASE 
        WHEN c.processing_restricted IS TRUE THEN 'RESTRICTED'
        WHEN c.status = 'active' THEN 'ACTIVE'
        WHEN c.status = 'closed' THEN 'CLOSED'
        ELSE 'UNKNOWN'
    END as data_status
FROM customers c
LEFT JOIN accounts a ON c.customer_id = a.customer_id
LEFT JOIN cards card ON a.account_id = card.account_id
LEFT JOIN transactions t ON a.account_id = t.account_id
GROUP BY c.customer_id, c.first_name, c.last_name, c.created_at, c.processing_restricted, c.status;

COMMENT ON VIEW rgpd_personal_data_inventory IS 'Inventaire complet des données par client';

-- Vue pour les statistiques de conformité
CREATE OR REPLACE VIEW rgpd_compliance_stats AS
SELECT 
    'Customers with encrypted email' as metric,
    COUNT(*) as count
FROM customers
WHERE email_encrypted IS NOT NULL

UNION ALL

SELECT 
    'Customers with processing restriction' as metric,
    COUNT(*) as count
FROM customers
WHERE processing_restricted = TRUE

UNION ALL

SELECT 
    'RGPD requests this month' as metric,
    COUNT(*) as count
FROM rgpd_requests
WHERE request_date >= DATE_TRUNC('month', CURRENT_DATE)

UNION ALL

SELECT 
    'Pending RGPD requests' as metric,
    COUNT(*) as count
FROM rgpd_requests
WHERE status = 'pending'

UNION ALL

SELECT 
    'Data breaches this year' as metric,
    COUNT(*) as count
FROM rgpd_data_breaches
WHERE breach_date >= DATE_TRUNC('year', CURRENT_DATE);

COMMENT ON VIEW rgpd_compliance_stats IS 'Statistiques de conformité RGPD';

-- ============================================================================
-- PARTIE 3: Fonctions pour la conformité RGPD
-- ============================================================================

-- Fonction pour enregistrer une demande RGPD
CREATE OR REPLACE FUNCTION log_rgpd_request(
    p_customer_id INTEGER,
    p_request_type VARCHAR,
    p_reason TEXT DEFAULT NULL
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_request_id INTEGER;
BEGIN
    INSERT INTO rgpd_requests (customer_id, request_type, reason, status)
    VALUES (p_customer_id, p_request_type, p_reason, 'pending')
    RETURNING request_id INTO v_request_id;
    
    RETURN v_request_id;
END;
$$;

COMMENT ON FUNCTION log_rgpd_request IS 'Enregistrer une nouvelle demande RGPD';

-- Fonction pour compléter une demande RGPD
CREATE OR REPLACE FUNCTION complete_rgpd_request(
    p_request_id INTEGER,
    p_performed_by VARCHAR DEFAULT 'SYSTEM'
)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE rgpd_requests
    SET 
        status = 'completed',
        completed_date = CURRENT_TIMESTAMP,
        performed_by = p_performed_by
    WHERE request_id = p_request_id;
    
    RETURN FOUND;
END;
$$;

-- Fonction pour vérifier si un client a le traitement restreint
CREATE OR REPLACE FUNCTION is_processing_restricted(p_customer_id INTEGER)
RETURNS BOOLEAN
LANGUAGE plpgsql
AS $$
DECLARE
    v_restricted BOOLEAN;
BEGIN
    SELECT COALESCE(processing_restricted, FALSE)
    INTO v_restricted
    FROM customers
    WHERE customer_id = p_customer_id;
    
    RETURN v_restricted;
END;
$$;

COMMENT ON FUNCTION is_processing_restricted IS 'Vérifier si le traitement est restreint (Art. 18)';

-- Fonction pour nettoyer les anciennes données
CREATE OR REPLACE FUNCTION cleanup_old_data()
RETURNS TABLE(table_name TEXT, deleted_count BIGINT)
LANGUAGE plpgsql
AS $$
DECLARE
    v_deleted_login BIGINT;
    v_deleted_audit BIGINT;
BEGIN
    -- Supprimer les login_attempts de plus de 6 mois
    DELETE FROM login_attempts
    WHERE attempt_time < CURRENT_DATE - INTERVAL '6 months';
    GET DIAGNOSTICS v_deleted_login = ROW_COUNT;
    
    -- Supprimer les audit_logs de plus de 2 ans
    DELETE FROM audit_logs
    WHERE timestamp < CURRENT_DATE - INTERVAL '2 years';
    GET DIAGNOSTICS v_deleted_audit = ROW_COUNT;
    
    RETURN QUERY SELECT 'login_attempts'::TEXT, v_deleted_login
    UNION ALL SELECT 'audit_logs'::TEXT, v_deleted_audit;
END;
$$;

COMMENT ON FUNCTION cleanup_old_data IS 'Nettoyage automatique des données anciennes';

-- ============================================================================
-- PARTIE 4: Triggers pour la conformité RGPD
-- ============================================================================

-- Trigger pour logger automatiquement les modifications de données personnelles
CREATE OR REPLACE FUNCTION log_customer_modification()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO audit_logs (action, table_name, record_id, performed_by, timestamp)
    VALUES (
        TG_OP,
        'customers',
        NEW.customer_id,
        CURRENT_USER,
        CURRENT_TIMESTAMP
    );
    
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trigger_log_customer_modification ON customers;
CREATE TRIGGER trigger_log_customer_modification
AFTER UPDATE ON customers
FOR EACH ROW
EXECUTE FUNCTION log_customer_modification();

COMMENT ON TRIGGER trigger_log_customer_modification ON customers IS 'Logger toutes les modifications de données clients (Art. 30 RGPD)';

-- ============================================================================
-- PARTIE 5: Requêtes utiles pour la conformité
-- ============================================================================

-- Afficher toutes les demandes RGPD en cours
CREATE OR REPLACE VIEW rgpd_pending_requests AS
SELECT 
    r.request_id,
    r.customer_id,
    c.first_name || ' ' || c.last_name as customer_name,
    r.request_type,
    r.request_date,
    AGE(CURRENT_TIMESTAMP, r.request_date) as pending_duration,
    CASE 
        WHEN AGE(CURRENT_TIMESTAMP, r.request_date) > INTERVAL '1 month' THEN 'URGENT'
        WHEN AGE(CURRENT_TIMESTAMP, r.request_date) > INTERVAL '2 weeks' THEN 'WARNING'
        ELSE 'OK'
    END as urgency,
    r.reason
FROM rgpd_requests r
JOIN customers c ON r.customer_id = c.customer_id
WHERE r.status = 'pending'
ORDER BY r.request_date ASC;

COMMENT ON VIEW rgpd_pending_requests IS 'Demandes RGPD en attente avec niveau d''urgence';

-- ============================================================================
-- PARTIE 6: Initialisation
-- ============================================================================

-- Ajouter la colonne processing_restricted si elle n'existe pas
ALTER TABLE customers 
ADD COLUMN IF NOT EXISTS processing_restricted BOOLEAN DEFAULT FALSE;

ALTER TABLE customers 
ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'active';

COMMENT ON COLUMN customers.processing_restricted IS 'Limitation du traitement (Art. 18 RGPD)';
COMMENT ON COLUMN customers.status IS 'Status du compte: active, closed, suspended';

-- Donner les permissions appropriées
GRANT SELECT ON rgpd_personal_data_inventory TO db_auditor;
GRANT SELECT ON rgpd_compliance_stats TO db_auditor;
GRANT SELECT ON rgpd_pending_requests TO db_admin;
GRANT SELECT, INSERT ON rgpd_requests TO db_admin;
GRANT SELECT, INSERT ON rgpd_consents TO db_admin;

-- ============================================================================
-- PARTIE 7: Exemples d'utilisation
-- ============================================================================

-- Exemple 1: Enregistrer une demande de droit d'accès
-- SELECT log_rgpd_request(1, 'access', 'Client request via email');

-- Exemple 2: Voir les données à supprimer
-- SELECT * FROM rgpd_data_to_delete WHERE should_delete = TRUE;

-- Exemple 3: Nettoyer les anciennes données
-- SELECT * FROM cleanup_old_data();

-- Exemple 4: Statistiques de conformité
-- SELECT * FROM rgpd_compliance_stats;

-- Exemple 5: Demandes urgentes
-- SELECT * FROM rgpd_pending_requests WHERE urgency = 'URGENT';

-- ============================================================================

-- Message de confirmation
DO $$
BEGIN
    RAISE NOTICE '================================================================';
    RAISE NOTICE '✅ RGPD - Conformité SQL installée avec succès';
    RAISE NOTICE '================================================================';
    RAISE NOTICE 'Tables créées:';
    RAISE NOTICE '  - rgpd_requests';
    RAISE NOTICE '  - rgpd_consents';
    RAISE NOTICE '  - rgpd_data_breaches';
    RAISE NOTICE '';
    RAISE NOTICE 'Vues créées:';
    RAISE NOTICE '  - rgpd_data_to_delete';
    RAISE NOTICE '  - rgpd_personal_data_inventory';
    RAISE NOTICE '  - rgpd_compliance_stats';
    RAISE NOTICE '  - rgpd_pending_requests';
    RAISE NOTICE '';
    RAISE NOTICE 'Fonctions créées:';
    RAISE NOTICE '  - log_rgpd_request()';
    RAISE NOTICE '  - complete_rgpd_request()';
    RAISE NOTICE '  - is_processing_restricted()';
    RAISE NOTICE '  - cleanup_old_data()';
    RAISE NOTICE '================================================================';
END $$;
