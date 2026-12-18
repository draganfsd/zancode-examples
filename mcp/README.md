# Zancode Actors as MCP tools

The official [Apify MCP server](https://docs.apify.com/platform/integrations/mcp) exposes Apify Store Actors as tools for MCP clients. No extra server is needed.

**Hosted endpoint (streamable HTTP):**

```
https://mcp.apify.com/?actors=zancode/pdf-to-text,zancode/image-to-text-ocr,zancode/audio-to-text
```

Header: `Authorization: Bearer <APIFY_TOKEN>`. Tools exposed (checked 2026-12-18): `zancode--pdf-to-text`, `zancode--image-to-text-ocr`, `zancode--audio-to-text`, plus `get-actor-run`, `get-dataset-items`, `get-key-value-store-record`, `abort-actor-run`.

## Client configuration

Keep the token in the `APIFY_TOKEN` environment variable and let the client expand it at start-up, so it never appears in a command line or a committed file.

**Claude Code**: project `.mcp.json` (Claude Code expands `${VAR}`):

```json
{
  "mcpServers": {
    "zancode": {
      "type": "http",
      "url": "https://mcp.apify.com/?actors=zancode/pdf-to-text,zancode/image-to-text-ocr,zancode/audio-to-text",
      "headers": { "Authorization": "Bearer ${APIFY_TOKEN}" }
    }
  }
}
```

**VS Code**: `.vscode/mcp.json`:

```json
{
  "servers": {
    "zancode": {
      "type": "http",
      "url": "https://mcp.apify.com/?actors=zancode/pdf-to-text,zancode/image-to-text-ocr,zancode/audio-to-text",
      "headers": { "Authorization": "Bearer ${env:APIFY_TOKEN}" }
    }
  }
}
```

**Cursor**: `~/.cursor/mcp.json` uses the same shape as the Claude Code example with `"Bearer ${env:APIFY_TOKEN}"`.

**Local stdio**: the Apify docs describe `npx -y @apify/actors-mcp-server --actors zancode/pdf-to-text,zancode/image-to-text-ocr,zancode/audio-to-text` with `APIFY_TOKEN` in the environment.

Tested on 2026-12-18: the hosted endpoint with the Python MCP SDK (`check_apify_mcp.py`). The client config files and the local stdio command were not tested.

## Check script

```sh
pip install "mcp>=1.10"
python check_apify_mcp.py          # list tools
python check_apify_mcp.py --call   # also run the PDF tool once (about $0.004)
python check_apify_mcp.py --search # does the Store search tool find the Actors?
```

Notes:
- Calling an Actor tool starts a normal Actor run, billed at the Actor's price on the caller's Apify account. Listing tools and searching the Store do not run the Actors.
- Without `?actors=`, the default server exposes `search-actors` and `call-actor`, so agents can discover Actors themselves. Store search returns Actors only after Apify finishes the Store listing review; on 2026-12-18 the three Actors were published with status *Listing pending* and did not yet appear in `search-actors`.
