import logging
from fastmcp import FastMCP
from rag_mcp import search

mcp = FastMCP("Knowledge Base Server")
logger = logging.getLogger(__name__)

@mcp.tool()
def search_knowledge_base(query: str):
    """Searches the company knowledge base about the medical, leave or hiring policies. Use it for any question about the company policies or documents. It returns the most relevant passages with the source"""
    results = search(query, 2)

    logger.info(f"  Knowledge base search : {query}")
    for r in results:
        logger.info(f"  {r['score']:.2f} - {r['source']} #{r['chunk_id']}")

    blocks = []

    for r in results:
        source_file_name = r['source']
        chunk_id = r['chunk_id']
        chunk_text = r['text']

        header = f"{source_file_name} #{chunk_id}"
        block = f"{header}\n{chunk_text}"
        blocks.append(block)

    return "\n\n".join(blocks)


mcp.run(show_banner=False)