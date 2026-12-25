from openai import OpenAI
from dotenv import load_dotenv
import os
import mcp_client
import atexit

from memory import list_chats, save_chat, load_chat
from tools import TOOLS as LOCAL_TOOLS, invoke_tool as invoke_local_tools
from Utilities.utilities import log
import json
from detect_prompt_injection import detect_prompt_injection

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)

#===================================================
#Connects to MCP server and sure it stops when program ends/exits

print("DEBUG: Starting MCP client...")
mcp_client.start()
print("DEBUG: MCP client started.")
atexit.register(mcp_client.stop)

combined_tools = LOCAL_TOOLS + mcp_client.TOOLS
#===================================================
messages = []
chat_file_path = None

# appending the system prompt at the start only
SYSTEM_PROMPT ={
    "role" : "system",
    "content" : "You are a helpful assistant for a company. Answer general question (maths, science etc) from you knowledge. Use tools to answer about the users current city, weather, of time. For any question related to the company policies of documents strictly use the search knowledge base tool to gather relevant information first, understand that information and then generate a meaningful response that directly answers the user's query or question. Do not use any outside knowledge for question related the company. After the answers cite the source of the answer like (leave_policy.txt #3). If the returned text after search knowledge base tool call does not contain any relevant information to the user's question say exactly : I could not find it in knowledge base. Always answer in less than 100 words"
}
messages.append(SYSTEM_PROMPT)

# Load previous chats, if users wants to resume that
existing_chats = list_chats()
if existing_chats :
    last_chat = existing_chats[0]
    ans = input(f"Continue you last chat {last_chat["title"]}? (y/n) ")

    if ans == "y":
        data = load_chat(last_chat["path"])
        if data is not None:
            messages = [SYSTEM_PROMPT] + data["messages"]
            chat_file_path = last_chat["path"]
            print(f"Resumed: {last_chat['title']}. .")

#==================================================
# Helper function
def show_chats(cht):
    chat_no = 1
    for chat in cht:
        title = chat["title"]
        count = chat["message_count"]
        updated = chat["updated_at"]

        print(f"{chat_no}. {title} ({count}) messages (Last updated {updated})")
        chat_no += 1

#=================================================
# Chat Loop
while True:
    user_input = input("\nAnish: ")
    if user_input.lower() in ["q", "bye"]:
        print("Byee..")
        break
    if detect_prompt_injection(user_input)==1:
        note = "⁜ Attempted Prompt Injection Detected ⁜"
        print(f"  \033[91m{note}\033[0m")
        continue

    command = user_input.strip().lower()
    if command=="/new":
        messages = [SYSTEM_PROMPT]
        chat_file_path = None
        print("Started new chat (Old one saved successfully)")
        continue

    if command=="/chats":
        chats = list_chats()
        if chats:
            show_chats(chats)
        else :
            print("No saved chats found")
        continue

    if command=="/resume":
        chats = list_chats()
        if not chats:
            print("No saved chats found")
            continue

        show_chats(chats)

        choice = input("Enter chat no. to resume: (Press enter to continue) )")
        if not choice:
            continue

        choice = choice.strip().lower()
        if not choice.isdigit() or not (1<=int(choice)<=len(chats)):
            print("Invalid chat no.")
            continue

        picked_chat = chats[int(choice)-1]
        data = load_chat(picked_chat["path"])
        if data is None:
            print("Could not be loaded")

        messages = [SYSTEM_PROMPT] + data["messages"]
        chat_file_path = picked_chat["path"]
        print(f"Resumed: {picked_chat['title']}. .")
        continue


    messages.append({
        "role": "user",
        "content": user_input
    })

    # Chained tool calling, keep calling the model until it stops asking for tools - Agent loop

    for step in range(int(os.getenv("MAX_STEPS"))):
        response = client.chat.completions.create(
            model=os.getenv("MODEL"),
            messages=messages,
            tools=combined_tools,
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            break

        log(f"Step{step + 1} : Model requested {len(msg.tool_calls)} tool calls")

        messages.append(msg)

        for tool_call in msg.tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments or "{}")

            try:
                if function_name in mcp_client.NAMES:
                    # Execute tool via MCP client
                    result = mcp_client.run_tool(tool_call)
                    log(f"  Tool[MCP] ↣ {function_name}({function_args})")
                else:
                    # Execute local tool
                    log(f"  Tool ↣ {function_name}({function_args})")
                    result = invoke_local_tools(function_name, function_args)
            except Exception as e:
                result = f"Error after calling {function_name}: {e}"

            log(f"       ↳ {result}")
            messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(result),
            })
    else: # this will run if not broken in for loop
        # ran out of steps
        fallback = "Sorry i could not finish within the steps limit"
        messages.append({
            "role" : "assistant",
            "content" : fallback,
        })

        print("Assistant: ", fallback)
        chat_file_path = save_chat(chat_file_path, messages[1:])
        continue

    messages.append({
        "role" : "assistant",
        "content" : msg.content,
    })

    print("Assistant: ", msg.content)
    chat_file_path = save_chat(chat_file_path, messages[1:])