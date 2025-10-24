# Conditional Edge Store Bug - Minimal Reproduction Case

**Status:** ✅ **BUG SUCCESSFULLY REPRODUCED**
**Date:** October 24, 2025

## Summary

This directory contains a minimal reproduction case for a LangGraph Server deployment bug where conditional edge routing functions cannot access the `store` parameter, even though regular nodes can.

## The Bug

When a conditional edge function declares a `store: BaseStore` parameter:
- ✅ Works fine in local development
- ❌ Fails in deployment when `update_state()` is called
- ❌ No compile-time error or warning

### Error Message

```
ValueError: Missing required config key 'store' for 'route_with_store'.
```

## Files in This Directory

| File | Description |
|------|-------------|
| `graph.py` | **BUGGY** version - conditional edge with `store` parameter |
| `graph_working.py` | **WORKING** version - conditional edge without `store` parameter |
| `test_client.py` | Test script that demonstrates both versions |
| `langgraph.json` | Configuration for both graphs |
| `docker-compose.yml` | Deployment configuration |
| `requirements.txt` | Dependencies |
| `README.md` | This file |
| `SESSION_NOTES.md` | Detailed session notes |

## Reproduction Steps

### 0. Set Up Environment Variables

```bash
# Copy the example file and add your API keys
cp .env.example .env

# Edit .env and add your actual keys:
# OPENAI_API_KEY=your_key_here
# LANGSMITH_API_KEY=your_key_here
```

```bash
# start a virtual environment and load packages
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements
```

### 1. Build the Docker Image

```bash
cd /Users/geoffladwig/Documents/Github/TestV1/langchain-academy/module-6/condedge_bug
langgraph build -t condedge-test-image
```

### 2. Deploy with Docker Compose

```bash
docker compose up -d
```

The services will be available at:
- API: http://localhost:8124
- Redis: localhost:6380
- Postgres: localhost:5433

### 3. Run the Test

```bash
python test_client.py
```

### 4. View Server Logs

```bash
docker compose logs langgraph-api
```

Look for the error:
```
ValueError: Missing required config key 'store' for 'route_with_store'.
```

## Code Comparison

### BUGGY Version (graph.py)

```python
def route_with_store(
    state: MessagesState,
    config: RunnableConfig,
    store: BaseStore  # <-- THIS CAUSES THE BUG
) -> Literal["simple_node", END]:
    """
    Conditional edge that tries to access store.
    This FAILS in deployment.
    """
    user_id = config.get("configurable", {}).get("user_id", "default")
    namespace = ("preferences", user_id)

    # This should work but fails in deployment
    preferences = list(store.search(namespace))

    # Route based on messages
    if len(messages) > 1:
        return END
    return "simple_node"

# Add conditional edge with store parameter
builder.add_conditional_edges("simple_node", route_with_store)
```

**Result:** ❌ `update_state()` fails with `Missing required config key 'store'`

### WORKING Version (graph_working.py)

```python
def route_without_store(
    state: MessagesState,
    config: RunnableConfig
    # NO store parameter here - this is the workaround
) -> Literal["simple_node", END]:
    """
    Conditional edge WITHOUT store parameter.
    This WORKS but loses access to store.
    """
    messages = state.get("messages", [])

    # Can't access store for routing decisions anymore
    # This is the limitation of the workaround

    # Route based on messages only
    if len(messages) > 1:
        return END
    return "simple_node"

# Add conditional edge without store parameter
builder.add_conditional_edges("simple_node", route_without_store)
```

**Result:** ✅ `update_state()` succeeds, but cannot access store for routing logic

## Test Results

| Test | Status | Notes |
|------|--------|-------|
| Build Docker image | ✅ Success | Both graphs included |
| Deploy with docker-compose | ✅ Success | Services running on port 8124 |
| **BUGGY** - Initial invocation | ✅ Success | Graph executes normally |
| **BUGGY** - Get state | ✅ Success | State retrieved |
| **BUGGY** - Update state | ❌ **FAILED** | **Bug reproduced** |
| **WORKING** - Initial invocation | ✅ Success | Graph executes normally |
| **WORKING** - Get state | ✅ Success | State retrieved |
| **WORKING** - Update state | ✅ Success | Workaround confirmed |

## The Inconsistency

| Component | Can Access Store? |
|-----------|-------------------|
| Regular nodes | ✅ YES |
| Conditional edges | ❌ NO |
| Compile-time validation | ❌ NONE |

This is inconsistent API behavior that should be addressed.

## Recommendations

This bug should be fixed by one of the following approaches:

1. **Fix the inconsistency** - Allow conditional edges to access `store` parameter (preferred)
2. **Raise compile-time error** - Detect and error when `store` is used in conditional edges
3. **Document the limitation** - Clearly document that conditional edges cannot access store

## Related Files

- **Main bug report:** `/module-6/deployment/langgraph_store_bug_report.md`
- **Original example:** `/module-6/deployment/task_maistro.py`

## Cleanup

To stop and remove the test deployment:

```bash
docker compose down
```

To also remove the volumes:

```bash
docker compose down -v
```

## Questions or Issues?

This is a minimal reproduction case for documentation and bug reporting purposes. The bug has been confirmed to exist in LangGraph API version 0.4.46.
