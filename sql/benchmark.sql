-- ==========================================
-- COGNITRACK API - PERFORMANCE BENCHMARK
-- ==========================================
-- This script proves the performance impact of B-Tree indexing 
-- on our Spaced Repetition scheduling engine.

-- 1. GENERATE MOCK DATA (100,000 Flashcards)
-- We insert 100,000 cards into Deck #1 with random next_review_dates 
-- spread across the next 365 days.
INSERT INTO Cards (deck_id, front_text, back_text, next_review_date)
SELECT 
    1, 
    'Question ' || generate_series(1, 100000), 
    'Answer', 
    CURRENT_DATE + (random() * 365)::int;

-- ==========================================
-- TEST 1: WITHOUT INDEX (O(N) Sequential Scan)
-- ==========================================
-- Temporarily drop the index to simulate a poorly optimized database.
DROP INDEX IF EXISTS idx_cards_next_review;

-- Run the stopwatch. 
-- Look at the output for "Seq Scan" and note the "Execution Time" (in ms).
EXPLAIN ANALYZE 
SELECT * FROM Cards 
WHERE deck_id = 1 AND next_review_date <= CURRENT_DATE;

-- ==========================================
-- TEST 2: WITH B-TREE INDEX (O(log N) Index Scan)
-- ==========================================
-- Re-apply the B-Tree optimization.
CREATE INDEX idx_cards_next_review ON Cards(next_review_date);

-- Run the stopwatch again.
-- Look at the output for "Index Scan". The "Execution Time" should drop massively!
EXPLAIN ANALYZE 
SELECT * FROM Cards 
WHERE deck_id = 1 AND next_review_date <= CURRENT_DATE;

-- ==========================================
-- CLEANUP (Optional)
-- ==========================================
-- If you want to clear out the 100,000 fake cards after the test, uncomment the line below:
-- DELETE FROM Cards WHERE front_text LIKE 'Question %';