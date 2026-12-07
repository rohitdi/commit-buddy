"""Optional LLM integration for commit-buddy."""

import json
import os
from pathlib import Path
import urllib.error
import urllib.request

MAX_DIFF_CHARS = 8000
DEFAULT_MODEL = "gemini-2.0-flash"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"


def load_dotenv(env_path: Path) -> None:
    """Minimal stdlib .env loader; never overwrites existing os.environ keys."""
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def suggest_with_llm(
    diff_text: str,
    cwd: Path | None = None,
    opener=urllib.request.urlopen,
    provider: str = "gemini",
) -> list[str]:
    """Request three conventional commit messages from the selected provider."""
    base = cwd or Path.cwd()
    load_dotenv(base / ".env")
    if provider not in ("gemini", "openai"):
        raise RuntimeError("Unsupported LLM provider.")
    key_name = "GEMINI_API_KEY" if provider == "gemini" else "OPENAI_API_KEY"
    api_key = os.environ.get(key_name, "").strip()
    if not api_key:
        raise RuntimeError(f"{key_name} is not set.")

    truncated = diff_text[:MAX_DIFF_CHARS]
    prompt = (
        "Suggest exactly 3 concise conventional commit messages (under 72 chars each, "
        "format `type(scope): subject` or `type: subject`) for the following staged git diff. "
        "Return ONLY a JSON array of 3 strings.\n\n"
        f"{truncated}"
    )

    if provider == "gemini":
        model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        data = {"contents": [{"parts": [{"text": prompt}]}]}
        auth = {"x-goog-api-key": api_key}
    else:
        model = os.environ.get("OPENAI_MODEL", DEFAULT_OPENAI_MODEL).strip() or DEFAULT_OPENAI_MODEL
        base_url = os.environ.get("OPENAI_BASE_URL", DEFAULT_OPENAI_BASE_URL).strip().rstrip("/") or DEFAULT_OPENAI_BASE_URL
        url = f"{base_url}/chat/completions"
        data = {"model": model, "messages": [{"role": "user", "content": prompt}]}
        auth = {"Authorization": f"Bearer {api_key}"}
    payload = json.dumps(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            **auth,
        },
    )

    try:
        with opener(req, timeout=15) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError(f"LLM request failed: {type(exc).__name__}") from exc

    try:
        if provider == "gemini":
            raw_text = body["candidates"][0]["content"]["parts"][0]["text"].strip()
        else:
            raw_text = body["choices"][0]["message"]["content"].strip()
        if raw_text.startswith("```"):
            raw_text = raw_text.strip("`").lstrip("json").strip()
        suggestions = json.loads(raw_text)
        if not isinstance(suggestions, list) or len(suggestions) < 3:
            raise ValueError("Expected JSON list of 3 commit messages.")
        return [str(s).strip()[:72] for s in suggestions[:3]]
    except (AttributeError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise RuntimeError("Could not parse LLM commit suggestions.") from exc
