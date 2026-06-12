# OpenAlex Research MCP Server

A [Model Context Protocol](https://modelcontextprotocol.io/) server that lets AI assistants search and explore scholarly literature via the [OpenAlex](https://openalex.org/) API.

## Tools

| Tool | Description |
|------|-------------|
| `search_papers` | Search papers by title, abstract, or full text. Returns title, year, citation count, and authors. |
| `paper_details` | Get full details for a paper by its OpenAlex ID, including abstract and DOI. |
| `search_authors` | Find researchers by name, with publication and citation counts. |
| `author_papers` | List an author's papers, sorted by citation count. |

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)

## Setup

```bash
cd mcp-server
uv sync
```

OpenAlex asks for a `mailto` parameter on API requests so they can contact you about heavy usage. Create a `.env` file in the repo root (one level above this folder):

```
OPENALEX_MAILTO=you@example.com
```

The server loads this automatically at startup via `python-dotenv`.

## Run inspector locally

```bash
cd server
uv run mpc dev main.py
```

The server uses stdio transport, so it is meant to be launched by an MCP client (Cursor, Claude Desktop, etc.) rather than run on its own.

## Cursor configuration

Add this to `.cursor/mcp.json` in your project (adjust the path to match your machine):

```json
{
  "mcpServers": {
    "openalex-research": {
      "command": "uv",
      "args": [
        "--directory",
        "/path/to/mcp-server/server",
        "run",
        "main.py"
      ]
    }
  }
}
```

Restart Cursor after saving or reload window. The four tools should appear when the agent needs to look up research papers or authors.

## Example workflow

1. `search_papers` with a query like `"attention is all you need"` to find candidate papers.
2. `paper_details` with an OpenAlex work ID (e.g. `W2963403868`) for the abstract and metadata.
3. `search_authors` to find a researcher by name.
4. `author_papers` with an author ID to list their most-cited work.

## Project layout

```
server/
├── main.py           # MCP server and tool definitions
├── pyproject.toml
└── uv.lock
```
