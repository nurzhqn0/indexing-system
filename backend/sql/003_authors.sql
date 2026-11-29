-- S2: author unification helpers (idempotent).
ALTER TABLE author_variants ADD COLUMN IF NOT EXISTS family_key text;
ALTER TABLE author_variants ADD COLUMN IF NOT EXISTS translit text;
CREATE INDEX IF NOT EXISTS author_variants_family_key ON author_variants (family_key text_pattern_ops);
CREATE INDEX IF NOT EXISTS author_variants_translit_trgm ON author_variants USING gin (translit gin_trgm_ops);
