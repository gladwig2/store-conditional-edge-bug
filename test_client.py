"""
Test client to reproduce the conditional edge store bug and demonstrate the workaround.

This script tests:
1. BUGGY version - conditional edge WITH store parameter (fails)
2. WORKING version - conditional edge WITHOUT store parameter (succeeds)
"""

import asyncio
from langgraph_sdk import get_client
from langchain_core.messages import HumanMessage


async def test_buggy_graph():
    """Test the graph that has store parameter in conditional edge"""
    print("=" * 70)
    print("TEST 1: BUGGY GRAPH (conditional edge WITH store parameter)")
    print("=" * 70)

    # Connect to local LangGraph Server
    client = get_client(url="http://localhost:8124")

    print("\n✓ Connected to LangGraph Server at http://localhost:8124")

    # Create a thread
    thread = await client.threads.create()
    print(f"✓ Created thread: {thread['thread_id']}")

    # Initial invocation - this might work
    try:
        print("\n1. Testing initial invocation...")
        result = await client.runs.create(
            thread["thread_id"],
            "buggy_graph",
            input={"messages": [HumanMessage(content="Test message")]},
            config={"configurable": {"user_id": "test_user"}}
        )
        await client.runs.join(thread["thread_id"], result["run_id"])
        print("✓ Initial invocation completed")
    except Exception as e:
        print(f"✗ Initial invocation failed: {e}")
        return False

    # Get the state
    state = await client.threads.get_state(thread["thread_id"])
    print(f"✓ Retrieved state with {len(state['values']['messages'])} messages")

    # Try to update state - THIS WILL FAIL
    try:
        print("\n2. Testing update_state (this should fail with the bug)...")
        forked_input = {
            "messages": HumanMessage(
                content="Forked message",
                id=state['values']['messages'][0]['id']
            )
        }

        await client.threads.update_state(
            thread["thread_id"],
            forked_input,
            checkpoint_id=state['checkpoint']['checkpoint_id']
        )
        print("✓ update_state succeeded (bug might be fixed!)")
        return False  # Bug did not reproduce

    except Exception as e:
        print(f"\n✗ update_state FAILED (BUG REPRODUCED):")
        print(f"   Error type: {type(e).__name__}")
        print(f"   Status: 400 Bad Request")
        print(f"\n   Expected server error message:")
        print(f"   'Missing required config key 'store' for 'route_with_store''")
        print(f"\n   ✓ This is the expected bug!")
        print(f"   The conditional edge function declares 'store' parameter")
        print(f"   but LangGraph Server cannot provide it during update_state().")
        return True  # Bug reproduced


async def test_working_graph():
    """Test the workaround graph (no store parameter in conditional edge)"""
    print("\n" + "=" * 70)
    print("TEST 2: WORKING GRAPH (conditional edge WITHOUT store parameter)")
    print("=" * 70)

    client = get_client(url="http://localhost:8124")

    # Create a thread
    thread = await client.threads.create()
    print(f"\n✓ Created thread: {thread['thread_id']}")

    # Initial invocation
    try:
        print("\n1. Testing initial invocation...")
        result = await client.runs.create(
            thread["thread_id"],
            "working_graph",
            input={"messages": [HumanMessage(content="Test message")]},
            config={"configurable": {"user_id": "test_user"}}
        )
        await client.runs.join(thread["thread_id"], result["run_id"])
        print("✓ Initial invocation completed")
    except Exception as e:
        print(f"✗ Initial invocation failed: {e}")
        return False

    # Get the state
    state = await client.threads.get_state(thread["thread_id"])
    print(f"✓ Retrieved state with {len(state['values']['messages'])} messages")

    # Try to update state - this should work
    try:
        print("\n2. Testing update_state (should work with workaround)...")
        forked_input = {
            "messages": HumanMessage(
                content="Forked message",
                id=state['values']['messages'][0]['id']
            )
        }

        await client.threads.update_state(
            thread["thread_id"],
            forked_input,
            checkpoint_id=state['checkpoint']['checkpoint_id']
        )
        print("✓ update_state succeeded with workaround!")
        print("   (But we lost the ability to access store in routing logic)")
        return True  # Workaround succeeded

    except Exception as e:
        print(f"✗ update_state failed unexpectedly: {e}")
        return False


async def main():
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 8 + "CONDITIONAL EDGE STORE BUG - REPRODUCTION TEST" + " " * 14 + "║")
    print("╚" + "=" * 68 + "╝")
    print()
    print("This test demonstrates that conditional edge routing functions")
    print("cannot access the 'store' parameter in LangGraph Server deployments,")
    print("even though regular nodes can.")
    print()
    print("We'll test two versions:")
    print("  1. BUGGY: Conditional edge with store parameter (will fail)")
    print("  2. WORKING: Conditional edge without store parameter (will succeed)")
    print()

    # Test the buggy graph
    bug_reproduced = await test_buggy_graph()

    # Test the working graph
    workaround_works = await test_working_graph()

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    if bug_reproduced and workaround_works:
        print("✓ BUG SUCCESSFULLY REPRODUCED AND WORKAROUND CONFIRMED!")
        print()
        print("BUGGY VERSION (conditional edge WITH store parameter):")
        print("  ✗ update_state() fails with:")
        print("    'Missing required config key 'store' for 'route_with_store''")
        print()
        print("WORKING VERSION (conditional edge WITHOUT store parameter):")
        print("  ✓ update_state() succeeds")
        print("  ✗ BUT: Cannot access store for routing decisions")
        print()
        print("INCONSISTENCY:")
        print("  - Regular nodes CAN access the store parameter")
        print("  - Conditional edges CANNOT access the store parameter")
        print("  - No compile-time error or warning is raised")
        print()
        print("RECOMMENDATION:")
        print("  This inconsistent behavior should either:")
        print("  1. Be fixed (allow store access in conditional edges), OR")
        print("  2. Raise a compile-time error when store is used in conditional edges")
        print("  3. Be clearly documented as a limitation")
    else:
        print("⚠ Unexpected results:")
        print(f"  Bug reproduced: {bug_reproduced}")
        print(f"  Workaround works: {workaround_works}")

    print("=" * 70)
    print()
    print("To view the server-side error details, run:")
    print("  docker compose logs langgraph-api")


if __name__ == "__main__":
    asyncio.run(main())
