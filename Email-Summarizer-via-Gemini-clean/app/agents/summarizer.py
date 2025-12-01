def summarize_text(text: str):
    # temporary summary until LLM is added
    lines = text.strip().split("\n")
    preview = " ".join(lines)[:180]  # first 180 chars
    return {"summary": preview}
