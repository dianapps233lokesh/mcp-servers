import asyncio
import os
import json
from google import genai
from google.genai import types
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()

# Gemini client
client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# MCP Postgres server
server_params = StdioServerParameters(
    command="uv",
    args=["run", "python3", "server.py"],  # starts your MCP server
    env=os.environ.copy(),
)


async def chatbot():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # list tools from server
            mcp_tools = await session.list_tools()

            tools = [
                types.Tool(
                    function_declarations=[
                        {
                            "name": tool.name,
                            "description": tool.description,
                            "parameters": {
                                k: v
                                for k, v in tool.inputSchema.items()
                                if k not in ["additionalProperties", "$schema"]
                            },
                        }
                    ]
                )
                for tool in mcp_tools.tools
            ]

            print("🤖 Chatbot connected! Type 'exit' to quit.\n")

            while True:
                user_query = input("You: ")
                if user_query.lower() in {"exit", "quit"}:
                    break

                # send query to Gemini
                response = client.models.generate_content(
                    model="gemini-2.5-flash-lite",
                    contents=user_query,
                    config=types.GenerateContentConfig(
                        temperature=0,
                        tools=tools,
                    ),
                )

                # check if Gemini wants to call a tool
                if response.candidates[0].content.parts[0].function_call:
                    function_call = (
                        response.candidates[0].content.parts[0].function_call
                    )

                    result = await session.call_tool(
                        function_call.name, arguments=dict(function_call.args)
                    )

                    try:
                        text_result = result.content[0].text
                        # Try parsing JSON if possible
                        try:
                            parsed = json.loads(text_result)
                            print("🤖:", json.dumps(parsed, indent=2))
                        except json.JSONDecodeError:
                            print("🤖:", text_result)
                    except Exception:
                        print("🤖 Unexpected result:", result)

                else:
                    print("🤖:", response.text)


if __name__ == "__main__":
    asyncio.run(chatbot())
