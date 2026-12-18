"""Check that Zancode Actors are reachable through the official Apify MCP server.

1. Connects to https://mcp.apify.com with the three Actors pre-loaded as tools.
2. Lists the tools the server exposes.
3. Optionally (--call) runs the PDF tool once on a public paper (costs about $0.004).
4. Optionally (--search) asks the server's search tool for "pdf to text" and reports
   whether zancode Actors appear (discovery by agents).

Usage:
  export APIFY_TOKEN=...
  python check_apify_mcp.py --search --call
"""
import argparse
import asyncio
import json
import os

from contextlib import asynccontextmanager

from mcp import ClientSession

try:  # mcp < 2: headers are passed directly
    from mcp.client.streamable_http import streamablehttp_client as _legacy_client
except ImportError:  # mcp >= 2: pass a pre-configured HTTP client
    _legacy_client = None
    from mcp.client.streamable_http import streamable_http_client


@asynccontextmanager
async def connect(url, headers):
    if _legacy_client:
        async with _legacy_client(url, headers=headers) as (read, write, *_):
            yield read, write
    else:
        import httpx2
        async with httpx2.AsyncClient(headers=headers, timeout=httpx2.Timeout(300.0)) as http:
            async with streamable_http_client(url, http_client=http) as streams:
                yield streams[0], streams[1]

ACTORS = "zancode/pdf-to-text,zancode/image-to-text-ocr,zancode/audio-to-text"


def text_of(result):
    return "\n".join(getattr(c, "text", "") for c in result.content)


async def main(args):
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        raise SystemExit("Set APIFY_TOKEN in your environment.")
    url = f"https://mcp.apify.com/?actors={ACTORS}"
    async with connect(url, {"Authorization": f"Bearer {token}"}) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            names = [t.name for t in tools]
            print(f"{len(tools)} tools:", ", ".join(names))
            zancode_tools = [n for n in names if "zancode" in n or "pdf-to-text" in n or "ocr" in n or "audio-to-text" in n]
            print("Zancode tools:", zancode_tools)
            expected = {"zancode--pdf-to-text", "zancode--image-to-text-ocr", "zancode--audio-to-text"}
            missing = expected - set(names)
            if missing:
                raise SystemExit(f"FAIL: missing tools {sorted(missing)}")

            if args.call:
                pdf_tool = next((n for n in names if "pdf-to-text" in n), None)
                if not pdf_tool:
                    raise SystemExit("PDF tool not exposed.")
                res = await session.call_tool(pdf_tool, {"urls": ["https://arxiv.org/pdf/1706.03762"], "pages": "1"})
                out = text_of(res)
                is_error = getattr(res, "is_error", getattr(res, "isError", None))
                run_status = None
                for part in res.content:  # the first text part is the run summary JSON
                    try:
                        run_status = json.loads(getattr(part, "text", "")).get("status")
                        break
                    except (ValueError, AttributeError):
                        continue
                print(f"call {pdf_tool}: is_error={is_error}; run status: {run_status}")
                if is_error or run_status != "SUCCEEDED":
                    raise SystemExit("FAIL: PDF tool call did not succeed")
                print(out[:400])

    if args.search:
        # Default server configuration exposes the Store search tool agents use for discovery.
        async with connect("https://mcp.apify.com/", {"Authorization": f"Bearer {token}"}) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                names = [t.name for t in (await session.list_tools()).tools]
                search = next((n for n in names if "search" in n and "actor" in n), None)
                print("default tools:", ", ".join(names))
                if not search:
                    print("No Actor search tool exposed.")
                    return
                for q in ("pdf to text", "image to text ocr", "audio to text whisper", "zancode"):
                    res = await session.call_tool(search, {"keywords": q, "limit": 10})
                    if getattr(res, "is_error", getattr(res, "isError", False)):
                        print(f"search '{q}': ERROR {text_of(res)[:200]}")
                        continue
                    print(f"search '{q}': zancode {'FOUND' if 'zancode/' in text_of(res) else 'not found'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--search", action="store_true")
    p.add_argument("--call", action="store_true")
    asyncio.run(main(p.parse_args()))
