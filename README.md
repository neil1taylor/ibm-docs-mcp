# ibm-docs-mcp

MCP server for accessing content on IBM GitHub Enterprise (github.ibm.com) from Claude Code. Authenticates using a Personal Access Token (PAT) to fetch files, list directories, and search code/repos behind SSO.

## Tools

| Tool | Description |
|------|-------------|
| `fetch_file` | Fetch raw file content by owner/repo/path/ref |
| `list_directory` | List files and directories at a repo path |
| `search_code` | Search code across an org or specific repo |
| `search_repos` | Find repositories in an organization |

## Setup

### 1. Generate a PAT

Go to **github.ibm.com** → Settings → Developer settings → Personal access tokens → Generate new token with `repo` scope.

### 2. Set the environment variable

```bash
echo 'export GHE_TOKEN="your-token-here"' >> ~/.zshrc && source ~/.zshrc
```

### 3. Register the MCP server (already done if cloned from existing setup)

```bash
claude mcp add --transport stdio ibm-docs \
  --env GHE_TOKEN='${GHE_TOKEN}' \
  -- /opt/homebrew/bin/uv --directory /Users/neiltaylor/Projects/ibm-docs-mcp run python -m src.server
```

### 4. Restart Claude Code

Exit and relaunch so the server picks up the token.

### 5. Verify

```bash
claude mcp list
```

You should see `ibm-docs: ✓ Connected`.

## Usage examples

Once connected, ask Claude things like:

- "Fetch `cloud-docs-solutions/classic-to-vpc/discovery-storage.md` from the `source` branch"
- "Search for CIDR overlap docs in the cloud-docs-solutions org"
- "List files in the classic-to-vpc repo root"

## Configuration

| Environment variable | Default | Description |
|---------------------|---------|-------------|
| `GHE_TOKEN` | *(required)* | GitHub Enterprise personal access token |
| `GHE_BASE_URL` | `https://github.ibm.com/api/v3` | GitHub Enterprise API base URL |

## Dependencies

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (package manager)
- `mcp[cli]` — MCP SDK
- `httpx` — async HTTP client
