"""Fail-closed Groq wrapper; never logs prompts or credentials."""
from core.config import secret

def available() -> bool:
    return bool(secret("GROQ_API_KEY"))

def chat(system: str, user: str, temperature: float = 0.2, max_tokens: int = 700) -> str | None:
    key=secret("GROQ_API_KEY")
    if not key: return None
    try:
        from groq import Groq
        client=Groq(api_key=key,timeout=20.0)
        response=client.chat.completions.create(model=secret("GROQ_MODEL","openai/gpt-oss-20b"),
            messages=[{"role":"system","content":system},{"role":"user","content":user[:6000]}],
            temperature=temperature,max_tokens=max_tokens)
        return response.choices[0].message.content
    except Exception: return None
