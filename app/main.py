from fastapi import FastAPI
from app.agents.fetcher import fetch_from_folder, fetch_unread_from_gmail
from app.agents.summarizer import summarize_text

from dotenv import load_dotenv
load_dotenv()

app = FastAPI()

@app.get("/run-digest")
def run_digest():
    emails = fetch_unread_from_gmail(limit=50)
    digest = [summarize_text(m["body"]) for m in emails]
    return {
        "count": len(digest),
        "digest": digest
    }

@app.get("/health")
def health():
    return {"status": "ok"}
