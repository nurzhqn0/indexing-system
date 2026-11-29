-- S1 fix round 1 (idempotent).
-- 1. The registry importer TRUNCATEs journals ... CASCADE; a FK from articles would wipe the article
--    index with it. journal_id stays a plain int, re-resolved by importer_articles.relink_journals().
DO $$
DECLARE c text;
BEGIN
    FOR c IN SELECT conname FROM pg_constraint
             WHERE conrelid = 'articles'::regclass AND contype = 'f'
               AND confrelid = 'journals'::regclass
    LOOP
        EXECUTE format('ALTER TABLE articles DROP CONSTRAINT %I', c);
    END LOOP;
END $$;

-- 2. Issue year (dc:source) and online date year (dc:date); articles.year = source_year, else date_year.
ALTER TABLE articles ADD COLUMN IF NOT EXISTS source_year int;
ALTER TABLE articles ADD COLUMN IF NOT EXISTS date_year int;

-- 3. Full-text search over keywords.
ALTER TABLE article_keywords
    ADD COLUMN IF NOT EXISTS tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple', keyword_norm)) STORED;
CREATE INDEX IF NOT EXISTS article_keywords_tsv ON article_keywords USING gin (tsv);
