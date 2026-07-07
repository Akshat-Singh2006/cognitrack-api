from fastapi import FastAPI
from pydantic import BaseModel
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv

# Load the secret variables from the .env file
load_dotenv()

# 1. Initialize the application state
app = FastAPI()

# 2. Define the exact coordinates to find your Postgres engine
DB_CONFIG = {
    "dbname": "cognitrack",
    "user": "postgres",
    "password": os.getenv("DB_PASSWORD"), # <-- Securely pulls from .env!
    "host": "127.0.0.1",
    "port": "5432"
}

# --- 1. The Pydantic Model (The Data Struct) ---
class DeckCreate(BaseModel):
    user_id: int
    deck_name: str

# --- 2. The GET Endpoint (Simple Test) ---
@app.get("/test")
def read_test():
    return {"message": "My server is alive!"}

# --- 3. The POST Endpoint (Integration Task) ---
@app.post("/decks")
def create_deck(deck: DeckCreate):
    # A. Open connection
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # B. Execute the INSERT command
    # We use %s as variables to safely pass the Python data into SQL
    cursor.execute("""
        INSERT INTO Decks (user_id, deck_name) 
        VALUES (%s, %s) RETURNING id, deck_name;
    """, (deck.user_id, deck.deck_name))
    
    # C. Save the transaction to the database
    new_deck = cursor.fetchone()
    conn.commit()
    
    # D. Close connection
    cursor.close()
    conn.close()
    
    # E. Return success to the user
    return {"message": "Deck created successfully!", "deck": new_deck}

# --- 4. The GET Endpoint (Fetch Data Out) ---
@app.get("/decks/{user_id}")
def get_user_decks(user_id: int):
    # A. Open connection
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # B. Execute the SELECT command
    # The trailing comma in (user_id,) is required by psycopg2 to make it a tuple!
    cursor.execute("""
        SELECT id, deck_name FROM Decks 
        WHERE user_id = %s;
    """, (user_id,))
    
    # C. Fetch ALL matching rows
    user_decks = cursor.fetchall()
    
    # D. Close connection 
    # (Notice we DO NOT need conn.commit() here because we didn't change any data!)
    cursor.close()
    conn.close()
    
    # E. Return the list of decks
    return {"decks": user_decks}