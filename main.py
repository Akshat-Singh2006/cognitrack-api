from fastapi import FastAPI
from pydantic import BaseModel, Field
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv
# importing the sm2 algorithm from algo.py
from algo import calculate_sm2

# Load the secret variables from the .env file
load_dotenv()

# Initialize the application state
app = FastAPI()

# Define the exact coordinates to find your Postgres engine
DB_CONFIG = {
    "dbname": "cognitrack",
    "user": "postgres",
    "password": os.getenv("DB_PASSWORD"), # <-- Securely pulls from .env!
    "host": "127.0.0.1",
    "port": "5432"
}

# --- The Pydantic Model (The Data Structs) ---
class DeckCreate(BaseModel):
    user_id: int
    deck_name: str

class CardCreate(BaseModel):
    deck_id: int
    front_text: str
    back_text: str

# new data struct for when a user submits an answer
class CardReview(BaseModel):
    card_id: int = Field(..., description="The ID of the flashcard being reviewed")
    score: int = Field(
        ..., 
        ge=1, 
        le=5, 
        description="Score meaning:\n1 = Complete Blackout\n2 = Familiar, but forgot\n3 = Recalled with difficulty\n4 = Good recall\n5 = Perfect / Easy"
    )

class UserCreate(BaseModel):
    username: str

# --- The POST Endpoint (Create User) ---
@app.post("/users")
def create_user(user: UserCreate):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    cursor.execute("""
        INSERT INTO Users (username) 
        VALUES (%s) RETURNING id, username;
    """, (user.username,))
    
    new_user = cursor.fetchone()
    conn.commit()
    
    cursor.close()
    conn.close()
    
    return {"message": "User created successfully!", "user": new_user}

# --- The POST Endpoint (Create Decks) ---
@app.post("/decks")
def create_deck(deck: DeckCreate):
    # Open connection
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Execute the INSERT command
    # We use %s as variables to safely pass the Python data into SQL
    cursor.execute("""
        INSERT INTO Decks (user_id, deck_name) 
        VALUES (%s, %s) RETURNING id, deck_name;
    """, (deck.user_id, deck.deck_name))
    
    # Save the transaction to the database
    new_deck = cursor.fetchone()
    conn.commit()
    
    # Close connection
    cursor.close()
    conn.close()
    
    # Return success to the user
    return {"message": "Deck created successfully!", "deck": new_deck}

# --- The GET Endpoint (Fetch Data Out) ---
@app.get("/decks/{user_id}")
def get_user_decks(user_id: int):
    # Open connection
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Execute the SELECT command
    # The trailing comma in (user_id,) is required by psycopg2 to make it a tuple!
    cursor.execute("""
        SELECT id, deck_name FROM Decks 
        WHERE user_id = %s;
    """, (user_id,))
    
    # Fetch ALL matching rows
    user_decks = cursor.fetchall()
    
    # Close connection 
    # (Notice we DO NOT need conn.commit() here because we didn't change any data!)
    cursor.close()
    conn.close()
    
    # Return the list of decks
    return {"decks": user_decks}

# --- The POST Endpoint for Cards (Phase 3.5) ---
@app.post("/cards")
def create_card(card: CardCreate):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # We only insert the text. The database automatically fills in the math defaults!
    cursor.execute("""
        INSERT INTO Cards (deck_id, front_text, back_text) 
        VALUES (%s, %s, %s) RETURNING id, front_text;
    """, (card.deck_id, card.front_text, card.back_text))
    
    new_card = cursor.fetchone()
    conn.commit()
    
    cursor.close()
    conn.close()
    
    return {"message": "Card created successfully!", "card": new_card}

# --- The GET Endpoint (Study Session - Phase 4) ---
@app.get("/study-session/{deck_id}")
def get_study_session(deck_id: int):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # The Magic SQL Filter: Only grab cards if their review date is in the past!
    cursor.execute("""
        SELECT id, front_text, back_text 
        FROM Cards 
        WHERE deck_id = %s AND next_review_date <= CURRENT_TIMESTAMP;
    """, (deck_id,))
    
    due_cards = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return {"due_cards": due_cards}

# --- The POST Endpoint (Submit a Review - Phase 4) ---
@app.post("/review")
def submit_review(review: CardReview):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # FETCH THE CURRENT STATS
    cursor.execute("""
        SELECT repetitions, interval_days, ease_factor 
        FROM Cards WHERE id = %s;
    """, (review.card_id,))
    
    card_stats = cursor.fetchone()
    
    # Check if the card actually exists
    if not card_stats:
        return {"error": "Card not found"}

    # EXTRACT THE VARIABLES
    current_n = card_stats["repetitions"]
    current_interval = card_stats["interval_days"]
    current_ease = card_stats["ease_factor"]

    # using the sm2 algorithm
    new_n, new_interval, new_ease = calculate_sm2(review.score, current_n, current_interval, current_ease)

    # UPDATE THE DATABASE
    cursor.execute("""
        UPDATE Cards 
        SET repetitions = %s,
            interval_days = %s,
            ease_factor = %s,
            next_review_date = CURRENT_TIMESTAMP + make_interval(days => %s)
        WHERE id = %s
        RETURNING id, next_review_date;
    """, (new_n, new_interval, new_ease, new_interval, review.card_id)) 
    # Note: new_interval is passed twice! Once for the INT column, once for the Date Math.
    
    updated_card = cursor.fetchone()
    conn.commit()
    
    cursor.close()
    conn.close()
    
    return {"message": "Card reviewed!", "updates": updated_card}

# --- The GET Endpoint (Analytics Dashboard - Phase 5) ---
@app.get("/analytics/{user_id}")
def get_user_analytics(user_id: int):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Get Total Cards Reviewed Today
    cursor.execute("""
        SELECT COUNT(id) AS total_today 
        FROM study_logs 
        WHERE user_id = %s AND reviewed_at::date = CURRENT_DATE;
    """, (user_id,))
    total_today = cursor.fetchone()["total_today"]
    
    # Get Overall Retention Rate (Average Score)
    cursor.execute("""
        SELECT AVG(score) AS average_score 
        FROM study_logs 
        WHERE user_id = %s;
    """, (user_id,))
    
    avg_result = cursor.fetchone()["average_score"]
    
    # If a user hasn't reviewed anything yet, avg_result will be None. 
    # We round it to 2 decimal places if it exists, otherwise default to 0.
    retention_rate = round(avg_result, 2) if avg_result else 0.0

    cursor.close()
    conn.close()
    
    return {
        "user_id": user_id,
        "cards_reviewed_today": total_today,
        "retention_rate": retention_rate
    }