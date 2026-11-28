# Project notes for Claude Code

- Project: CAT2-061 Software Licence True-Up Exposure Optimizer (college MVP, synthetic data only).
- Owner is a beginner: keep code simple, commented, and explain changes in plain English.
- Run tests: `python -m pytest -q`. Run app: `streamlit run app.py`.
- Mock LLM mode is the default; never require an API key for tests or the demo.
- Exposure maths lives in `agents/exposure_modeler.py` and must stay deterministic (no LLM).
- MCP SDK is v2: use `from mcp.server.mcpserver import MCPServer` (FastMCP was renamed).
- Never commit `.env` or `.streamlit/secrets.toml`.
