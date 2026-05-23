# Symptom Triage Chatbot

An AI-powered medical triage backend system that helps patients describe their symptoms in a structured manner through a multi-turn conversation. The extracted symptoms are stored as nodes in a Neo4J knowledge graph, forming relationships between symptoms, medical conditions, and patient profiles.

At the end of the session, the system generates a structured summary for doctors along with an urgency flag (EMERGENCY / URGENT / NORMAL), powered by a **Retrieval-Augmented Generation (RAG)** architecture for highly accurate diagnosis that mimics a specialist doctor's assessment.

## Key Features

- **Hybrid RAG Architecture:** Uses Neo4J Knowledge Graph as a retriever based on verified medical knowledge (109 local Indonesian diseases) and Groq LLM (LLaMA-3.3-70B) as a re-ranker that comprehends the full context of the patient's story.
- **Stateful Conversation:** Utilizes LangGraph to manage the conversation state, ensuring all necessary information (duration, severity scale 1-10) is gathered before proceeding to analysis.
- **Automated Urgency Flagging:** Automatically flags cases as Emergency based on red-flag keywords, severity scores, and symptom counts.
- **Cross-Patient Pattern Learning:** Stores patient sessions in Neo4J, allowing the graph to grow and reveal patterns across different patient profiles.

## Tech Stack

- **API Framework:** FastAPI (Async, static file serving)
- **Conversation Flow:** LangGraph (State machine with MemorySaver)
- **LLM Orchestration:** LangChain (Extraction chain, RAG re-ranking)
- **LLM Provider:** Groq (`llama-3.3-70b-versatile`)
- **Knowledge Graph:** Neo4J 5.x
- **Relational DB:** PostgreSQL 15+ (Sessions, conversation history)
- **Validation:** Pydantic v2

## Setup Instructions

### Prerequisites
- Python 3.11+
- Docker & Docker Compose (for Neo4J & PostgreSQL)
- Groq API Key (Free tier available at console.groq.com)

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yogaandriram/SymptomTriageChatbot
   cd SymptomTriageChatbot
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables:**
   Copy `.env.example` to `.env` and fill in your credentials (GROQ_API_KEY, database passwords, etc.).

5. **Start Databases (Docker):**
   ```bash
   docker-compose up -d
   ```

6. **Initialize Database Schemas & Seed Knowledge Graph:**
   ```bash
   python scripts/init_postgres.py
   python scripts/init_neo4j.py
   python scripts/seed_user_dataset.py
   ```

7. **Run the Development Server:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

8. **Access the Chatbot UI:**
   Open `http://localhost:8000` in your web browser.

## API Endpoints

- `GET /` - Serve Chatbot UI
- `POST /api/v1/sessions` - Create a new patient session
- `POST /api/v1/chat/message` - Send message and receive chatbot response
- `GET /api/v1/summary/{session_id}` - Retrieve doctor summary (triggers RAG pipeline)
- `GET /api/v1/health` - Health check

## License
MIT License
