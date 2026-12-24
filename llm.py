"""Online (cloud), offline (Ollama) and hybrid model calls."""
import os
from datetime import date

import requests


def _fetch_live_web(query):
    """Return Tavily search results as text, or "" if search fails."""
    tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not tavily_key or not query:
        print("Web search skipped: missing TAVILY_API_KEY or query")
        return ""
    try:
        res = requests.post(
            "https://api.tavily.com/search",
            headers={"Authorization": f"Bearer {tavily_key}"},
            json={"query": query, "search_depth": "basic", "max_results": 5},
            timeout=8,
        )
        res.raise_for_status()
        results = res.json().get("results", [])
        return "\n".join(
            f"- {r.get('title', '')}: {r.get('content', '')} ({r.get('url', '')})"
            for r in results
        )
    except Exception as e:
        print(f"Web search failed: {e}")
        return ""


def online(messages, web=True):
    key = os.getenv("API_KEY")
    if not key:
        raise RuntimeError("API_KEY is empty in .env")

    user_query = next(
        (m.get("content", "") for m in reversed(messages) if m.get("role") == "user"),
        "",
    )
    web_context = _fetch_live_web(user_query) if web else ""

    system = f"Today's date is {date.today():%d %B %Y}. "
    if web_context:
        system += (
            "Use the web search results below. They come from the web, not from the user's documents. If they conflict with what you "
            f"remember, trust the search results.\n\n{web_context}"
        )
    elif web:
        system += (
            "Live search is unavailable. For facts that may have changed, "
            "say your information may be outdated."
        )

    r = requests.post(
        os.getenv("API_URL"),
        timeout=(4, 60),
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": os.getenv("ONLINE_MODEL"),
            "messages": [{"role": "system", "content": system}, *messages],
        },
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def offline(messages):
    r = requests.post(
        os.getenv("OLLAMA_URL"),
        timeout=(3, 300),
        json={
            "model": os.getenv("OLLAMA_MODEL"),
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0},
        },
    )
    r.raise_for_status()
    return r.json()["message"]["content"]
