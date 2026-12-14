CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS checkpoints;
CREATE SCHEMA IF NOT EXISTS document_embeddings;
CREATE TABLE IF NOT EXISTS auth.users (
  username text PRIMARY KEY,
  email text UNIQUE,
  hashed_password text NOT NULL,
  is_verified boolean NOT NULL DEFAULT false
);
