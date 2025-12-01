# app/tools/llm_tool.py
"""
Gemini LLM wrapper with two import fallbacks.

Usage:
    from app.tools.llm_tool import call_llm
    text = call_llm("Summarize this email: ...")

Notes:
- Put your key in .env as GEMINI_API_KEY=YOUR_KEY
- If you installed google-genai (new SDK), pip install google-genai
- If you installed google-generativeai (older variant), pip install google-generativeai
"""

from dotenv import load_dotenv
import os
import json
from typing import Optional

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is not set. Add it to your .env or environment variables.")

# Recommended model choices. Use the smallest that meets your quality/latency needs.
# You can change MODEL_NAME below.
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")  # or "gemini-1.5-pro" if you have access

# Try import patterns in order. Keep references to whatever works.
_client = None
_client_type = None

# Try modern google-genai (import style: from google import genai)
try:
    from google import genai  # type: ignore
    # create a lightweight client. The Client reads GEMINI_API_KEY automatically if set,
    # but we pass the key explicitly for clarity.
    try:
        _client = genai.Client(api_key=API_KEY)
    except TypeError:
        # older versions may accept no args and read env var; set it anyway
        os.environ["GEMINI_API_KEY"] = API_KEY
        _client = genai.Client()
    _client_type = "genai_client"
except Exception:
    _client = None
    _client_type = None

# Fallback: google.generativeai namespace (common alternative)
if _client is None:
    try:
        import google.generativeai as generativeai  # type: ignore
        # configure with API key
        try:
            generativeai.configure(api_key=API_KEY)
        except Exception:
            # some versions expect environment variable instead
            os.environ["GEMINI_API_KEY"] = API_KEY
            generativeai.configure(api_key=API_KEY)
        _client = generativeai
        _client_type = "generativeai"
    except Exception:
        _client = None
        _client_type = None

if _client is None:
    raise RuntimeError(
        "No Gemini SDK found. Install one of the following in your venv:\n"
        "  pip install google-genai          # recommended (import: from google import genai)\n"
        "OR\n"
        "  pip install google-generativeai  # alternative (import: import google.generativeai)\n"
    )

def _call_genai_client(prompt: str, max_tokens: int = 512, temperature: float = 0.0) -> str:
    """
    Uses the genai.Client() interface (from `from google import genai`).
    """
    # docs show client.models.generate_content with model and contents
    resp = _client.models.generate_content(model=MODEL_NAME, contents=prompt,
                                           temperature=temperature, max_output_tokens=max_tokens)
    # response object typically has .text
    text = getattr(resp, "text", None)
    if text is None:
        # Some variants return a dict-like object
        try:
            return json.dumps(resp)
        except Exception:
            return str(resp)
    return text

def _call_generativeai_module(prompt: str, max_tokens: int = 512, temperature: float = 0.0) -> str:
    """
    Uses the google.generativeai style (configured via generativeai.configure()).
    This code tries to use GenerativeModel if available, otherwise falls back to
    module-level generation helpers.
    """
    gen = _client  # this is the module alias generativeai
    # Try GenerativeModel interface
    try:
        model = gen.GenerativeModel(MODEL_NAME)
        resp = model.generate_content(prompt, generation_config={"max_output_tokens": max_tokens, "temperature": temperature})
        # Newer SDKs return object with .text
        text = getattr(resp, "text", None)
        if text:
            return text
        # older patterns may include .result or be dict-like
        return str(resp)
    except Exception:
        # Fallback to module-level function if present
        try:
            resp = gen.generate_text(model=MODEL_NAME, prompt=prompt, max_output_tokens=max_tokens, temperature=temperature)
            text = getattr(resp, "text", None) or getattr(resp, "result", None)
            if text:
                return text
            return str(resp)
        except Exception:
            # Last-resort: attempt client.models.generate_content if available (some SDK variants)
            try:
                resp = gen.models.generate_content(model=MODEL_NAME, contents=prompt)
                return getattr(resp, "text", str(resp))
            except Exception as e:
                raise RuntimeError("Unable to call Gemini generation. Underlying error: " + str(e))

def call_llm(prompt: str, max_tokens: int = 512, temperature: float = 0.0) -> str:
    """
    Unified function to call Gemini and return plain text.
    """
    if _client_type == "genai_client":
        return _call_genai_client(prompt, max_tokens=max_tokens, temperature=temperature)
    elif _client_type == "generativeai":
        return _call_generativeai_module(prompt, max_tokens=max_tokens, temperature=temperature)
    else:
        raise RuntimeError("LLM client not initialized properly.")
