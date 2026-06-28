
import os
import sqlite3
import shutil
import uuid
import json
import asyncio
from urllib import request
from uuid import uuid4

from pydantic import BaseModel
from dotenv import load_dotenv
from agent import run_agent

from openai import OpenAI
from fastapi.middleware.cors import CORSMiddleware
from text_chunker import chunk_text
from document_parser import parse_document
from embeddings import get_embedding
from fastapi import FastAPI, UploadFile, File
from planner import plan_task
from fastapi.responses import StreamingResponse
from search import search_relevant_chunks, search_relevant_chunks_chroma
from database import init_db, get_db, SessionLocal, ChatMessage, Document, DocumentChunk, init_memory_tables, seed_memory_categories
from vector_store import add_chunk_to_vector_store
from routes.memory_routes import router as memory_router
from services.memory_service import create_memory, get_all_memories, get_memory_by_id, update_memory, delete_memory, get_all_categories, get_recent_summaries, get_user_preferences
from services.memory_extractor_service import extract_memory
from services.conversation_manager import get_recent_conversation, build_conversation_context
from services.summarizer import get_conversation_count, summarize_conversation
from prompts.system_prompt import AGENT_PERSONA
from agent import run_agent, generate_final_answer
from executor import execute_task, execute_tasks

load_dotenv()

app = FastAPI()

init_db()

init_memory_tables()
seed_memory_categories()
app.include_router(memory_router)

preferences = get_user_preferences()
preference_context = "\n".join(
    [f"- {p}" for p in preferences]
)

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

class PlannerRequest(BaseModel):

    goal: str



UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/agent/chat")
def agent_chat(request: ChatRequest):
    result = run_agent(request.message)
    return {
        "success": True,
        "user_message": request.message,
        "ai_response": result["final_answer"],
        "plan": result["plan"],
        "tool_results": result["tool_results"]
    }

@app.post("/agent/chat/stream")
def agent_chat_stream(request: ChatRequest):

    def event_generator():
        user_message = request.message

        yield f"data: {json.dumps({'type': 'thinking', 'message': 'Understanding user request'})}\n\n"

        plan = plan_task(user_message)
        tasks = plan.get("tasks", [])

        yield f"data: {json.dumps({'type': 'plan', 'tasks': tasks})}\n\n"

        tool_results = []

        for task in tasks:
            task_name = task.get("task", "Executing task")

            yield f"data: {json.dumps({'type': 'thinking', 'message': task_name})}\n\n"

            result = execute_task(task, user_message)
            tool_results.append(result)

            yield f"data: {json.dumps({'type': 'tool_result', 'result': result})}\n\n"

        yield f"data: {json.dumps({'type': 'thinking', 'message': 'Generating final answer'})}\n\n"

        final_answer = generate_final_answer(
            user_message=user_message,
            plan=plan,
            tool_results=tool_results
        )

        yield f"data: {json.dumps({'type': 'answer', 'message': final_answer})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream"
    )

@app.post("/planner")
def planner(request: PlannerRequest):

    plan = plan_task(request.goal)

    return {

        "success": True,

        "goal": request.goal,

        "plan": plan,

    }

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
    db = None

    try:
        db = SessionLocal()

        # =========================
        # Step 1: 自动提取 Memory
        # =========================
        extracted_memories = extract_memory(request.message)

        # =========================
        # Step 2: 自动保存 Memory
        # =========================
        for memory_content in extracted_memories:
            create_memory(
                title="Auto Memory",
                content=memory_content,
                category_id=1,
                source="auto"
            )

        # =========================
        # Step 3: 读取 Long-term Memory
        # =========================
        memories = get_all_memories()

        if len(memories) > 0:
            memory_context = "\n".join(
                [f"- {memory['content']}" for memory in memories]
            )
        else:
            memory_context = "No saved memories yet."

        # =========================
        # Step 4: 读取 Summary Memory
        # =========================
        recent_summaries = get_recent_summaries(limit=3)

        if len(recent_summaries) > 0:
            summary_context = "\n\n".join(
                [f"- {summary['content']}" for summary in recent_summaries]
            )
        else:
            summary_context = "No conversation summary yet."

        # =========================
        # Step 5: 读取 Recent Conversation
        # =========================
        recent_messages = get_recent_conversation(
            session_id=session_id,
            limit=6
        )

        conversation_context = build_conversation_context(recent_messages)

        # =========================
        # Step 6: 合并 Memory Context
        # =========================
        full_memory_context = f"""
User Profile / Long-term Memories:
{memory_context}

Recent Conversation Summary:
{summary_context}

Recent Conversation History:
{conversation_context}

User Preferences:
{preference_context}
"""

        # =========================
        # Step 7: 运行 Agent Loop
        # =========================
        agent_result = run_agent(
            user_message=request.message,
            memory_context=full_memory_context
        )

        ai_text = agent_result["answer"]

        # =========================
        # Step 8: 保存聊天记录
        # =========================
        chat_record = ChatMessage(
            session_id=session_id,
            user_message=request.message,
            ai_response=ai_text
        )

        db.add(chat_record)
        db.commit()
        db.refresh(chat_record)

        created_at = chat_record.created_at

        # =========================
        # Step 9: 自动生成 Summary
        # =========================
        conversation_count = get_conversation_count(session_id)

        summary_memory = None

        if conversation_count > 0 and conversation_count % 20 == 0:
            summary_memory = summarize_conversation(
                client=client,
                session_id=session_id
            )

        return {
            "success": True,
            "session_id": session_id,
            "user_message": request.message,
            "saved_memories": extracted_memories,
            "memory_context": memory_context,
            "summary_context": summary_context,
            "conversation_context": conversation_context,
            "conversation_count": conversation_count,
            "summary_created": summary_memory is not None,
            "agent_plan": agent_result["plan"],
            "agent_execution_results": agent_result["execution_results"],
            "ai_response": ai_text,
            "created_at": created_at
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

    finally:
        if db:
            db.close()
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

@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    async def event_generator():
        session_id = request.session_id or str(uuid.uuid4())

        yield f"data: {json.dumps({'type': 'session', 'session_id': session_id})}\n\n"

        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Understand user request'})}\n\n"
        await asyncio.sleep(0.3)

        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Search relevant documents'})}\n\n"

        relevant_chunks = search_relevant_chunks_chroma(
            request.message,
            top_k=3,
        )

        if len(relevant_chunks) == 0:
            answer = "I couldn't find relevant information in your uploaded documents."

            yield f"data: {json.dumps({'type': 'answer', 'content': answer})}\n\n"

            db = SessionLocal()
            chat_message = ChatMessage(
                session_id=session_id,
                user_message=request.message,
                ai_response=answer,
            )
            db.add(chat_message)
            db.commit()
            db.close()

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            return

        document_context = "\n\n".join(
            [chunk["content"] for chunk in relevant_chunks]
        )

        yield f"data: {json.dumps({'type': 'thinking', 'content': 'Generate final answer'})}\n\n"

        prompt = f"""
You are a helpful personal knowledge assistant.

Use the following document context to answer the user's question.
If the answer cannot be found in the context, say you could not find relevant information.

Document context:
{document_context}

User question:
{request.message}
"""

        stream = client.responses.create(
            model="gpt-4.1-mini",
            input=prompt,
            stream=True,
        )

        full_answer = ""

        for event in stream:
            if event.type == "response.output_text.delta":
                delta = event.delta
                full_answer += delta

                yield f"data: {json.dumps({'type': 'answer', 'content': delta})}\n\n"

        db = SessionLocal()
        chat_message = ChatMessage(
            session_id=session_id,
            user_message=request.message,
            ai_response=full_answer,
        )
        db.add(chat_message)
        db.commit()
        db.close()

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )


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