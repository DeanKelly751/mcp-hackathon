"""Test the template-agent calling GitHub MCP tools.

This script tests the proper workflow:
1. Agent receives a user message
2. Agent connects to MCP server
3. Agent gets available tools (including GitHub tools)
4. Agent uses the tools to answer the question
"""

import asyncio
import json

import httpx


async def test_agent_github_tools():
    """Test the agent using GitHub MCP tools via the streaming API."""
    print("🚀 Testing Template Agent → MCP Server → GitHub Tools Workflow")
    print("=" * 70)

    agent_url = "http://localhost:8081/v1/stream"

    # Test questions that will trigger the GitHub tools
    test_questions = [
        {
            "title": "Test 1: Repository Stats",
            "message": "What are the statistics for the facebook/react repository? Tell me about stars, forks, and when it was last updated.",
        },
        {
            "title": "Test 2: Dependency Scanner",
            "message": "Can you scan the dependencies for the microsoft/vscode repository? What technologies does it use?",
        },
        {
            "title": "Test 3: Combined Analysis",
            "message": "Give me a quick analysis of the python/cpython repository - both stats and dependencies.",
        },
    ]

    for i, test in enumerate(test_questions, 1):
        print(f"\n{test['title']}")
        print("-" * 70)
        print(f"Question: {test['message']}")
        print("-" * 70)

        # Send request to the agent
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                # Stream the response
                full_response = ""
                tool_calls_seen = []

                async with client.stream(
                    "POST",
                    agent_url,
                    json={
                        "message": test["message"],
                        "thread_id": f"test_thread_{i}",
                        "user_id": "test_user",
                        "stream_tokens": True,
                    },
                ) as response:
                    response.raise_for_status()

                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data = line[6:]  # Remove 'data: ' prefix
                            if data == "[DONE]":
                                break

                            try:
                                event = json.loads(data)

                                if event["type"] == "token":
                                    # Print tokens as they arrive
                                    print(event["content"], end="", flush=True)
                                    full_response += event["content"]

                                elif event["type"] == "message":
                                    # Check for tool calls
                                    content = event.get("content", {})
                                    if isinstance(content, dict) and "tool_calls" in content:
                                        tool_calls = content.get("tool_calls", [])
                                        for tool_call in tool_calls:
                                            tool_name = tool_call.get("name", "unknown")
                                            if tool_name not in tool_calls_seen:
                                                tool_calls_seen.append(tool_name)
                                                print(
                                                    f"\n\n🔧 [Tool Called: {tool_name}]",
                                                    flush=True,
                                                )

                            except json.JSONDecodeError:
                                pass

                print("\n")
                if tool_calls_seen:
                    print(f"\n✅ Tools used: {', '.join(tool_calls_seen)}")
                else:
                    print("\n⚠️  No tools were called (check if MCP connection worked)")

                # Wait a bit between tests
                if i < len(test_questions):
                    print("\n" + "=" * 70)
                    await asyncio.sleep(2)

            except Exception as e:
                print(f"\n❌ Error: {e}")
                print(f"Error type: {type(e).__name__}")

    print("\n" + "=" * 70)
    print("✅ All tests completed!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(test_agent_github_tools())

