"""
Working version - conditional edge WITHOUT store parameter.
This demonstrates the workaround.
"""

from typing import Literal
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage


def simple_node(state: MessagesState, config: RunnableConfig, store: BaseStore):
    """Regular node that can access store - works fine"""
    user_id = config.get("configurable", {}).get("user_id", "default")
    namespace = ("test", user_id)

    # This works fine - nodes CAN access store
    store.put(namespace, "test_key", {"message": "Node accessed store successfully"})

    return {"messages": [HumanMessage(content="Node executed")]}


def route_without_store(
    state: MessagesState,
    config: RunnableConfig
    # NO store parameter here - this is the workaround
) -> Literal["simple_node", END]:
    """
    Conditional edge WITHOUT store parameter.
    This WORKS in deployment but loses ability to access store.
    """
    messages = state.get("messages", [])

    # Can't access store for routing decisions anymore
    # This is the limitation of the workaround

    # Route based on messages only
    if len(messages) > 1:
        return END
    return "simple_node"


# Build the working graph
builder = StateGraph(MessagesState)
builder.add_node("simple_node", simple_node)
builder.add_edge(START, "simple_node")
builder.add_conditional_edges("simple_node", route_without_store)

# Compile with store
graph = builder.compile(
    checkpointer=MemorySaver(),
    store=InMemoryStore()
)
