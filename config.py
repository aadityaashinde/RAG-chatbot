import os
from dotenv import load_dotenv

# MUST BE FIRST - Load .env file
load_dotenv()

# Database
DATABASE_URL = os.getenv("DATABASE_URL")

# API Keys
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# App Settings
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# LLM Config
LLM_MODEL = "openai/gpt-4o-mini"
EMBEDDINGS_MODEL = "openai/text-embedding-3-small"

# OpenRouter Base URL
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Chunk Settings
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

# RAG Settings
TOP_K_RETRIEVAL = 5
CONFIDENCE_THRESHOLD = 0.5

# Validation
if not DATABASE_URL:
    raise ValueError("DATABASE_URL not set in .env")
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY not set in .env")
