-- ============================================
-- SCHÉMA SQL SIMPLIFIÉ POUR RAG
-- Écurie Calanques Racing
-- 4 tables : documents, document_chunks, users, conversation_history
-- ============================================

-- Extension pour vecteurs (si PostgreSQL + pgvector)
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================
-- TABLE 1 : DOCUMENTS
-- Métadonnées des fichiers sources
-- ============================================
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    
    -- Identification du fichier
    filename VARCHAR(255) UNIQUE NOT NULL,
    filepath VARCHAR(500) NOT NULL,
    format VARCHAR(10) NOT NULL, -- 'md', 'html', 'pdf', 'png'
    
    -- Métadonnées extraites
    reference_code VARCHAR(50), -- ex: SPEC-V8T-002, TSB-014
    revision VARCHAR(10), -- A, B, C...
    document_date DATE,
    
    -- Classification
    category VARCHAR(50), -- 'spec', 'procedure', 'checklist', 'telemetry', 'safety'
    vehicle VARCHAR(50), -- 'Mistral M26', 'Sirocco S25', 'Libeccio L24', 'Toutes'
    circuit VARCHAR(100), -- 'Calanques', 'Mont-Faron', 'Rade', 'Sainte-Baume' (si applicable)
    
    -- Contenu
    title VARCHAR(500),
    raw_content TEXT, -- Contenu brut extrait
    processed_content TEXT, -- Contenu nettoyé


    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Index pour recherche rapide
CREATE INDEX idx_documents_filename ON documents(filename);
CREATE INDEX idx_documents_category ON documents(category);
CREATE INDEX idx_documents_vehicle ON documents(vehicle);


-- ============================================
-- TABLE 2 : DOCUMENT_CHUNKS
-- Découpage des documents pour le RAG
-- ============================================
CREATE TABLE document_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE NOT NULL,
    
    -- Position dans le document
    chunk_index INTEGER NOT NULL, -- 0, 1, 2...
    
    -- Contenu du chunk
    content TEXT NOT NULL,
    
    -- Vecteur d'embedding (Bge M3 = 1024 dimensions)
    embedding VECTOR(1024),
    
    -- Contrainte d'unicité
    UNIQUE(document_id, chunk_index)
);

-- Index pour recherche vectorielle (ivfflat pour similarité cosinus)
CREATE INDEX idx_chunks_embedding ON document_chunks 
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Index pour recherche par document
CREATE INDEX idx_chunks_document ON document_chunks(document_id);

-- ============================================
-- TABLE 3 : USERS
-- Utilisateurs du système
-- ============================================
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    
    -- Identifiants
    username VARCHAR(100) UNIQUE NOT NULL,
    
    -- Authentification
    password_hash VARCHAR(255) NOT NULL, -- bcrypt ou argon2
    
    -- Profil
    role VARCHAR(50) DEFAULT 'engineer', -- 'engineer', 'mechanic', 'manager', 'admin'
    
);

-- Index pour authentification
CREATE INDEX idx_users_username ON users(username);


-- ============================================
-- TABLE 4 : CONVERSATION_HISTORY
-- Historique des conversations et requêtes RAG
-- ============================================
CREATE TABLE conversation_history (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    
    -- Session
    title VARCHAR(100) NOT NULL, -- nom de la session
)

CREATE TABLE messages(  
     
     id SERIAL PRIMARY KEY, 
    conversation_id INTEGER REFERENCES conversation_history(id) , 
    role VARCHAR(100), -- user ou IA 

    -- Requête utilisateur
    text_message TEXT NOT NULL,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW()
);

-- Index pour recherche par utilisateur
CREATE INDEX idx_history_user ON conversation_history(user_id);
CREATE INDEX idx_history_session ON conversation_history(session_id);
CREATE INDEX idx_history_date ON conversation_history(created_at DESC);

-- Index pour analyse des questions fréquentes
CREATE INDEX idx_history_query ON conversation_history USING gin(to_tsvector('french', query_text));

