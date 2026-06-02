import os
import os
import sqlite3
import shutil
import json
from urllib import request

from pydantic import BaseModel
from dotenv import load_dotenv
from openai import OpenAI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db, SessionLocal, ChatMessage, Document, DocumentChunk
from text_chunker import chunk_text
from uuid import uuid4
from document_parser import parse_document
from embeddings import get_embedding
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from search import search_relevant_chunks
from search import search_relevant_chunks_chroma
from vector_store import add_chunk_to_vector_store

load_dotenv()

app = FastAPI()

init_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],

)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None

UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    allowed_extensions = [".pdf", ".txt", ".md"]

    filename = file.filename
    ext = os.path.splitext(filename)[1].lower()

    if ext not in allowed_extensions:
        return {
            "success": False,
            "message": "Only PDF, TXT and Markdown files are allowed"
        }

    file_path = os.path.join(UPLOAD_DIR, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        content = parse_document(file_path)
    except Exception as e:
        return {
            "success": False,
            "message": f"File uploaded, but parsing failed: {str(e)}"
        }

    # ===== 保存文件进数据库 =====

    db = SessionLocal()

    new_document = Document(
        filename=filename,
        filepath=file_path,
        content=content
    )

    db.add(new_document)
    db.commit()
    db.refresh(new_document)

    document_id = new_document.id

    chunks = chunk_text(content)

    for index, chunk in enumerate(chunks):

        vector = get_embedding(chunk)

        new_chunk = DocumentChunk(
            document_id=document_id,
            filename=filename,
            chunk_index=index,
            content=chunk,
            embedding=json.dumps(vector)
        )

        db.add(new_chunk)
        db.commit()
        db.refresh(new_chunk)

        add_chunk_to_vector_store(
            chunk_id=new_chunk.id,
            document_id=document_id,
            filename=filename,
            chunk_index=index,
            content=chunk,
            embedding=vector
        )

    db.commit()

    total_chunks = len(chunks)

    db.close()
    # ====================
    return {
        "success": True,
        "message": "File uploaded, parsed, saved, and chunked successfully",
        "document_id": document_id,
        "filename": filename,
        "content_preview": content[:500],
        "content_length": len(content),
        "total_chunks": total_chunks
    }

@app.get("/documents")
def get_documents():

    db = SessionLocal()

    docs = db.query(Document).all()

    result = []

    for doc in docs:
        result.append({
            "id": doc.id,
            "filename": doc.filename,
            "uploaded_at": doc.uploaded_at
        })

    db.close()

    return result

@app.get("/search")
def search(query: str):
    results = search_relevant_chunks_chroma(query)

    return {
        "success": True,
        "query": query,
        "results": results
    }

@app.get("/documents/{doc_id}")
def get_document(doc_id: int):

    db = SessionLocal()

    doc = (
        db.query(Document)
        .filter(Document.id == doc_id)
        .first()
    )

    db.close()

    if not doc:
        return {"error": "not found"}

    return {
        "id": doc.id,
        "filename": doc.filename,
        "content": doc.content
    }


@app.get("/documents/{doc_id}/chunks")
def get_document_chunks(doc_id: int):
    db = SessionLocal()

    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc_id)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )

    result = []

    for chunk in chunks:
        result.append({
            "id": chunk.id,
            "document_id": chunk.document_id,
            "filename": chunk.filename,
            "chunk_index": chunk.chunk_index,
            "content_preview": chunk.content[:300],
            "content_length": len(chunk.content),
            "embedding_size": len(json.loads(chunk.embedding)) if chunk.embedding else 0
        })

    db.close()

    return {
        "success": True,
        "total_chunks": len(result),
        "chunks": result
        
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/chat")
def chat(request: ChatRequest):
    session_id = request.session_id or str(uuid4())

    try:
        db = SessionLocal()

        relevant_chunks = search_relevant_chunks_chroma(
            request.message,
            top_k=3
        )

        if len(relevant_chunks) == 0:
            return {
                "success": True,
                "session_id": session_id,
                "user_message": request.message,
                "ai_response": "I couldn't find relevant information in your uploaded documents."
            }
        
        if relevant_chunks[0]["distance"] > 1.0:
            return {
            "success": True,
            "session_id": session_id,
            "user_message": request.message,
            "ai_response": "I couldn't find relevant information in your uploaded documents."
        }
        document_context = ""

        for chunk in relevant_chunks:
            document_context += f"""
            Filename: {chunk["filename"]}

            Content:
            {chunk["content"]}

            ---
            """
        user_prompt = f"""
        Use the following relevant document chunks to answer the user's question.

        If the answer is not in the context, say you cannot find it in the uploaded files.

        Context:
        {document_context}

        Question:
        {request.message}
        """


        response = client.responses.create(
            model="gpt-4.1-mini",
            input=[
                {
                    "role": "system",
                    "content": "You are a helpful personal knowledge assistant. Answer clearly, concisely, and in the same language as the user. When using uploaded documents, mention which document you referred to."
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ]
        )

        ai_text = response.output_text

        chat_record = ChatMessage(
            session_id=session_id,
            user_message=request.message,
            ai_response=ai_text
        )

        db.add(chat_record)
        db.commit()
        db.refresh(chat_record)

        created_at = chat_record.created_at

        db.close()

        return {
            "success": True,
            "session_id": session_id,
            "user_message": request.message,
            "ai_response": ai_text,
            "created_at": created_at
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
    
@app.get("/history/{session_id}")
def get_history(session_id: str):
    db = SessionLocal()

    records = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    db.close()

    return {
        "success": True,
        "session_id": session_id,
        "messages": [
            {
                "id": item.id,
                "user_message": item.user_message,
                "ai_response": item.ai_response,
                "created_at": item.created_at
            }
            for item in records
        ]
    }

@app.get("/sessions")
def get_sessions():
    db = SessionLocal()

    records = (
        db.query(ChatMessage)
        .order_by(ChatMessage.created_at.desc())
        .all()
    )

    db.close()

    sessions = {}

    for item in records:
        if item.session_id not in sessions:
            sessions[item.session_id] = {
                "session_id": item.session_id,
                "title": item.user_message[:30],
                "created_at": item.created_at
            }

    return {
        "success": True,
        "sessions": list(sessions.values())
    }