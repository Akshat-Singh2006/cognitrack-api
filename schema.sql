-- ==========================================
-- COGNITRACK API - DATABASE SCHEMA
-- ==========================================

-- 1. USERS TABLE
-- This is the top level of our data hierarchy. 
CREATE TABLE Users (
    -- SERIAL: Acts like an atomic counter (1, 2, 3...) for new rows.
    -- PRIMARY KEY: Tells Postgres this column is the absolute unique identifier.
    id SERIAL PRIMARY KEY,
    
    -- VARCHAR(50): A string with a strict maximum length of 50 characters.
    -- NOT NULL: Enforces that a row cannot be saved if this is left blank.
    username VARCHAR(50) NOT NULL
);

-- 2. DECKS TABLE
-- Stores the folders/categories that will hold the flashcards.
CREATE TABLE Decks (
    id SERIAL PRIMARY KEY,
    
    -- FOREIGN KEY (The Pointer): Links this deck to a specific user.
    -- ON DELETE CASCADE: The "Destructor". If a User is deleted from the database,
    -- Postgres will automatically delete all Decks pointing to that User.
    user_id INT REFERENCES Users(id) ON DELETE CASCADE,
    
    deck_name VARCHAR(100) NOT NULL
);

-- 3. CARDS TABLE
-- Stores the actual study material. we don't put a user_id here.
-- We know who owns the card by checking which deck it belongs to!
CREATE TABLE Cards (
    id SERIAL PRIMARY KEY,
    
    -- FOREIGN KEY: Links this individual card to a specific deck.
    -- ON DELETE CASCADE: If a Deck is deleted, all Cards inside it are instantly destroyed.
    deck_id INT REFERENCES Decks(id) ON DELETE CASCADE,
    
    -- TEXT: Used instead of VARCHAR because a flashcard's content might be very long.
    front_text TEXT NOT NULL,
    back_text TEXT NOT NULL
);