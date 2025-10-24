"""
Minimal test case demonstrating conditional edge store bug.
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


def route_with_store(
    state: MessagesState,
    config: RunnableConfig,
    store: BaseStore  # <-- THIS CAUSES THE BUG IN DEPLOYMENT
) -> Literal["simple_node", END]:
    """
    Conditional edge that tries to access store.
    This will FAIL in deployment with:
    'Missing required config key 'store' for 'route_with_store''
    """
    messages = state.get("messages", [])

    # Try to access store to make routing decision
    user_id = config.get("configurable", {}).get("user_id", "default")
    namespace = ("preferences", user_id)

    # This should work but fails in deployment
    preferences = list(store.search(namespace))

    # Route based on messages
    if len(messages) > 1:
        return END
    return "simple_node"


# Build the buggy graph
builder = StateGraph(MessagesState)
builder.add_node("simple_node", simple_node)
builder.add_edge(START, "simple_node")
builder.add_conditional_edges("simple_node", route_with_store)

# Compile with store
graph = builder.compile(
    checkpointer=MemorySaver(),
    store=InMemoryStore()
)
