-- 1. DESTROY OLD TABLES (CASCADE forces it to delete everything connected)
DROP TABLE IF EXISTS Cards CASCADE;
DROP TABLE IF EXISTS Decks CASCADE;
DROP TABLE IF EXISTS Users CASCADE;
DROP TABLE IF EXISTS study_logs CASCADE;

-- 2. REBUILD USERS
CREATE TABLE Users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL
);

-- 3. REBUILD DECKS
CREATE TABLE Decks (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES Users(id) ON DELETE CASCADE,
    deck_name VARCHAR(100) NOT NULL
);

-- 4. REBUILD CARDS (With all Phase 4 math columns included!)
CREATE TABLE Cards (
    id SERIAL PRIMARY KEY,
    deck_id INT REFERENCES Decks(id) ON DELETE CASCADE,
    front_text TEXT NOT NULL,
    back_text TEXT NOT NULL,
    next_review_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    interval_days INT DEFAULT 0,
    ease_factor REAL DEFAULT 2.5,
    repetitions INT DEFAULT 0
);

-- 5. REBUILD STUDY LOGS (The Audit Trail for Phase 5)
CREATE TABLE study_logs (
    id SERIAL PRIMARY KEY,
    card_id INT REFERENCES Cards(id) ON DELETE CASCADE,
    user_id INT REFERENCES Users(id) ON DELETE CASCADE,
    score INT CHECK (score >= 1 AND score <= 5),
    reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_cards_next_review ON Cards(next_review_date);