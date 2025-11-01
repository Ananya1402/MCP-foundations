import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import re 
import os
import json
from google import genai
from dotenv import load_dotenv
import sys

load_dotenv()

def fetch_tool_identifier_prompt():
    tool_identifier_prompt = """
    You have been given access to below MCP server tools:
    {tools_description}

    You must identify the appropriate tool only from the above tools, 
    for resolving the user query along with arguments. 
    User Query: {user_query}

    Your output should look like this:
    {{
        "user_query": "User Query",
        "tool_identified": "Tool Name Identified",
        "arguments": "arg1, arg2"
    }}
    Return valid json only, no additional text.

    Example:

    User Query: How is the weather today in Bengaluru?
    Your Response:
    {{
        "user_query": "How is the weather today in Bengaluru?",
        "tool_identified": "get_weather",
        "arguments": {{"location":"BLR"}}
    }}
    """
    return tool_identifier_prompt

async def generate_response(user_query: str, tools_description: str):
    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    tool_identifier_prompt = fetch_tool_identifier_prompt()
    tool_identifier_prompt = tool_identifier_prompt.format(
        user_query = user_query,
        tools_description = tools_description
    )
    response = client.models.generate_content(
        model = 'gemini-2.0-flash-001',
        contents = tool_identifier_prompt
    )
    raw = response.text.strip()
    raw = raw.replace("```json","").replace("```", "")
    data = json.loads(raw)
    if isinstance(data['arguments'], str):
        args_list = [arg.strip() for arg in data['arguments'].split(',')]
        data['arguments'] = {args_list[0]:args_list[1]} if len(args_list)>1 else {args_list[0]:True}

    return data

async def main(user_input: str):
    print("The user input is: ", user_input)
    server_params = StdioServerParameters(
        command = "python",
        args= ["mcp_server.py"],
        cwd= r"C:\Users\Ananya Roy\Documents\AI_learning\MCP\MCP-foundations"
    )
    try:
        async with stdio_client(server_params) as (read, write):
            print("Connection established, creating session....")
            try:
                async with ClientSession(read, write) as session:
                    print("[agent] Session created, initializing....")
                    try:
                        await session.initialize()
                        print("[agent] MCP session initialized")
                        tools = await session.list_tools()
                        tools_description = ""
                        for each_tool in tools.tools:
                            current_tool_description = "Tool: "+ each_tool.name + ":\n"
                            current_tool_description+= each_tool.description + "\n"
                            tools_description += current_tool_description
                        
                        request_json = await generate_response(user_query=user_input, tools_description=tools_description)
                        # --- normalize tool name aliases returned by the LLM to actual server tool names ---
                        if isinstance(request_json, dict):
                            tool_name = request_json.get("tool_identified")
                            if isinstance(tool_name, str):
                                aliases = {
                                    "stock_price_comparison": "compare_stocks",
                                    "stock_price": "get_stock_price",
                                    "price_check": "get_stock_price",
                                    "compare_stocks": "compare_stocks",
                                    "get_price": "get_stock_price",
                                    "compare_stock_prices":"compare_stocks",
                                    "fetch_stock_price":"get_stock_price",
                                    "compare_stock_price": "compare_stocks",
                                    "get_prices": "get_stock_price",
                                    "get_stock_price": "get_stock_price",
                                    "compare_prices": "compare_stocks",
                                    "compare_stock_prices": "compare_stocks",
                                    "stock_analyzer":"compare_stocks"
                                }
                                if tool_name in aliases:
                                    request_json["tool_identified"] = aliases[tool_name]

                            # normalize common argument names (e.g., 'ticker' -> 'symbol')
                            args = request_json.get("arguments")
                            if isinstance(args, dict):
                                # map 'ticker' -> 'symbol' if server expects 'symbol'
                                if "ticker" in args and "symbol" not in args:
                                    args["symbol"] = args.pop("ticker")
                                request_json["arguments"] = args

                        # --- fallback: if arguments are missing or incomplete, try to extract from the user input ---
                        # simple company name -> ticker map for common names
                        company_map = {
                            "amazon": "AMZN",
                            "walmart": "WMT",
                            "apple": "AAPL",
                            "microsoft": "MSFT",
                            "google": "GOOG",
                            "alphabet": "GOOG",
                            "tesla": "TSLA",
                        }

                        # ensure arguments is a dict
                        args = request_json.get("arguments")
                        if not isinstance(args, dict):
                            args = {}

                        tool_called = request_json.get("tool_identified")
                        # handle compare_stocks fallback: need symbol1 and symbol2
                        if tool_called == "compare_stocks":
                            if "symbol1" not in args or "symbol2" not in args:
                                # try to find known company names in the user input
                                found = [company_map.get(w) for w in re.findall(r"\b[a-zA-Z]+\b", user_input.lower()) if company_map.get(w)]
                                if len(found) >= 2:
                                    args.setdefault("symbol1", found[0])
                                    args.setdefault("symbol2", found[1])
                                else:
                                    # try pattern like '... amazon and walmart'
                                    m = re.search(r"(?:stocks?|stock prices? of )?(.+?) and (.+)", user_input.lower())
                                    if m:
                                        a = m.group(1).strip()
                                        b = m.group(2).strip()
                                        if a in company_map:
                                            args.setdefault("symbol1", company_map[a])
                                        if b in company_map:
                                            args.setdefault("symbol2", company_map[b])

                        # handle single stock lookup
                        if tool_called == "get_stock_price":
                            if "symbol" not in args:
                                m = re.search(r"\b(amazon|walmart|apple|microsoft|google|tesla)\b", user_input.lower())
                                if m:
                                    args["symbol"] = company_map[m.group(1)]

                        request_json["arguments"] = args

                        response = await session.call_tool(request_json["tool_identified"], arguments=request_json["arguments"])
                        print(f"{response.content[0].text}")
                    except Exception as e:
                        print(f"[agent] Session initialization error: {str(e)}")
            except Exception as e:
                print(f"[agent] Session creation error: {str(e)}")
    except Exception as e:
        print(f"[agent] Connection error: {str(e)}")
    
if __name__ == "__main__":
    while True:
        query = input("What do you want to know or solve today? \nYour question:")
        asyncio.run(main(query))