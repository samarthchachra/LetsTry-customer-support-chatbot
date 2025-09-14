from langchain_core.tools import tool
from src.rag.retriever import PolicyRetriever

retriever = PolicyRetriever()


@tool(
    description="Search Let's Try brand policies, FAQs, refund/cancellation rules, shipping timelines, and product allergen/nutrition guides."
)
async def search_knowledge_base(query: str) -> list[dict]:
    return await retriever.retrieve(query=query, limit=3, alpha=0.5)