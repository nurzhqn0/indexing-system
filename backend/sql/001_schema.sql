CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE import_versions (
    version_id   serial PRIMARY KEY,
    imported_at  timestamptz NOT NULL DEFAULT now(),
    source_ref   text NOT NULL,
    source_date  date,
    record_count int NOT NULL,
    checksum     text NOT NULL
);

CREATE TABLE journals (
    journal_id  serial PRIMARY KEY,
    publisher   text,
    subject_raw text,
    is_itcs     boolean NOT NULL DEFAULT false
);

CREATE TABLE journal_titles (
    title_id         bigserial PRIMARY KEY,
    journal_id       int NOT NULL REFERENCES journals ON DELETE CASCADE,
    lang             text,
    title            text NOT NULL,
    alias_type       text NOT NULL DEFAULT 'official',
    title_normalized text NOT NULL
);
CREATE INDEX journal_titles_fts  ON journal_titles USING gin (to_tsvector('simple', title_normalized));
CREATE INDEX journal_titles_trgm ON journal_titles USING gin (title_normalized gin_trgm_ops);

CREATE TABLE journal_status (
    status_id        bigserial PRIMARY KEY,
    journal_id       int NOT NULL REFERENCES journals ON DELETE CASCADE,
    version_id       int NOT NULL REFERENCES import_versions,
    list_level       text NOT NULL,
    status           text NOT NULL DEFAULT 'active',
    inclusion_raw    text,
    order_raw        text
);

CREATE TABLE journal_embeddings (
    journal_id int NOT NULL REFERENCES journals ON DELETE CASCADE,
    model      text NOT NULL,
    embedding  vector,
    text_hash  text NOT NULL,
    PRIMARY KEY (journal_id, model)
);
