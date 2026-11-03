# src/web_intel.py
"""
SPIDY Real-Time Web Intelligence Engine (Phase V3.9)

Provides fast, lightweight factual web search and instant information retrieval
without the overhead of launching heavy browser automation.
- DuckDuckGo Instant Answer API (definitions, people, places, concepts)
- Wikipedia REST Summary API (encyclopedic topics, science, history)
- Returns concise spoken summaries (1-2 sentences) + source citations for UI.
"""

import json
import re
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional


class WebIntelEngine:
    """Fast real-time web search and knowledge engine with zero third-party dependencies."""

    def __init__(self, timeout: float = 3.5):
        self.timeout = timeout
        self.headers = {"User-Agent": "SPIDY-Desktop-Assistant/3.0 (Windows NT 10.0; Win64; x64)"}

    def get_instant_answer(self, query: str) -> Dict[str, Any]:
        """
        Query DuckDuckGo and Wikipedia for fast, direct factual answers.
        Returns:
            - 'found': bool
            - 'summary': concise spoken summary
            - 'source': name of source (e.g. 'Wikipedia')
            - 'url': citation URL
            - 'full_text': complete extract text
        """
        clean_query = query.strip()
        if not clean_query:
            return {"found": False, "error": "Query cannot be empty."}

        # Clean search prefix words (e.g. "what is", "who was", "search for")
        search_term = re.sub(
            r"^(?:who is|who was|what is|what are|what was|tell me about|search web for|search for|look up|define)\s+",
            "",
            clean_query,
            flags=re.IGNORECASE,
        ).strip().rstrip("?.")

        if not search_term:
            search_term = clean_query

        # 1. Try DuckDuckGo Instant Answer API
        ddg_res = self._query_duckduckgo(search_term)
        if ddg_res and ddg_res.get("found"):
            return ddg_res

        # 2. Try Wikipedia REST Summary API
        wiki_res = self._query_wikipedia(search_term)
        if wiki_res and wiki_res.get("found"):
            return wiki_res

        # 3. Graceful fallback if neither has an exact abstract
        return {
            "found": False,
            "query": search_term,
            "summary": f"I couldn't find a direct instant summary for '{search_term}', Sir.",
            "source": "None",
            "url": None,
            "full_text": None,
        }

    def _query_duckduckgo(self, term: str) -> Optional[Dict[str, Any]]:
        """Fetch abstract from DuckDuckGo Instant Answer API."""
        try:
            params = {
                "q": term,
                "format": "json",
                "no_html": "1",
                "skip_disambig": "1",
            }
            url = f"https://api.duckduckgo.com/?{urllib.parse.urlencode(params)}"
            req = urllib.request.Request(url, headers=self.headers)
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))

                abstract = data.get("AbstractText", "").strip()
                source = data.get("AbstractSource", "DuckDuckGo").strip()
                source_url = data.get("AbstractURL", "")

                if abstract:
                    # Compose spoken summary (first 1-2 sentences, <= 220 chars)
                    speech = self._extract_spoken_sentences(abstract)
                    return {
                        "found": True,
                        "query": term,
                        "summary": speech,
                        "source": source,
                        "url": source_url,
                        "full_text": abstract,
                    }

                # Check RelatedTopics for a quick definition
                related = data.get("RelatedTopics", [])
                if related and isinstance(related, list):
                    first_topic = related[0]
                    if isinstance(first_topic, dict) and first_topic.get("Text"):
                        text = first_topic["Text"].strip()
                        speech = self._extract_spoken_sentences(text)
                        return {
                            "found": True,
                            "query": term,
                            "summary": speech,
                            "source": source,
                            "url": first_topic.get("FirstURL", source_url),
                            "full_text": text,
                        }
        except Exception:
            pass
        return None

    def _query_wikipedia(self, term: str) -> Optional[Dict[str, Any]]:
        """Fetch topic summary from Wikipedia REST API."""
        try:
            title = urllib.parse.quote(term.replace(" ", "_"))
            url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
            req = urllib.request.Request(url, headers=self.headers)
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                extract = data.get("extract", "").strip()
                page_url = data.get("content_urls", {}).get("desktop", {}).get("page", "")

                if extract and "may refer to:" not in extract.lower():
                    speech = self._extract_spoken_sentences(extract)
                    return {
                        "found": True,
                        "query": term,
                        "summary": speech,
                        "source": "Wikipedia",
                        "url": page_url,
                        "full_text": extract,
                    }
        except Exception:
            pass
        return None

    def _extract_spoken_sentences(self, text: str, max_sentences: int = 2, max_chars: int = 260) -> str:
        """Extract first 1-2 clean sentences suitable for natural spoken output."""
        cleaned = re.sub(r"\[\d+\]", "", text)  # Strip [1] citations
        cleaned = re.sub(r"\s+", " ", cleaned).strip()

        sentences = re.split(r"(?<=[.!?])\s+", cleaned)
        selected = " ".join(sentences[:max_sentences])
        if len(selected) > max_chars:
            selected = selected[:max_chars - 3].rstrip() + "..."
        return selected


# Global singleton instance
_GLOBAL_WEB_INTEL = WebIntelEngine()


def get_web_intel() -> WebIntelEngine:
    """Access the global WebIntelEngine instance."""
    return _GLOBAL_WEB_INTEL

