# Langgraph MCP

This repository contains an example of using Langgraph with the MCP (Multi-Component Processing) framework to create a simple HTTP server that provides weather information for a given location.

## To run all the code
1. Clone the repository.
2. Use `uv sync` to install all dependencies.
3. Run the MCP HTTP server with the command:
    ```bash
    uv run mcp-http-server.py
    ```
4. You can then run the agent on another terminal with:
    ```bash
    uv run main.py
    ```

## Files
- `mcp-http-server.py`: This file sets up an MCP HTTP server with a tool to get weather information for a specified location.
- `mcp-stdio-server.py`: This file sets up an MCP server that interacts via standard input/output.
- `main.py`: This file contains the main agent to interact with the MCP server (stdio and http).