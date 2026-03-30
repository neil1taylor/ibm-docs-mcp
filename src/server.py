"""MCP server for GitHub Enterprise (github.ibm.com) content access."""

import base64
import os

import httpx
from mcp.server.fastmcp import FastMCP

GHE_BASE_URL = os.environ.get("GHE_BASE_URL", "https://github.ibm.com/api/v3")
GHE_TOKEN = os.environ.get("GHE_TOKEN", "")

mcp = FastMCP("ibm-docs")


def _headers() -> dict[str, str]:
    return {
        "Authorization": f"token {GHE_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
    }


def _raw_headers() -> dict[str, str]:
    return {
        "Authorization": f"token {GHE_TOKEN}",
        "Accept": "application/vnd.github.v3.raw",
    }


@mcp.tool()
async def fetch_file(
    owner: str,
    repo: str,
    path: str,
    ref: str = "main",
) -> str:
    """Fetch a file's content from a GitHub Enterprise repository.

    Args:
        owner: Repository owner (org or user), e.g. "cloud-docs-solutions"
        repo: Repository name, e.g. "classic-to-vpc"
        path: File path within the repo, e.g. "discovery-storage.md"
        ref: Branch, tag, or commit SHA. Defaults to "main".
    """
    url = f"{GHE_BASE_URL}/repos/{owner}/{repo}/contents/{path}"
    async with httpx.AsyncClient(timeout=30, verify=False) as client:
        resp = await client.get(url, headers=_raw_headers(), params={"ref": ref})
        if resp.status_code == 404:
            return f"File not found: {owner}/{repo}/{path} (ref={ref})"
        resp.raise_for_status()
        return resp.text


@mcp.tool()
async def list_directory(
    owner: str,
    repo: str,
    path: str = "",
    ref: str = "main",
) -> str:
    """List files and directories at a path in a GitHub Enterprise repository.

    Args:
        owner: Repository owner (org or user)
        repo: Repository name
        path: Directory path within the repo. Empty string for root.
        ref: Branch, tag, or commit SHA. Defaults to "main".
    """
    url = f"{GHE_BASE_URL}/repos/{owner}/{repo}/contents/{path}"
    async with httpx.AsyncClient(timeout=30, verify=False) as client:
        resp = await client.get(url, headers=_headers(), params={"ref": ref})
        if resp.status_code == 404:
            return f"Path not found: {owner}/{repo}/{path} (ref={ref})"
        resp.raise_for_status()
        items = resp.json()
        if isinstance(items, dict):
            return f"{items['name']} ({items['type']}, {items.get('size', 0)} bytes)"
        lines = []
        for item in sorted(items, key=lambda x: (x["type"] != "dir", x["name"])):
            prefix = "dir " if item["type"] == "dir" else "file"
            lines.append(f"  {prefix}  {item['name']}")
        return f"{owner}/{repo}/{path or '/'} (ref={ref}):\n" + "\n".join(lines)


@mcp.tool()
async def search_code(
    org: str,
    query: str,
    repo: str | None = None,
    extension: str | None = None,
    per_page: int = 10,
) -> str:
    """Search code in GitHub Enterprise repositories.

    Args:
        org: Organization to search within, e.g. "cloud-docs-solutions"
        query: Search query string
        repo: Optional specific repo to scope the search to
        extension: Optional file extension filter, e.g. "md", "py"
        per_page: Number of results to return (max 30, default 10)
    """
    q_parts = [query, f"org:{org}"]
    if repo:
        q_parts = [query, f"repo:{org}/{repo}"]
    if extension:
        q_parts.append(f"extension:{extension}")

    q = " ".join(q_parts)
    url = f"{GHE_BASE_URL}/search/code"
    per_page = min(per_page, 30)

    async with httpx.AsyncClient(timeout=30, verify=False) as client:
        resp = await client.get(
            url, headers=_headers(), params={"q": q, "per_page": per_page}
        )
        resp.raise_for_status()
        data = resp.json()

    total = data.get("total_count", 0)
    items = data.get("items", [])
    if not items:
        return f"No results for: {q}"

    lines = [f"Found {total} results (showing {len(items)}):"]
    for item in items:
        repo_name = item["repository"]["full_name"]
        lines.append(f"  {repo_name}/{item['path']}")
        for match in item.get("text_matches", []):
            fragment = match.get("fragment", "").strip().replace("\n", " ")[:120]
            if fragment:
                lines.append(f"    ...{fragment}...")

    return "\n".join(lines)


@mcp.tool()
async def search_repos(
    org: str,
    query: str,
    per_page: int = 10,
) -> str:
    """Search for repositories in a GitHub Enterprise organization.

    Args:
        org: Organization to search within
        query: Search query string
        per_page: Number of results to return (max 30, default 10)
    """
    q = f"{query} org:{org}"
    url = f"{GHE_BASE_URL}/search/repositories"
    per_page = min(per_page, 30)

    async with httpx.AsyncClient(timeout=30, verify=False) as client:
        resp = await client.get(
            url, headers=_headers(), params={"q": q, "per_page": per_page}
        )
        resp.raise_for_status()
        data = resp.json()

    total = data.get("total_count", 0)
    items = data.get("items", [])
    if not items:
        return f"No repositories found for: {q}"

    lines = [f"Found {total} repositories (showing {len(items)}):"]
    for item in items:
        desc = item.get("description") or ""
        if len(desc) > 100:
            desc = desc[:100] + "..."
        lines.append(f"  {item['full_name']} - {desc}")

    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
