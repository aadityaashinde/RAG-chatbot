from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from contextlib import asynccontextmanager
import os
import sys

# Import RAG components
from data_processor import process_all_data
from rag_engine import RAGEngine

# Global RAG engine instance
rag_engine: RAGEngine = None

def init_rag_engine():
    """Initialize the RAG engine with CSV data."""
    global rag_engine
    print("=" * 50, file=sys.stderr)
    print("INITIALIZING RAG ENGINE...", file=sys.stderr)

    try:
        rag_engine = RAGEngine()
        chunks = process_all_data()
        rag_engine.load_chunks(chunks)
        print(f"RAG ENGINE READY with {len(chunks)} chunks!", file=sys.stderr)
        print("=" * 50, file=sys.stderr)
    except Exception as e:
        print(f"RAG INIT ERROR: {e}", file=sys.stderr)
        raise

# Lifespan context manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_rag_engine()
    yield
    # Shutdown
    print("Shutting down...", file=sys.stderr)

app = FastAPI(title="Investment Fund RAG", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    answer: str
    query: str
    sources: list = []

# Frontend path
frontend_path = os.path.join(os.path.dirname(__file__), "frontend")

# Health check
@app.get("/health")
def health():
    global rag_engine
    return {
        "status": "OK",
        "rag_loaded": rag_engine is not None and len(rag_engine.chunks) > 0,
        "chunks_count": len(rag_engine.chunks) if rag_engine else 0
    }

# RAG Query endpoint
@app.post("/api/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    RAG Query endpoint - processes user questions about holdings and trades.
    Only answers from the CSV data context.
    """
    global rag_engine

    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    if rag_engine is None:
        return QueryResponse(
            answer="Sorry can not find the answer",
            query=request.query,
            sources=[]
        )

    try:
        result = rag_engine.query(request.query)
        return QueryResponse(
            answer=result["answer"],
            query=result["query"],
            sources=result.get("sources", [])
        )
    except Exception as e:
        print(f"Query error: {e}", file=sys.stderr)
        return QueryResponse(
            answer="Sorry can not find the answer",
            query=request.query,
            sources=[]
        )

# Serve frontend HTML
@app.get("/")
async def serve_frontend():
    return FileResponse(os.path.join(frontend_path, "index.html"))

# Serve static files (CSS, JS)
app.mount("/static", StaticFiles(directory=frontend_path), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
