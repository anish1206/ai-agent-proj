<div align="center">

# Agentic AI Assistant

**An Agentic AI assistant with multiple local and external (via MCP) tools calling capability (like RAG), having persistent chat memory and ML based prompt injection defense.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![OpenAI](https://img.shields.io/badge/OpenAI-Compatible-412991?style=for-the-badge&logo=openai&logoColor=white)](https://platform.openai.com/)
[![FastMCP](https://img.shields.io/badge/FastMCP-MCP_Servers-000000?style=for-the-badge)](https://gofastmcp.com/)
[![GCS](https://img.shields.io/badge/Google_Cloud-Storage-4285F4?style=for-the-badge&logo=googlecloud&logoColor=white)](https://cloud.google.com/storage)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-SVM-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)

<br/>

`Agent Loop` · `Function Calling` · `RAG` · `MCP` · `Prompt Safety`

</div>

---

## Overview

**AI Assistant** is a terminal-based conversational agent built for company policy Q&A and everyday utility queries. It combines an OpenAI-compatible chat model with a multi-step **tool-calling agent loop**, a local **embedding-based knowledge base**, and **persistent chat history** stored in cloud object storage.

The system is designed so that:

- General knowledge questions are answered directly by the model
- Time, location, and weather questions are handled through tools
- Company policy / document questions are answered **only** from retrieved knowledge-base passages, with source citations
- Suspicious inputs are screened for **prompt injection** before they reach the model

---

## Features

| Capability | What it does |
|---|---|
| **Local + MCP tool calling** | The model can request in-process tools or tools discovered from the utility MCP server, chaining calls up to `MAX_STEPS` |
| **Policy-grounded RAG** | Company docs are chunked, embedded, and ranked with cosine similarity; answers cite sources like `leave_policy.txt #3` |
| **Chat persistence** | Conversations are saved and resumed from a Google Cloud Storage bucket |
| **Session commands** | `/new`, `/chats`, and `/resume` manage conversation lifecycle without leaving the CLI |
| **Prompt injection gate** | An SVM + TF-IDF classifier blocks adversarial inputs before the agent loop runs |
| **MCP tool servers** | Weather, utility, and knowledge-base capabilities are also exposed as FastMCP servers for interoperable clients |

---

## Architecture

![img.png](final_architecture.png)

---

### Request lifecycle

1. **Ingress** — User message enters `ai.py` (exit on `q` / `bye`).
2. **Safety** — `detect_prompt_injection` classifies the text first. Flagged inputs are rejected and never appended to the conversation.
3. **Session** — `/new`, `/chats`, and `/resume` short-circuit into `memory.py` without calling the model.
4. **Planning** — Normal turns are sent to the chat model with local tool schemas and MCP tool schemas discovered at startup.
5. **Acting** — On `tool_calls`, local calls run through `invoke_tool` and MCP calls through `mcp_client`; results are appended as `role: tool` and the model is called again (up to `MAX_STEPS`).
6. **Answering** — When the model stops requesting tools, the reply is printed and persisted with `save_chat`.
7. **Grounding** — Policy questions must use `search_knowledge_base` first; company facts are not invented from parametric knowledge.

---

## How the pieces work

### Agent loop (`ai.py`)

The core runtime is a bounded agent loop: for up to `MAX_STEPS` iterations, the assistant either finishes with a natural-language reply or continues chaining local and MCP tool calls. A system prompt encodes company behavior — use tools for live facts, RAG for policy, cite sources, stay concise.

### Tools (`tools.py`)

Local tools are declared in OpenAI function-calling format and mapped to Python callables:

| Local tool | Role |
|---|---|
| `get_current_weather` | Live conditions via `wttr.in` |
| `search_knowledge_base` | Semantic search over company policy docs |

`invoke_tool` resolves the function by name and inspects its signature so zero-arg tools are called cleanly.

### MCP client (`mcp_client.py`)

At startup, the agent connects to `mcp_servers/utility_server.py` over stdio and discovers its tools. Their schemas are combined with the local tool schemas sent to the chat model. When the model requests a tool, `ai.py` routes it to the MCP client if its name was discovered there; otherwise it invokes the local implementation. MCP calls run on the client's asyncio event-loop thread, while the agent waits for each result before continuing the conversation.

### RAG pipeline (`rag.py`)

Retrieval is intentionally simple and transparent:

1. Load `.txt` documents from `knowledge_base/`
2. Split on blank lines into paragraph chunks with stable `chunk_id`s
3. Embed each chunk with the configured embedding model
4. Persist vectors to `knowledge_base/vector_store.json`
5. At query time, embed the query and rank chunks by **cosine similarity**

The vector store is built lazily on first search and reused afterward, so imports stay side-effect free.

### Memory (`memory.py`)

Chat transcripts are stored as JSON objects in a GCS bucket (`CHATS_BUCKET`). Each save updates title (from the first user message), timestamp, and message list. Listing chats reads bucket blobs and surfaces resume metadata for the CLI.

Local GCP emulation is supported via `gcp-compose.yaml` (Floci), so persistence can run against a local object-store endpoint during development.

### Prompt injection defense (`detect_prompt_injection.py`)

Before the agent loop sees user text, a pretrained **SVM** with a **TF-IDF** vectorizer scores the input. Positive detections short-circuit the turn with a clear warning, reducing jailbreak / instruction-override attempts.

### MCP servers (`mcp_servers/`)

The project also provides these **FastMCP** servers for Model Context Protocol clients:

| Server | Tools |
|---|---|
| `utility_server.py` | `get_current_time`, `get_current_city` |
| `weather_server.py` | `get_city_weather` |
| `knowledgeBase_server.py` | `search_knowledge_base` (via `rag_mcp.py`) |

The CLI agent currently connects to `utility_server.py` for its MCP tools. The weather and knowledge-base servers are separate MCP endpoints and are not currently started by `ai.py`.

---

## Project structure

```text
AI_assistant/
├── ai.py                      # CLI entrypoint + agent loop
├── tools.py                   # Tool schemas and dispatch
├── mcp_client.py              # MCP connection, tool discovery, and dispatch
├── rag.py                     # Chunking, embeddings, similarity search
├── memory.py                  # GCS-backed chat persistence
├── detect_prompt_injection.py # SVM / TF-IDF injection gate
├── gcp-compose.yaml           # Local GCS (Floci) compose service
├── Utilities/
│   └── utilities.py           # Shared logging helper
├── knowledge_base/            # Policy documents + vector store
├── mcp_servers/               # FastMCP tool servers
│   ├── utility_server.py
│   ├── weather_server.py
│   ├── knowledgeBase_server.py
│   └── rag_mcp.py
└── Code_snippet/              # Experiments, samples, trained safety artifacts
```

---

## Tech stack

<div align="center">

| Layer | Technologies |
|:-----:|:-------------|
| **Runtime** | Python 3.12 |
| **LLM / Embeddings** | OpenAI-compatible Chat Completions + Embeddings API |
| **Agent pattern** | Multi-step function calling with tool result feedback |
| **Retrieval** | Custom RAG · paragraph chunking · cosine similarity · JSON vector store |
| **External APIs** | `wttr.in` weather |
| **Persistence** | Google Cloud Storage · Floci local emulator |
| **Safety** | scikit-learn SVM · TF-IDF · joblib artifacts |
| **Interoperability** | FastMCP (Model Context Protocol) |
| **Config** | `python-dotenv` environment variables |

</div>

---

<div align="center">

<sub>Built as a practical AI agent stack — tools, retrieval, memory, and safety in one cohesive loop.</sub>

</div>
