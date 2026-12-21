from datetime import datetime
from inspect import signature
from urllib.parse import quote
import requests
from rag import search
from Utilities.utilities import log


def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_current_weather(location: str, unit: str = "celsius") -> str:
    try:
        res = requests.get(f"https://wttr.in/{quote(location)}?format=j1", timeout=10)
        res.raise_for_status()
        current = res.json()["current_condition"][0]
        temp = current["temp_F"] if unit == "fahrenheit" else current["temp_C"]
        desc = current["weatherDesc"][0]["value"]
    except (requests.RequestException, ValueError, KeyError, IndexError) as e:
        return f"Could not fetch weather for {location}: {e}"

    return f"{location}: {temp}° {unit}, {desc}"


def get_current_city():
    return "Pune, India"


def search_knowledge_base(query):
    results = search(query, 1)

    log(f"  Knowledge base search : {query}")
    for r in results:
        log(f"  {r['score']:.2f} - {r['source']} #{r['chunk_id']}")

    blocks = []

    for r in results:
        source_file_name = r['source']
        chunk_id = r['chunk_id']
        chunk_text = r['text']

        header = f"{source_file_name} #{chunk_id}"
        block = f"{header}\n{chunk_text}"
        blocks.append(block)

    return "\n\n".join(blocks)


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Returns the current date and time.",
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_city",
            "description": "Returns the current location of the user",
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_weather",
            "description": "Get current weather conditions and temperature for a location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "City and region or country, e.g. Pune, India"
                    },
                    "unit": {
                        "type": "string",
                        "enum": ["celsius", "fahrenheit"],
                        "description": "Temperature unit to return"
                    }
                },
                "required": ["location"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": "Searches the company knowledge base about the medical, leave or hiring policies. Use it for any question about the company policies or documents. It returns the most relevant passages with the source",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The user's question rewritten as a short, self-contained search query"
                    }
                },
                "required": ["query"],
                "additionalProperties": False
            }
        }
    }
]

FUNCTION_NAME_TO_FUNCTION_MAP = {
    "get_current_time": get_current_time,
    "get_current_city": get_current_city,
    "get_current_weather": get_current_weather,
    "search_knowledge_base": search_knowledge_base,
}


def invoke_tool(function_name, function_args):
    function = FUNCTION_NAME_TO_FUNCTION_MAP[function_name]
    if not signature(function).parameters:
        return function()
    return function(**function_args)