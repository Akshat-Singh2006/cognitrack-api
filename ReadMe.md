🧠 CogniTrack: Spaced Repetition API

CogniTrack is a high-performance, data-driven REST API designed to manage human memory decay. It utilizes the SuperMemo-2 (SM-2) time-decay algorithm to intelligently schedule flashcard reviews, ensuring users study information precisely when they are likely to forget it.

Built with a focus on strict relational data integrity, ACID compliance, and algorithmic efficiency.

🛠️ Tech Stack

Language: Python 3

Framework: FastAPI (Asynchronous HTTP routing, Pydantic validation)

Database: PostgreSQL (Strict 3NF normalization, Relational integrity)

Driver: psycopg2 (Parameterized SQL execution)

🏗️ System Architecture & Database Design

The system relies on a strictly normalized relational database consisting of four core tables:

Users: Manages accounts and global statistics.

Decks: Collections of flashcards linked to Users via Foreign Keys (ON DELETE CASCADE).

Cards: The core unit holding flashcard text and the SM-2 tracking metrics (interval_days, ease_factor, repetitions, and next_review_date).

StudyLogs (Audit Trail): An append-only ledger recording every single review attempt for advanced time-series analytics.

⚡ Optimization Highlights

B-Tree Indexing: An index is applied to the Cards.next_review_date column, reducing the time complexity of the daily study-session query from $O(N)$ (sequential scan) to $O(\log n)$ (tree traversal).

Atomic Transactions: Review submissions update the Cards table and insert into the StudyLogs table simultaneously. If one fails, the entire transaction rolls back, guaranteeing data integrity.

🚀 API Endpoints

Decks & Cards (CRUD)

POST /users - Create a new user.

POST /decks - Create a new flashcard deck.

GET /decks/{user_id} - Retrieve all decks for a user.

POST /cards - Create a new flashcard in a deck.

The Spaced Repetition Engine

GET /study-session/{deck_id}

Fetches only the cards due for review today (next_review_date <= CURRENT_DATE).

POST /review

Accepts a user score (1-5). Passes the score and current card state through the SM-2 algorithm to calculate the new ease factor and interval, updates the database, and logs the attempt.

Analytics Dashboard

GET /analytics/{user_id}

Executes complex SQL aggregations (COUNT, AVG) against the append-only StudyLogs table to calculate total cards reviewed today and the user's overall memory retention rate.

📊 Performance Benchmarks

Tested with 1,000,000 flashcard records under simulated load.

Metric

Result

Optimization Technique

Database Query Latency

~4.5ms

B-Tree Indexing ($O(\log n)$)

API Round-Trip Latency (P99)

~40ms

Asynchronous I/O + Atomic Transactions

Benchmarks were performed in a local development environment. P99 latency ensures that 99% of requests are handled within the 40ms threshold, providing consistent performance even under high concurrency.

⚙️ Local Setup

Clone the repository

Create a virtual environment and install dependencies:

pip install -r requirements.txt



Setup PostgreSQL:

Create a database named cognitrack.

Open the sql/ folder and run the FactoryReset.sql script to build the schema.

Configure Environment Variables:

Create a .env file in the root directory and add your database password: DB_PASSWORD=yourpassword

Run the FastAPI Server:

uvicorn main:app --reload