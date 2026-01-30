import dotenv
dotenv.load_dotenv()

import asyncio
from datetime import datetime
from typing import List, Annotated, TypedDict

# Langgraph and Langchain Imports
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_openai import AzureChatOpenAI
from langgraph.graph import StateGraph, END

# Checkpointing
import aiosqlite as aio
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

# MCP Related
from langchain_mcp_adapters.client import MultiServerMCPClient

# In Program Tools
from langgraph.prebuilt import ToolNode, tools_condition
from langchain.tools import tool

# Initialize AzureOpenAI
# We'll use the deployment_name defined in the previous cell
# The Endpoint and API key are read from environment variables
# Check the env.sample file for the required variable names
llm = AzureChatOpenAI(
    deployment_name="gpt-oss-120b",
    temperature=0,
    reasoning_effort="high",
    api_version="2025-04-01-preview"
)

class GraphState(TypedDict):
    """
    Represents the state of our graph.

    Attributes:
        messages: A list of messages in the conversation.
    """
    messages: Annotated[List[BaseMessage], lambda x, y: x + y]

mcp_connection = {
    "gitmcp_langgraph": {
      "transport": "http",
      "url": "https://gitmcp.io/langchain-ai/langgraph"
    },
    "swiper_demo": {
      "transport": "http", 
      "url": "http://localhost:8000/mcp"
    },
    "local_calculator": {
      "transport": "stdio",
      "command": "uv",
      "args": ["run", "mcp-stdio-server.py"],
    }
}

@tool
def divide(a: int, b: int) -> float:
    """Divide `a` and `b`.

    Args:
        a: First int
        b: Second int
    """
    return a / b

async def load_tools():
    client = MultiServerMCPClient(mcp_connection)
    tools = await client.get_tools()
    tools = tools + [divide]
    return tools


tools = asyncio.run(load_tools())
print(f"Loaded {len(tools)} tools from local and MCP servers.")


def llm_node(state: GraphState):
    """
    Node that calls the LLM with the current conversation messages.
    """
    llm_with_tools = llm.bind_tools(tools)
    messages = state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

# Build the graph
workflow = StateGraph(GraphState)

# Add the 'llm' node
workflow.add_node("llm", llm_node)
workflow.add_node("tools", ToolNode(tools))

# Set the entry point to the 'llm' node
workflow.set_entry_point("llm")
workflow.add_conditional_edges(
    "llm",
    tools_condition,
    {
        "tools": "tools",
        "__end__": END,
    },
)
workflow.add_edge("tools", "llm")


print("Graph compiled successfully!")

current_time = lambda: datetime.now().isoformat()

# Run while loop to interact with the graph
async def run_app():
    checkpointer = AsyncSqliteSaver(aio.connect("checkpoint.db"))
    app = workflow.compile(checkpointer=checkpointer)
    while True:
        user_input = input("User: ")
        initial_message = HumanMessage(content=user_input)
        result = await app.ainvoke({"messages": [initial_message]}, config={"configurable": {"thread_id": current_time}})
        print("Assistant:", result["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(run_app())