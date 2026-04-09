from openai import AsyncOpenAI
import os
from dotenv import load_dotenv
from .tools import get_header, get_content
import json

load_dotenv()

client = AsyncOpenAI(api_key= os.getenv("API_KEY"),
                     base_url="https://models.inference.ai.azure.com")

accessible_tools = [
    {
        "type": "function",
        "function": {
            "name": "get_content",
            "description": "Fetch the text content of a specific webpage URL",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The full URL of the page to scrape (e.g., https://site.com/about)"
                    }
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_header",
            "description": "Fetch all header links from a specific webpage URL",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The full URL of the page to scrape (e.g., https://site.com/about)"
                    }
                },
                "required": ["url"]
            }
        }
    }
]
example_icp_parameters = """icp_parameters": {
"included_company_keywords": [
"B2B SaaS",
"Lead Generation"
],
"company_industry": [
"Computer Software",
"Information Technology and Services",
"Marketing and Advertising"
],
"company_headcount_range": [
"11-50",
"51-200",
"201-500"
],
"company_location": ["United States",
"Canada","United Kingdom"
],}"""

class ICPAutomation:
    def __init__(self, url, accessible_tools):
        self.url = url
        self.accessible_tools = accessible_tools
        self.state = {
            "url": self.url,
            "links_found": [],
            "raw_content": "", 
            "summary": "",
            "icp_report": {},
            "status": "Starting"
        }
        self.example = example_icp_parameters


    async def researcher_agent(self, depth_limit=3):
        self.state["status"] = "Researching Website"
        
        # 1. Initial State
        messages = [
            {"role": "system", "content": "You are a Research Agent make a summary report use for ipc creation."},
            {"role": "user", "content": f"Analyze {self.url}. Use tools if info is missing."}
        ]

        current_step = 0
        
        # 2. The Controlled Loop
        while current_step < depth_limit:
            print(f"Agent Thought {current_step + 1}/{depth_limit}")
            
            response = await client.chat.completions.create(
                model="gpt-4o",
                messages= messages,
                tools= self.accessible_tools
            )
            
            msg = response.choices[0].message
            messages.append(msg)

            # If the Agent doesn't want tools, it's finished!
            if not msg.tool_calls:
                self.state["summary"] = msg.content
                print("Agent reached a conclusion early.")
                break

            # If it does want tools, we execute them
            for tool_call in msg.tool_calls:
                result = await self.execute_tool_logic(tool_call)
                messages.append({
                    "role": "tool",
                    "content": str(result),
                    "tool_call_id": tool_call.id
                })
            
            current_step += 1

        if current_step == depth_limit:
            print(" Agent reached maximum depth limit.")


    async def maker_agent(self):
        print("Maker Agent Starting ICP Creation")
        self.state["status"] = "Finalizing ICP Report"
        response = await client.chat.completions.create(
            model="gpt-4o",
            temperature= 0.9,
            messages=[
                {"role": "system", "content": f"""Create a structured ICP JSON based on the research summary provided.Return ONLY raw JSON code without markdown backticks. The JSON should include fields eg: {self.example}"""},
                {"role": "user", "content": self.state["summary"]}
            ]
        )
        print(f"Maker Agent Response: {response.choices[0].message.content}")
        self.state["icp_report"] = json.loads(response.choices[0].message.content)
        self.state["status"] = "Complete"


    async def execute_tool_logic(self, tool_call):
        name = tool_call.function.name
        args = json.loads(tool_call.function.arguments)
        url = args.get("url")
        if name == "get_content":
            return await get_content(url)
        elif name == "get_header":
            return await get_header(url)
        
        return "Tool execution logic not defined."        