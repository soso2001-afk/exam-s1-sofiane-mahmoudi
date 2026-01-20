-- ===============================================
-- RBAC - ROLE-BASED ACCESS CONTROL
-- DigitalBank France - Gestion des permissions
-- ===============================================

-- ===============================================
-- ÉTAPE 1: ANALYSE DES BESOINS
-- ===============================================

-- Rôles nécessaires dans une banque:
-- 1. db_admin          - Administrateur base de données (accès complet)
-- 2. db_analyst        - Analyste de données (lecture seule sur toutes les tables)
-- 3. db_support_client - Support client (accès limité aux clients et comptes)
-- 4. db_auditor        - Auditeur (lecture seule sur logs et transactions)
-- 5. db_developer      - Développeur (accès aux vues déchiffrées, pas aux données chiffrées brutes)

-- ===============================================
-- ÉTAPE 2: CRÉATION DES RÔLES
-- ===============================================

-- Supprimer les rôles s'ils existent déjà
DROP ROLE IF EXISTS db_admin;
DROP ROLE IF EXISTS db_analyst;
DROP ROLE IF EXISTS db_support_client;
DROP ROLE IF EXISTS db_auditor;
DROP ROLE IF EXISTS db_developer;

-- Création des rôles
CREATE ROLE db_admin WITH LOGIN PASSWORD 'Admin@2025!Secure';
CREATE ROLE db_analyst WITH LOGIN PASSWORD 'Analyst@2025!Secure';
CREATE ROLE db_support_client WITH LOGIN PASSWORD 'Support@2025!Secure';
CREATE ROLE db_auditor WITH LOGIN PASSWORD 'Auditor@2025!Secure';
CREATE ROLE db_developer WITH LOGIN PASSWORD 'Dev@2025!Secure';

-- ===============================================
-- ÉTAPE 3: PERMISSIONS - RÔLE ADMIN
-- ===============================================

-- Admin: Accès COMPLET à toutes les tables et vues
GRANT ALL PRIVILEGES ON DATABASE digitalbank TO db_admin;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO db_admin;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO db_admin;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO db_admin;

-- Admin peut créer des objets
ALTER ROLE db_admin CREATEDB;
ALTER ROLE db_admin CREATEROLE;

-- ===============================================
-- ÉTAPE 4: PERMISSIONS - RÔLE ANALYST
-- ===============================================

-- Analyst: LECTURE SEULE sur toutes les tables et vues
GRANT CONNECT ON DATABASE digitalbank TO db_analyst;
GRANT USAGE ON SCHEMA public TO db_analyst;

-- Accès en lecture seule aux tables
GRANT SELECT ON customers TO db_analyst;
GRANT SELECT ON accounts TO db_analyst;
GRANT SELECT ON cards TO db_analyst;
GRANT SELECT ON transactions TO db_analyst;
GRANT SELECT ON login_attempts TO db_analyst;
GRANT SELECT ON audit_logs TO db_analyst;

-- Accès aux vues déchiffrées (pour analyses)
GRANT SELECT ON customers_decrypted TO db_analyst;
GRANT SELECT ON accounts_decrypted TO db_analyst;
GRANT SELECT ON cards_decrypted TO db_analyst;
GRANT SELECT ON customers_complete_view TO db_analyst;

-- ===============================================
-- ÉTAPE 5: PERMISSIONS - RÔLE SUPPORT CLIENT
-- ===============================================

-- Support: Accès limité aux clients et comptes (pas les cartes ni CVV)
GRANT CONNECT ON DATABASE digitalbank TO db_support_client;
GRANT USAGE ON SCHEMA public TO db_support_client;

-- Lecture sur clients et comptes
GRANT SELECT ON customers TO db_support_client;
GRANT SELECT ON accounts TO db_support_client;
GRANT SELECT ON transactions TO db_support_client;

-- Accès aux vues déchiffrées (sauf cartes complètes)
GRANT SELECT ON customers_decrypted TO db_support_client;
GRANT SELECT ON accounts_decrypted TO db_support_client;

-- Peut mettre à jour le statut client et compte
GRANT UPDATE (status, last_login) ON customers TO db_support_client;
GRANT UPDATE (status) ON accounts TO db_support_client;

-- Peut ajouter des logs d'audit
GRANT INSERT ON audit_logs TO db_support_client;

-- ===============================================
-- ÉTAPE 6: PERMISSIONS - RÔLE AUDITOR
-- ===============================================

-- Auditor: Lecture seule sur logs, transactions et tentatives de connexion
GRANT CONNECT ON DATABASE digitalbank TO db_auditor;
GRANT USAGE ON SCHEMA public TO db_auditor;

-- Accès en lecture aux données d'audit
GRANT SELECT ON transactions TO db_auditor;
GRANT SELECT ON login_attempts TO db_auditor;
GRANT SELECT ON audit_logs TO db_auditor;

-- Accès en lecture aux clients (pour rapports de fraude)
GRANT SELECT ON customers TO db_auditor;
GRANT SELECT ON accounts TO db_auditor;

-- Accès aux vues (sans données sensibles déchiffrées)
-- L'auditeur ne doit pas voir les données personnelles en clair
-- Il voit les transactions mais pas les détails personnels

-- ===============================================
-- ÉTAPE 7: PERMISSIONS - RÔLE DEVELOPER
-- ===============================================

-- Developer: Accès aux vues uniquement (pas aux données chiffrées brutes)
GRANT CONNECT ON DATABASE digitalbank TO db_developer;
GRANT USAGE ON SCHEMA public TO db_developer;

-- Accès aux vues déchiffrées pour développement
GRANT SELECT ON customers_decrypted TO db_developer;
GRANT SELECT ON accounts_decrypted TO db_developer;
GRANT SELECT ON cards_decrypted TO db_developer;
GRANT SELECT ON customers_complete_view TO db_developer;

-- Accès aux tables non sensibles
GRANT SELECT ON transactions TO db_developer;
GRANT SELECT ON login_attempts TO db_developer;

-- Peut utiliser les fonctions d'aide
GRANT EXECUTE ON FUNCTION insert_customer TO db_developer;

-- ===============================================
-- ÉTAPE 8: VÉRIFICATION DES RÔLES
-- ===============================================

-- Lister tous les rôles créés
SELECT rolname, rolsuper, rolcreatedb, rolcreaterole, rolcanlogin
FROM pg_roles
WHERE rolname LIKE 'db_%'
ORDER BY rolname;

-- ===============================================
-- NOTES DE SÉCURITÉ
-- ===============================================

-- 1. Les mots de passe doivent être changés en production
-- 2. Utiliser des politiques de rotation de mots de passe
-- 3. Activer l'authentification multi-facteurs si possible
-- 4. Logger toutes les actions des utilisateurs privilégiés
-- 5. Réviser les permissions régulièrement
-- 6. Utiliser SSL/TLS pour les connexions
-- 7. Principe du moindre privilège: donner uniquement les accès nécessaires
