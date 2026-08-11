import json

import requests
from langchain_core.tools import tool

from newagent.config import settings


@tool
def google_search(query: str, num_results: int = 5) -> str:
    """Search Google for current information using SerpAPI.

    Use this when you need up-to-date web results, news, facts, or links.
    """
    if not settings.serpapi_api_key:
        return "Error: SERPAPI_API_KEY is not configured in the environment."

    num_results = max(1, min(num_results, 10))
    response = requests.get(
        "https://serpapi.com/search",
        params={
            "engine": "google",
            "q": query,
            "api_key": settings.serpapi_api_key,
            "num": num_results,
        },
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()

    results = []
    for item in data.get("organic_results", [])[:num_results]:
        results.append(
            {
                "title": item.get("title"),
                "link": item.get("link"),
                "snippet": item.get("snippet"),
            }
        )

    if not results:
        return f"No results found for query: {query}"

    return json.dumps(results, indent=2)


def get_search_tools():
    return [google_search]
