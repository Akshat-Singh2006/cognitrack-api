import asyncpg
from fastapi import FastAPI
from pydantic import BaseModel, Field
import os
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from algo import calculate_sm2

# Load the secret variables from the .env file
load_dotenv()

# Define the exact coordinates to find your Postgres engine
DB_CONFIG = {
    "database": "cognitrack",
    "user": "postgres",
    "password": os.getenv("DB_PASSWORD"), 
    "host": "127.0.0.1",
    "port": "5432"
}

# --- The Modern FastAPI Lifespan (Fixes Deprecation Warnings) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create the connection pool
    app.state.pool = await asyncpg.create_pool(**DB_CONFIG)
    yield # Hand control back to FastAPI to run the server
    # Shutdown: Clean up the connection pool
    await app.state.pool.close()

# Initialize the application state with the lifespan
app = FastAPI(lifespan=lifespan)

# --- The Pydantic Models ---
class DeckCreate(BaseModel):
    user_id: int
    deck_name: str

class CardCreate(BaseModel):
    deck_id: int
    front_text: str
    back_text: str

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

# --- API Endpoints ---

@app.post("/users")
async def create_user(user: UserCreate):
    async with app.state.pool.acquire() as conn:
        new_user = await conn.fetchrow("""
            INSERT INTO Users (username) 
            VALUES ($1) RETURNING id, username;
        """, user.username)
    # The 'if new_user else {}' silences the linter type warnings
    return {"message": "User created successfully!", "user": dict(new_user) if new_user else {}}

@app.post("/decks")
async def create_deck(deck: DeckCreate):
    async with app.state.pool.acquire() as conn:
        new_deck = await conn.fetchrow("""
            INSERT INTO Decks (user_id, deck_name) 
            VALUES ($1, $2) RETURNING id, deck_name;
        """, deck.user_id, deck.deck_name)
    return {"message": "Deck created successfully!", "deck": dict(new_deck) if new_deck else {}}

@app.get("/decks/{user_id}")
async def get_user_decks(user_id: int):
    async with app.state.pool.acquire() as conn:
        user_decks = await conn.fetch("""
            SELECT id, deck_name FROM Decks 
            WHERE user_id = $1;
        """, user_id)
    return {"decks": [dict(deck) for deck in user_decks]}

@app.post("/cards")
async def create_card(card: CardCreate):
    async with app.state.pool.acquire() as conn:
        new_card = await conn.fetchrow("""
            INSERT INTO Cards (deck_id, front_text, back_text) 
            VALUES ($1, $2, $3) RETURNING id, front_text;
        """, card.deck_id, card.front_text, card.back_text)
    return {"message": "Card created successfully!", "card": dict(new_card) if new_card else {}}

@app.get("/study-session/{deck_id}")
async def get_study_session(deck_id: int):
    async with app.state.pool.acquire() as conn:
        due_cards = await conn.fetch("""
            SELECT id, front_text, back_text 
            FROM Cards 
            WHERE deck_id = $1 AND next_review_date <= CURRENT_TIMESTAMP;
        """, deck_id)
    return {"due_cards": [dict(card) for card in due_cards]}

@app.post("/review")
async def submit_review(review: CardReview):
    async with app.state.pool.acquire() as conn:
        try:
            # STEP 1: Fetch stats
            card_stats = await conn.fetchrow("""
                SELECT c.repetitions, c.interval_days, c.ease_factor, d.user_id
                FROM Cards c
                JOIN Decks d ON c.deck_id = d.id
                WHERE c.id = $1;
            """, review.card_id)
            
            if not card_stats:
                return {"error": "Card not found"}

            # STEP 2: Execute SM-2 Math
            new_n, new_interval, new_ease = calculate_sm2(
                review.score, 
                card_stats["repetitions"], 
                card_stats["interval_days"], 
                card_stats["ease_factor"]
            )

            # STEP 3: The Atomic Transaction
            async with conn.transaction():
                # Operation A: Update Flashcard State
                updated_card = await conn.fetchrow("""
                    UPDATE Cards 
                    SET repetitions = $1,
                        interval_days = $2,
                        ease_factor = $3,
                        next_review_date = CURRENT_TIMESTAMP + make_interval(days => $4)
                    WHERE id = $5
                    RETURNING id, next_review_date;
                """, new_n, new_interval, new_ease, new_interval, review.card_id)

                # Operation B: Insert Audit Log
                await conn.execute("""
                    INSERT INTO study_logs (user_id, card_id, score, reviewed_at)
                    VALUES ($1, $2, $3, CURRENT_TIMESTAMP);
                """, card_stats["user_id"], review.card_id, review.score)
                
            # Safely scoped return inside the try block
            return {"message": "Card reviewed and logged!", "updates": dict(updated_card) if updated_card else {}}
            
        except Exception as e:
            return {"error": "Transaction failed", "details": str(e)}

@app.get("/analytics/{user_id}")
async def get_user_analytics(user_id: int):
    async with app.state.pool.acquire() as conn:
        # Get Total Cards Reviewed Today
        total_today_row = await conn.fetchrow("""
            SELECT COUNT(id) AS total_today 
            FROM study_logs 
            WHERE user_id = $1 AND reviewed_at::date = CURRENT_DATE;
        """, user_id)
        # Fallback to 0 if the linter gets confused about None
        total_today = total_today_row["total_today"] if total_today_row else 0
        
        # Get Overall Retention Rate (Average Score)
        avg_result_row = await conn.fetchrow("""
            SELECT AVG(score) AS average_score 
            FROM study_logs 
            WHERE user_id = $1;
        """, user_id)
        
        avg_result = avg_result_row["average_score"] if avg_result_row else 0.0
        retention_rate = round(avg_result, 2) if avg_result else 0.0

    return {
        "user_id": user_id,
        "cards_reviewed_today": total_today,
        "retention_rate": retention_rate
    }