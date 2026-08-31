# Personal Knowledge Agent

An AI-powered personal knowledge management system that enables users to upload documents, search their personal knowledge base, and ask context-aware questions using Retrieval-Augmented Generation (RAG).

The application combines semantic search, vector embeddings, conversation memory, and real-time streaming responses to provide accurate answers based on user-provided information rather than relying solely on the language model's built-in knowledge.

---

# Features

- Upload PDF, TXT, and Markdown documents
- Automatic document parsing and text chunking
- Semantic search using ChromaDB vector database
- Retrieval-Augmented Generation (RAG)
- OpenAI embeddings and chat models
- Conversation memory and chat history
- Real-time streaming responses using Server-Sent Events (SSE)
- AI task planning and execution workflow
- Modern full-stack web interface built with Next.js and FastAPI

---

# Demo

> Replace the placeholder below with screenshots of your application.

![Application Screenshot](docs/demo.png)

Suggested screenshots:
- Home page
- Chat interface
- Agent Thinking panel
- File upload page

---

# Tech Stack

## Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS

## Backend

- Python
- FastAPI
- SQLAlchemy
- Server-Sent Events (SSE)

## Database

- SQLite
- ChromaDB (Vector Database)

## AI Technologies

- OpenAI API
- Text Embeddings
- Retrieval-Augmented Generation (RAG)
- Semantic Search
- Prompt Engineering

---

# Architecture

```text
                User
                  │
                  ▼
        Next.js Frontend
                  │
           HTTP / SSE
                  │
                  ▼
         FastAPI Backend
                  │
      ┌───────────┼───────────┐
      │           │           │
      ▼           ▼           ▼
 Document      Memory      AI Agent
 Processing    Service     Planner
      │           │           │
      └───────────┼───────────┘
                  │
      ┌───────────┼────────────┐
      ▼                        ▼
   SQLite                  ChromaDB
 Chat History           Vector Search
 Sessions               Embeddings
 Memories

                  │
                  ▼
             OpenAI API
```

---

# Project Structure

```text
personal-knowledge-agent/
├── frontend/
├── backend/
├── database/
├── docs/
├── README.md
├── .gitignore
└── .env.example
```

---

# How It Works

1. Users upload documents through the web interface.
2. The backend extracts text from each document.
3. Documents are split into smaller chunks.
4. Each chunk is converted into vector embeddings using the OpenAI Embedding API.
5. Embeddings are stored in ChromaDB.
6. When a question is submitted, the query is also converted into an embedding.
7. ChromaDB retrieves the most relevant document chunks.
8. The retrieved context is combined with the user's question.
9. The LLM generates an answer using the retrieved information.
10. Responses are streamed to the frontend in real time.

---

# Key Technical Features

## Retrieval-Augmented Generation (RAG)

Instead of relying solely on the language model, the application retrieves relevant information from uploaded documents before generating responses, producing answers grounded in the user's own knowledge base.

## Semantic Vector Search

Document chunks are converted into embeddings and stored in ChromaDB. Similarity search retrieves the most relevant information for every user query.

## Conversation Memory

Chat history and extracted memories are stored in SQLite so previous interactions can be incorporated into future conversations.

## Real-Time Streaming

Responses are streamed from the FastAPI backend to the Next.js frontend using Server-Sent Events (SSE), allowing users to read answers as they are generated.

## AI Agent Workflow

The system separates planning and execution. The planner determines which tools should be used, while the executor performs document search, memory retrieval, and response generation.

---

# Getting Started

## Clone the repository

```bash
git clone https://github.com/yourusername/personal-knowledge-agent.git
cd personal-knowledge-agent
```

## Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Create a `.env` file:

```env
OPENAI_API_KEY=your_api_key
```

---

# Future Improvements

- User authentication
- Docker deployment
- Cloud deployment
- Multi-user support
- Source citations
- Hybrid search
- Automated testing
- CI/CD pipeline

---

# Author

**Jaycee**

Master of Computer Science, The University of Sydney

- GitHub: [https://github.com/JcBao0327](https://github.com/JcBao0327)
- LinkedIn: [https://www.linkedin.com/in/yourprofile](https://www.linkedin.com/in/jaycee-bao/)
