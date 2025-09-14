import os
from pathlib import Path
import cohere
import weaviate
from dotenv import load_dotenv
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)
from weaviate.classes.config import Configure, DataType, Property

load_dotenv()

WEAVIATE_HOST = os.getenv("WEAVIATE_HOST", "localhost")
WEAVIATE_PORT = int(os.getenv("WEAVIATE_PORT", "8080"))
COHERE_API_KEY = os.getenv("COHERE_API_KEY", "")
POLICIES_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"
COLLECTION_NAME = "PolicyDocument"


def load_and_chunk_policies() -> list[dict]:
    md_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[
            ("#", "h1"),
            ("##", "h2"),
            ("###", "h3"),
        ],
        strip_headers=False,
    )

    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=2000,
        chunk_overlap=200,
    )

    chunks = []
    for file_path in sorted(POLICIES_DIR.glob("*.md")):
        text = file_path.read_text(encoding="utf-8")
        header_chunks = md_splitter.split_text(text)
        final_chunks = char_splitter.split_documents(header_chunks)

        for idx, chunk in enumerate(final_chunks):
            heading_parts = []
            if chunk.metadata.get("h1"):
                heading_parts.append(chunk.metadata["h1"])
            if chunk.metadata.get("h2"):
                heading_parts.append(chunk.metadata["h2"])
            if chunk.metadata.get("h3"):
                heading_parts.append(chunk.metadata["h3"])

            chunks.append(
                {
                    "content": chunk.page_content,
                    "source": file_path.name,
                    "heading": " > ".join(heading_parts) if heading_parts else "",
                    "chunk_index": idx,
                }
            )
    return chunks


def index_policies():
    if not COHERE_API_KEY:
        raise ValueError("COHERE_API_KEY is not set in environment")

    chunks = load_and_chunk_policies()
    if not chunks:
        print("No policy files found to index.")
        return

    print(f"Chunked {len(chunks)} sections from policy files.")

    co = cohere.ClientV2(api_key=COHERE_API_KEY)
    texts = [c["content"] for c in chunks]
    response = co.embed(
        texts=texts,
        model="embed-english-v3.0",
        input_type="search_document",
        embedding_types=["float"],
    )
    vectors = response.embeddings.float_

    client = weaviate.connect_to_local(host=WEAVIATE_HOST, port=WEAVIATE_PORT)
    try:
        if client.collections.exists(COLLECTION_NAME):
            client.collections.delete(COLLECTION_NAME)

        collection = client.collections.create(
            name=COLLECTION_NAME,
            vectorizer_config=Configure.Vectorizer.none(),
            properties=[
                Property(name="content", data_type=DataType.TEXT),
                Property(name="source", data_type=DataType.TEXT),
                Property(name="heading", data_type=DataType.TEXT),
                Property(name="chunk_index", data_type=DataType.INT),
            ],
        )

        with collection.batch.dynamic() as batch:
            for chunk, vector in zip(chunks, vectors):
                batch.add_object(
                    properties=chunk,
                    vector=vector,
                )

        print(f"Indexed {len(chunks)} chunks into Weaviate collection '{COLLECTION_NAME}'.")
    finally:
        client.close()


if __name__ == "__main__":
    index_policies()
