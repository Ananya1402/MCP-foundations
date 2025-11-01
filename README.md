# MCP Foundations — Stock Tool Example

Lightweight example that demonstrates using an MCP (Modular Connector Protocol) server and a client that uses a hosted LLM to pick and call server tools for stock lookups and comparisons.

- Server: provides stock-related tools using Yahoo Finance (yfinance).
- Client: prompts a Gemini-style LLM to identify which server tool to call and with which arguments, then calls the server over stdio.

Files
- [mcp_server.py](mcp_server.py) — MCP server implementation exposing the tools: [`mcp_server.get_stock_price`](mcp_server.py) and [`mcp_server.compare_stocks`](mcp_server.py).
- [mcp_client.py](mcp_client.py) — Client that uses the LLM prompt builder [`mcp_client.fetch_tool_identifier_prompt`](mcp_client.py), the LLM call [`mcp_client.generate_response`](mcp_client.py), and the runtime entry [`mcp_client.main`](mcp_client.py).
- [.env](.env) — Environment file for 3rd-party API keys (GEMINI_API_KEY). Do not commit real secrets.
- [LICENSE](LICENSE) — Project license.
- [.gitignore](.gitignore) — Ignored files list.

Quickstart

1. Create (or verify) a virtualenv and install dependencies:
```bash
pip install yfinance python-dotenv google-genai mcp