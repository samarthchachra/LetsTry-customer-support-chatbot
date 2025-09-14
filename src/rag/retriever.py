import asyncio
import cohere
import weaviate
from weaviate.classes.query import MetadataQuery
from src.config import settings


class PolicyRetriever:
    COLLECTION_NAME = "PolicyDocument"

    def __init__(
        self,
        weaviate_host: str = settings.weaviate_host,
        weaviate_port: int = settings.weaviate_port,
        cohere_api_key: str = settings.cohere_api_key,
    ):
        self.weaviate_host = weaviate_host
        self.weaviate_port = weaviate_port
        self.cohere_client = cohere.ClientV2(api_key=cohere_api_key)

    def _embed_query(self, query: str) -> list[float]:
        response = self.cohere_client.embed(
            texts=[query],
            model="embed-english-v3.0",
            input_type="search_query",
            embedding_types=["float"],
        )
        return response.embeddings.float_[0]

    def retrieve_sync(self, query: str, limit: int = 3, alpha: float = 0.5) -> list[dict]:
        query_vector = self._embed_query(query)
        client = weaviate.connect_to_local(
            host=self.weaviate_host,
            port=self.weaviate_port,
        )
        try:
            collection = client.collections.get(self.COLLECTION_NAME)
            response = collection.query.hybrid(
                query=query,
                vector=query_vector,
                alpha=alpha,
                limit=limit,
                return_metadata=MetadataQuery(score=True),
            )
            return [
                {
                    "content": obj.properties.get("content", ""),
                    "source": obj.properties.get("source", ""),
                    "heading": obj.properties.get("heading", ""),
                    "score": obj.metadata.score,
                }
                for obj in response.objects
            ]
        finally:
            client.close()

    async def retrieve(self, query: str, limit: int = 3, alpha: float = 0.5) -> list[dict]:
        return await asyncio.to_thread(self.retrieve_sync, query, limit, alpha)
