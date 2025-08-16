
import os
from dotenv import load_dotenv

def load_api_key() -> str:
    """
    Load OPENAI_API_KEY from (in order):
    1) Environment variables
    2) .env file in project root
    3) Streamlit secrets (read at app runtime, not here)
    """
    # Try env first
    key = os.getenv("OPENAI_API_KEY")
    if key:
        return key
    # Load from .env if present
    load_dotenv()
    key = os.getenv("OPENAI_API_KEY")
    return key or ""
