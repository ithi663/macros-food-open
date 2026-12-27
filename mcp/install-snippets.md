# macros.food MCP — 1-Click Install & Client Configuration Snippets

**Public Streamable HTTP Endpoint (8 Tools, Keyless):** `https://api.macros.food/mcp`
**Optional Private Diary Endpoint (6 Tools, OAuth 2.1 PKCE + RFC 9728):** `https://api.macros.food/me/mcp`
**Protected Resource Metadata:** `https://api.macros.food/.well-known/oauth-protected-resource/me/mcp`
**Protocol:** MCP `2025-06-18` (backward-compatible with `2025-03-26`, JSON-RPC 2.0 over Streamable HTTP)
**Public Authentication:** None required for public tier (`250 units/day`, `30 rpm`). Optional free `X-API-Key` header (`1,000 units/day`, `60 rpm`) from `https://macros.food/developers`.
**Private Diary Authentication:** OAuth 2.1 Authorization Code + PKCE (`S256`) with audience-bound short-lived Bearer tokens. Public `X-API-Key` credentials are never accepted on `/me/mcp` or `/v1/me/*`.

---

## 1. Cursor (1-Click Deeplink & Manual Config)

### Verified 1-Click Install Deeplink (Keyless Public Tier)

Config payload JSON:
```json
{"url":"https://api.macros.food/mcp"}
```

Base64-encoded payload:
```text
eyJ1cmwiOiJodHRwczovL2FwaS5tYWNyb3MuZm9vZC9tY3AifQ==
```

**Deeplink URL:**
```text
cursor://anysphere.cursor-deeplink/mcp/install?name=macros-food&config=eyJ1cmwiOiJodHRwczovL2FwaS5tYWNyb3MuZm9vZC9tY3AifQ==
```

**URL-safe Markdown link (strict parsers encoding `=`):**
```markdown
[Install macros.food in Cursor](cursor://anysphere.cursor-deeplink/mcp/install?name=macros-food&config=eyJ1cmwiOiJodHRwczovL2FwaS5tYWNyb3MuZm9vZC9tY3AifQ%3D%3D)
```

### Manual `~/.cursor/mcp.json` (or `.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "macros-food": {
      "url": "https://api.macros.food/mcp"
    }
  }
}
```

With optional free API key (public search tier) and optional OAuth 2.1 PKCE private diary server:
```json
{
  "mcpServers": {
    "macros-food": {
      "url": "https://api.macros.food/mcp",
      "headers": {
        "X-API-Key": "mf_live_your_api_key_here"
      }
    },
    "macros-food-diary": {
      "url": "https://api.macros.food/me/mcp"
    }
  }
}
```

---

## 2. Claude Code CLI

Keyless public tier:
```bash
claude mcp add --transport http macros-food https://api.macros.food/mcp
```

With optional free API key:
```bash
claude mcp add --transport http macros-food https://api.macros.food/mcp \
  --header "X-API-Key: mf_live_your_api_key_here"
```

Optional private diary (triggers RFC 9728 OAuth 2.1 PKCE discovery):
```bash
claude mcp add --transport http macros-food-diary https://api.macros.food/me/mcp
```

Verify installation:
```bash
claude mcp list
```

---

## 3. ChatGPT (Custom MCP Server)

1. Open **ChatGPT** on the web -> **Apps / Connectors (or Plugins)** -> **Add custom MCP server**.
2. Set **Name** to `macros.food`, **Server URL** to `https://api.macros.food/mcp`, and **Authentication** to **No authentication**.
3. Open a **new chat** and explicitly enable `macros.food` from the chat tools/connectors menu (`+` / `@macros.food`).

---

## 4. Claude Desktop

### Option A: Native Remote Connector (Recommended)
1. Open **Claude Desktop** -> **Settings** -> **Connectors** -> **Add custom connector**.
2. Set **Name** to `macros.food` and **Remote MCP server URL** to `https://api.macros.food/mcp` (8 public tools, no login required).
3. Optionally add a second connector `macros.food Private Diary` pointing to `https://api.macros.food/me/mcp` (prompts OAuth 2.1 PKCE consent via RFC 9728 discovery).

### Option B: `claude_desktop_config.json` (via `mcp-remote` stdio bridge)
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "macros-food": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "https://api.macros.food/mcp"
      ]
    }
  }
}
```

---

## 5. Windsurf

- macOS / Linux: `~/.codeium/windsurf/mcp_config.json`
- Windows: `%USERPROFILE%\.codeium\windsurf\mcp_config.json`

```json
{
  "mcpServers": {
    "macros-food": {
      "serverUrl": "https://api.macros.food/mcp"
    }
  }
}
```

---

## 6. VS Code (Copilot & Workspace MCP)

### Workspace `.vscode/mcp.json` (Keyless Public + Optional OAuth Private Diary)
```json
{
  "servers": {
    "macros-food": {
      "type": "http",
      "url": "https://api.macros.food/mcp"
    },
    "macros-food-diary": {
      "type": "http",
      "url": "https://api.macros.food/me/mcp"
    }
  }
}
```

---

## 7. Direct `curl` Smoke Test (JSON-RPC 2.0)

```bash
# 1. Public MCP handshake (keyless)
curl -fsS -X POST https://api.macros.food/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl","version":"1.0"}}}'

# 2. List all 8 public tools
curl -fsS -X POST https://api.macros.food/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'

# 3. Inspect RFC 9728 Protected Resource Metadata for optional private diary MCP (/me/mcp)
curl -fsS https://api.macros.food/.well-known/oauth-protected-resource/me/mcp | python3 -m json.tool
```
