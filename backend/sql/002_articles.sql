-- S1: article-level schema (idempotent).
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS harvest_runs (
    run_id      serial PRIMARY KEY,
    source_key  text NOT NULL,
    started_at  timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    pages       int,
    records     int,
    sha256_list jsonb
);

CREATE TABLE IF NOT EXISTS articles (
    article_id     bigserial PRIMARY KEY,
    source_key     text NOT NULL,
    oai_identifier text NOT NULL UNIQUE,
    journal_id     int REFERENCES journals ON DELETE SET NULL,
    doi            text,
    url            text,
    pub_date       date,
    year           int,
    volume         text,
    issue          text,
    source_raw     text,
    datestamp      text,
    status         text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'removed')),
    primary_lang   text,
    raw_sha256     text
);
CREATE INDEX IF NOT EXISTS articles_source_year ON articles (source_key, year);
CREATE INDEX IF NOT EXISTS articles_journal ON articles (journal_id);
CREATE INDEX IF NOT EXISTS articles_doi ON articles (doi);

CREATE TABLE IF NOT EXISTS article_texts (
    article_id bigint NOT NULL REFERENCES articles ON DELETE CASCADE,
    lang       text NOT NULL,
    field      text NOT NULL CHECK (field IN ('title', 'abstract')),
    text       text NOT NULL,
    text_raw   text NOT NULL,
    text_norm  text NOT NULL,
    tsv        tsvector GENERATED ALWAYS AS (to_tsvector('simple', text_norm)) STORED,
    PRIMARY KEY (article_id, lang, field)
);
CREATE INDEX IF NOT EXISTS article_texts_tsv ON article_texts USING gin (tsv);
CREATE INDEX IF NOT EXISTS article_texts_title_trgm ON article_texts USING gin (text_norm gin_trgm_ops)
    WHERE field = 'title';

CREATE TABLE IF NOT EXISTS article_keywords (
    article_id   bigint NOT NULL REFERENCES articles ON DELETE CASCADE,
    lang         text NOT NULL,
    keyword      text NOT NULL,
    keyword_norm text NOT NULL
);
CREATE INDEX IF NOT EXISTS article_keywords_article ON article_keywords (article_id);
CREATE INDEX IF NOT EXISTS article_keywords_trgm ON article_keywords USING gin (keyword_norm gin_trgm_ops);
CREATE INDEX IF NOT EXISTS article_keywords_norm ON article_keywords (keyword_norm);

-- Filled in S2 (author unification); S1 only creates the table.
CREATE TABLE IF NOT EXISTS authors (
    author_id    bigserial PRIMARY KEY,
    display_name text NOT NULL,
    latin_key    text,
    cyr_display  text,
    orcid        text
);

CREATE TABLE IF NOT EXISTS author_variants (
    variant_id bigserial PRIMARY KEY,
    author_id  bigint REFERENCES authors ON DELETE SET NULL,
    raw_name   text NOT NULL UNIQUE,
    clean_name text NOT NULL,
    script     text,
    family     text,
    given      text,
    initials   text,
    match_key  text
);
CREATE INDEX IF NOT EXISTS author_variants_match_key ON author_variants (match_key);
CREATE INDEX IF NOT EXISTS author_variants_author ON author_variants (author_id);

CREATE TABLE IF NOT EXISTS article_authors (
    article_id bigint NOT NULL REFERENCES articles ON DELETE CASCADE,
    variant_id bigint NOT NULL REFERENCES author_variants,
    position   int NOT NULL,
    PRIMARY KEY (article_id, position)
);
CREATE INDEX IF NOT EXISTS article_authors_variant ON article_authors (variant_id);

CREATE TABLE IF NOT EXISTS author_merge_candidates (
    a_variant bigint NOT NULL REFERENCES author_variants ON DELETE CASCADE,
    b_variant bigint NOT NULL REFERENCES author_variants ON DELETE CASCADE,
    reason    text,
    score     real,
    PRIMARY KEY (a_variant, b_variant)
);

-- One chunk per (article, lang): title + keywords + abstract.
CREATE TABLE IF NOT EXISTS article_chunks (
    chunk_id   bigserial PRIMARY KEY,
    article_id bigint NOT NULL REFERENCES articles ON DELETE CASCADE,
    lang       text NOT NULL,
    text       text NOT NULL,
    text_hash  text NOT NULL,
    UNIQUE (article_id, lang)
);

CREATE TABLE IF NOT EXISTS article_emb_e5 (
    chunk_id  bigint PRIMARY KEY REFERENCES article_chunks ON DELETE CASCADE,
    embedding vector(384)
);
CREATE INDEX IF NOT EXISTS article_emb_e5_hnsw ON article_emb_e5 USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS article_emb_gemini (
    chunk_id  bigint PRIMARY KEY REFERENCES article_chunks ON DELETE CASCADE,
    model     text,
    embedding vector(768)
);
CREATE INDEX IF NOT EXISTS article_emb_gemini_hnsw ON article_emb_gemini USING hnsw (embedding vector_cosine_ops);
