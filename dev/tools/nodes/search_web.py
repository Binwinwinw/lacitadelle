"""Recherche Web via DuckDuckGo Instant Answer API."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request


def search_web(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """Recherche sur le Web via DuckDuckGo Instant Answer API.

    Retourne une liste de résultats avec titre, URL et extrait.
    Lève une RuntimeError en cas d'erreur réseau ou de réponse invalide.
    """
    params = urllib.parse.urlencode(
        {
            "q": query,
            "format": "json",
            "no_html": 1,
            "skip_disambig": 1,
        }
    )
    url = f"https://api.duckduckgo.com/?{params}"

    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Recherche Web échouée : {exc}") from exc

    results: list[dict[str, str]] = []

    abstract = data.get("AbstractText", "")
    abstract_url = data.get("AbstractURL", "")
    abstract_source = data.get("AbstractSource", "")

    if abstract and abstract_url:
        results.append(
            {
                "title": abstract_source or "DuckDuckGo",
                "url": abstract_url,
                "snippet": abstract,
            }
        )

    for topic in data.get("RelatedTopics", []):
        if len(results) >= max_results:
            break
        if isinstance(topic, dict) and topic.get("Text"):
            results.append(
                {
                    "title": (topic.get("FirstURL", "") or topic.get("Text", ""))[:80],
                    "url": topic.get("FirstURL", ""),
                    "snippet": topic.get("Text", ""),
                }
            )

    return results[:max_results]
