-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create initial tables will be auto-created by SQLAlchemy on startup
-- This script ensures the extension is available beforehand
