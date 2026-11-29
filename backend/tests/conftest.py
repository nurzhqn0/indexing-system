"""Test isolation: never read the real .env (API keys) during tests."""
import os

os.environ["INDEXING_NO_DOTENV"] = "1"
os.environ.pop("GEMINI_API_KEY", None)  # also drop any key exported by the shell profile
