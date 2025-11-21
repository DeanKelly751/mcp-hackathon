"""Test script for the new GitHub tools.

This script demonstrates the GitHub Repository Stats and GitHub Dependencies tools.
"""

import asyncio
import os

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent

system_prompt = """
You are a helpful assistant with access to GitHub analysis tools.

When asked about GitHub repositories, use your tools to:
1. Get repository statistics (stars, forks, activity)
2. Scan dependencies to understand what technologies are used

Always provide clear, well-formatted answers based on the tool results.
"""


async def test_github_tools():
    """Test the GitHub tools with real examples."""
    print("🚀 Testing GitHub Tools")
    print("=" * 60)

    # Initialize MCP client
    client = MultiServerMCPClient(
        {
            "template_mcp_server": {
                "url": "http://localhost:5001/mcp/",
                "transport": "streamable_http",
            },
        }
    )

    tools = await client.get_tools()

    # Create agent with Gemini
    agent = create_react_agent(
        model=ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            temperature=0.5,
            google_api_key=os.getenv("GEMINI_API_KEY"),
        ),
        prompt=system_prompt,
        tools=tools,
    )

    # Test 1: Get stats for a popular repository
    print("\n📊 Test 1: Repository Statistics")
    print("-" * 60)
    print("Question: What are the stats for facebook/react?")

    result1 = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "What are the statistics for the facebook/react repository? Tell me about stars, forks, and recent activity.",
                }
            ]
        }
    )
    print(f"\nAgent Response: {result1['messages'][-1].content}\n")

    # Test 2: Scan dependencies
    print("\n🔍 Test 2: Dependency Scanner")
    print("-" * 60)
    print("Question: What dependencies does facebook/react use?")

    result2 = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "What dependencies does the facebook/react repository have? Scan and tell me what you find.",
                }
            ]
        }
    )
    print(f"\nAgent Response: {result2['messages'][-1].content}\n")

    # Test 3: Combined analysis
    print("\n🎯 Test 3: Combined Analysis")
    print("-" * 60)
    print("Question: Analyze the microsoft/vscode repository")

    result3 = await agent.ainvoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": "Give me a comprehensive analysis of the microsoft/vscode repository. Include stats and dependencies.",
                }
            ]
        }
    )
    print(f"\nAgent Response: {result3['messages'][-1].content}\n")

    print("=" * 60)
    print("✅ All tests completed!")


if __name__ == "__main__":
    asyncio.run(test_github_tools())

