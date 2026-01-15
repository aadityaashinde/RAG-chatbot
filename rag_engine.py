"""
RAG Engine - Retrieval Augmented Generation for Investment Fund Q&A
"""
import os
from typing import List, Dict, Optional
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Strict system prompt to only answer from context
SYSTEM_PROMPT = """You are an Investment Fund Assistant that ONLY answers questions based on the provided context from holdings and trades data.

CRITICAL RULES:
1. ONLY use information from the provided context to answer questions
2. If the answer is not found in the context, respond EXACTLY with: "Sorry can not find the answer"
3. Do NOT use any external knowledge or make assumptions
4. Do NOT answer questions unrelated to holdings, trades, portfolios, securities, or investment data
5. Be precise and cite specific data from the context when answering
6. If asked about topics outside the data (weather, general knowledge, coding, etc.), respond: "Sorry can not find the answer"

You have access to:
- Holdings data: portfolio positions, securities, quantities, prices, P&L, custodians
- Trades data: buy/sell transactions, trade details, allocations, counterparties

Answer questions concisely and accurately based ONLY on the context provided."""


class RAGEngine:
    def __init__(self):
        self.openrouter_key = os.getenv("OPENROUTER_API_KEY")
        self.openai_key = os.getenv("OPENAI_API_KEY")

        if not self.openrouter_key:
            raise ValueError("OPENROUTER_API_KEY not set in .env")

        # LLM client (OpenRouter)
        self.llm_client = OpenAI(
            api_key=self.openrouter_key,
            base_url="https://openrouter.ai/api/v1"
        )

        # Embeddings client (OpenAI direct or OpenRouter)
        # Try OpenAI first, fall back to OpenRouter
        if self.openai_key:
            self.embed_client = OpenAI(api_key=self.openai_key)
            self.embed_model = "text-embedding-3-small"
        else:
            # Use OpenRouter for embeddings (limited support)
            self.embed_client = OpenAI(
                api_key=self.openrouter_key,
                base_url="https://openrouter.ai/api/v1"
            )
            self.embed_model = "openai/text-embedding-3-small"

        self.llm_model = "openai/gpt-4o-mini"
        self.chunks: List[Dict] = []

    def load_chunks(self, chunks: List[Dict]):
        """Load pre-processed chunks into memory."""
        self.chunks = chunks
        print(f"Loaded {len(chunks)} chunks into RAG engine")

    def get_embedding(self, text: str) -> List[float]:
        """Get embedding for a text string."""
        try:
            response = self.embed_client.embeddings.create(
                model=self.embed_model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Embedding error: {e}")
            return []

    def simple_search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Simple keyword-based search as fallback."""
        query_lower = query.lower()
        # Split and filter short words
        query_terms = [t for t in query_lower.split() if len(t) > 2]

        # Also check metadata fields
        scored_chunks = []
        for chunk in self.chunks:
            text_lower = chunk["text"].lower()
            metadata = chunk.get("metadata", {})

            score = 0

            # Score based on term matches in text
            for term in query_terms:
                if term in text_lower:
                    score += text_lower.count(term)

            # Boost for metadata matches (portfolio, security, ticker)
            for key in ["portfolio", "security", "ticker", "trade_type"]:
                val = str(metadata.get(key, "")).lower()
                for term in query_terms:
                    if term in val:
                        score += 3  # Higher weight for metadata match

            # Boost for exact phrase match
            if query_lower in text_lower:
                score += 5

            if score > 0:
                scored_chunks.append((chunk, score))

        # Sort by score descending
        scored_chunks.sort(key=lambda x: x[1], reverse=True)
        return [chunk for chunk, score in scored_chunks[:top_k]]

    def search_similar_chunks(self, query: str, top_k: int = 5) -> List[Dict]:
        """Search for chunks similar to the query."""
        # Try embedding-based search first
        query_embedding = self.get_embedding(query)

        if query_embedding and len(query_embedding) > 0:
            # Calculate cosine similarity with all chunks
            # For now, use simple search since we don't have embeddings stored
            pass

        # Fall back to simple keyword search
        return self.simple_search(query, top_k)

    def generate_response(self, query: str, context_chunks: List[Dict]) -> str:
        """Generate a response using the LLM with retrieved context."""
        if not context_chunks:
            return "Sorry can not find the answer"

        # Build context from chunks
        context_parts = []
        for i, chunk in enumerate(context_chunks, 1):
            source = chunk.get("metadata", {}).get("source", "unknown")
            context_parts.append(f"[Source {i} - {source}]\n{chunk['text']}")

        context = "\n\n---\n\n".join(context_parts)

        # Build the prompt
        user_message = f"""Context from investment data:

{context}

---

User Question: {query}

Answer based ONLY on the context above. If the answer is not in the context, respond with "Sorry can not find the answer"."""

        try:
            response = self.llm_client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message}
                ],
                temperature=0.1,  # Low temperature for factual responses
                max_tokens=500
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"LLM error: {e}")
            return "Sorry can not find the answer"

    def query(self, user_query: str) -> Dict:
        """Main query method - retrieves context and generates response."""
        # Check for obviously out-of-scope queries
        out_of_scope_keywords = [
            "weather", "recipe", "joke", "story", "poem", "code", "programming",
            "python", "javascript", "who is", "what is the capital", "translate"
        ]
        query_lower = user_query.lower()
        if any(kw in query_lower for kw in out_of_scope_keywords):
            return {
                "answer": "Sorry can not find the answer",
                "query": user_query,
                "sources": []
            }

        # Search for relevant chunks
        relevant_chunks = self.search_similar_chunks(user_query, top_k=5)

        if not relevant_chunks:
            return {
                "answer": "Sorry can not find the answer",
                "query": user_query,
                "sources": []
            }

        # Generate response
        answer = self.generate_response(user_query, relevant_chunks)

        # Extract source info
        sources = [
            {
                "source": chunk.get("metadata", {}).get("source", "unknown"),
                "portfolio": chunk.get("metadata", {}).get("portfolio", ""),
                "security": chunk.get("metadata", {}).get("security", "")
            }
            for chunk in relevant_chunks
        ]

        return {
            "answer": answer,
            "query": user_query,
            "sources": sources
        }


# Singleton instance
_engine: Optional[RAGEngine] = None

def get_rag_engine() -> RAGEngine:
    """Get or create the RAG engine singleton."""
    global _engine
    if _engine is None:
        _engine = RAGEngine()
    return _engine

def initialize_rag():
    """Initialize the RAG engine with data."""
    from data_processor import process_all_data

    engine = get_rag_engine()
    chunks = process_all_data()
    engine.load_chunks(chunks)
    print("RAG engine initialized successfully")
    return engine


if __name__ == "__main__":
    # Test the RAG engine
    engine = initialize_rag()

    # Test queries
    test_queries = [
        "What portfolios do we have?",
        "Show me MSFT holdings",
        "What is the weather today?",
        "What trades were made for AA stock?",
    ]

    for q in test_queries:
        print(f"\nQuery: {q}")
        result = engine.query(q)
        print(f"Answer: {result['answer'][:200]}...")
