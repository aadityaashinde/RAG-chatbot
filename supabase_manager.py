"""
Supabase Vector Store Manager - Handles vector storage and retrieval
"""
import os
from typing import List, Dict, Optional
from supabase import create_client, Client
import json

class SupabaseVectorStore:
    def __init__(self, url: str = None, key: str = None):
        self.url = url or os.getenv("SUPABASE_URL")
        self.key = key or os.getenv("SUPABASE_KEY")

        if not self.url or not self.key:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set")

        self.client: Client = create_client(self.url, self.key)
        self.table_name = "documents"

    def create_table_if_not_exists(self):
        """
        Create the documents table with vector support.
        Note: This SQL should be run in Supabase SQL Editor first.
        """
        sql = """
        -- Enable pgvector extension
        CREATE EXTENSION IF NOT EXISTS vector;

        -- Create documents table
        CREATE TABLE IF NOT EXISTS documents (
            id BIGSERIAL PRIMARY KEY,
            content TEXT NOT NULL,
            metadata JSONB,
            embedding vector(1536),
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        );

        -- Create index for similarity search
        CREATE INDEX IF NOT EXISTS documents_embedding_idx
        ON documents USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100);

        -- Create function for similarity search
        CREATE OR REPLACE FUNCTION match_documents (
            query_embedding vector(1536),
            match_threshold FLOAT,
            match_count INT
        )
        RETURNS TABLE (
            id BIGINT,
            content TEXT,
            metadata JSONB,
            similarity FLOAT
        )
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RETURN QUERY
            SELECT
                documents.id,
                documents.content,
                documents.metadata,
                1 - (documents.embedding <=> query_embedding) AS similarity
            FROM documents
            WHERE 1 - (documents.embedding <=> query_embedding) > match_threshold
            ORDER BY documents.embedding <=> query_embedding
            LIMIT match_count;
        END;
        $$;
        """
        print("Please run the following SQL in Supabase SQL Editor:")
        print(sql)
        return sql

    def insert_document(self, content: str, embedding: List[float], metadata: Dict = None):
        """Insert a single document with its embedding."""
        data = {
            "content": content,
            "embedding": embedding,
            "metadata": metadata or {}
        }
        result = self.client.table(self.table_name).insert(data).execute()
        return result

    def insert_documents_batch(self, documents: List[Dict]):
        """Insert multiple documents in batch."""
        result = self.client.table(self.table_name).insert(documents).execute()
        return result

    def search_similar(self, query_embedding: List[float], match_count: int = 5, threshold: float = 0.5) -> List[Dict]:
        """Search for similar documents using the match_documents function."""
        result = self.client.rpc(
            "match_documents",
            {
                "query_embedding": query_embedding,
                "match_threshold": threshold,
                "match_count": match_count
            }
        ).execute()
        return result.data if result.data else []

    def clear_documents(self):
        """Clear all documents from the table."""
        result = self.client.table(self.table_name).delete().neq("id", 0).execute()
        return result

    def get_document_count(self) -> int:
        """Get the count of documents in the table."""
        result = self.client.table(self.table_name).select("id", count="exact").execute()
        return result.count if result.count else 0


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    store = SupabaseVectorStore()
    print(f"Connected to Supabase")
    print(f"\nRun this SQL in Supabase SQL Editor to set up the table:")
    store.create_table_if_not_exists()
