import json
import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

OPENALEX_BASE = "https://api.openalex.org"
MAILTO = os.environ.get("OPENALEX_MAILTO")

mcp = FastMCP("openalex-research", dependencies=["requests"])


def _openalex_id(entity_id: str) -> str:
    """Normalize an OpenAlex ID to short form (e.g. W2741809807)."""
    if entity_id.startswith("https://openalex.org/"):
        return entity_id.rsplit("/", 1)[-1]
    return entity_id


def _openalex_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    query = {"mailto": MAILTO, **(params or {})}
    url = f"{OPENALEX_BASE}/{path.lstrip('/')}"
    response = requests.get(url, params=query, timeout=30)
    response.raise_for_status()
    return response.json()


def _reconstruct_abstract(inverted_index: dict[str, list[int]] | None) -> str | None:
    if not inverted_index:
        return None
    positions: list[tuple[int, str]] = []
    for word, indices in inverted_index.items():
        for index in indices:
            positions.append((index, word))
    positions.sort()
    return " ".join(word for _, word in positions)


def _extract_author_names(authorships: list[dict[str, Any]]) -> list[str]:
    names: list[str] = []
    for authorship in authorships:
        author = authorship.get("author") or {}
        name = author.get("display_name")
        if name:
            names.append(name)
    return names


def _format_paper_summary(work: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": _openalex_id(work["id"]),
        "title": work.get("title") or work.get("display_name"),
        "year": work.get("publication_year"),
        "citations": work.get("cited_by_count", 0),
        "authors": _extract_author_names(work.get("authorships", [])),
    }


@mcp.tool()
def search_papers(query: str, limit: int = 10) -> str:
    """Search scholarly papers by title, abstract, or full text.

    Args:
        query: Search terms (e.g. "transformer architecture").
        limit: Maximum number of results to return (default 10).
    """
    limit = max(1, min(limit, 25))
    data = _openalex_get("works", {"search": query, "per-page": limit})
    results = [_format_paper_summary(work) for work in data.get("results", [])]
    return json.dumps(results, indent=2)


@mcp.tool()
def paper_details(openalex_id: str) -> str:
    """Get full details for a paper by its OpenAlex ID.

    Args:
        openalex_id: Short OpenAlex work ID (e.g. "W2741809807").
    """
    work = _openalex_get(f"works/{_openalex_id(openalex_id)}")
    details = {
        "id": _openalex_id(work["id"]),
        "title": work.get("title") or work.get("display_name"),
        "abstract": _reconstruct_abstract(work.get("abstract_inverted_index")),
        "authors": _extract_author_names(work.get("authorships", [])),
        "publication_year": work.get("publication_year"),
        "cited_by_count": work.get("cited_by_count", 0),
        "doi": work.get("doi"),
        "type": work.get("type"),
    }
    return json.dumps(details, indent=2)


@mcp.tool()
def search_authors(name: str) -> str:
    """Search for researchers by name.

    Args:
        name: Author name to search for (e.g. "Yann LeCun").
    """
    data = _openalex_get("authors", {"search": name, "per-page": 10})
    results = [
        {
            "id": _openalex_id(author["id"]),
            "name": author.get("display_name"),
            "works_count": author.get("works_count", 0),
            "cited_by_count": author.get("cited_by_count", 0),
            "institution": (
                (author.get("last_known_institutions") or [{}])[0].get("display_name")
            ),
        }
        for author in data.get("results", [])
    ]
    return json.dumps(results, indent=2)


@mcp.tool()
def author_papers(author_id: str) -> str:
    """List papers by a specific author.

    Args:
        author_id: Short OpenAlex author ID (e.g. "A5023888391").
    """
    short_id = _openalex_id(author_id)
    data = _openalex_get(
        "works",
        {
            "filter": f"authorships.author.id:{short_id}",
            "sort": "cited_by_count:desc",
            "per-page": 25,
        },
    )
    results = [_format_paper_summary(work) for work in data.get("results", [])]
    return json.dumps(results, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
