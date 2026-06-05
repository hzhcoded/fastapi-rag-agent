from pathlib import Path
import hashlib
import math
import os

try:
    import chromadb
    from chromadb.utils import embedding_functions
except ModuleNotFoundError:
    chromadb = None
    embedding_functions = None


BASE_DIR = Path(__file__).parent.parent.parent
KNOWLEDGE_DIR = BASE_DIR / "docs" / "knowledge"
CHROMA_DIR = BASE_DIR / "chroma_db"

COLLECTION_NAME = "travel_knowledge_v2"


embedding_function = None


class SimpleChineseEmbeddingFunction:
    def __init__(self, dimensions: int = 384):
        self.dimensions = dimensions

    def name(self) -> str:
        return "simple_chinese_hash_embedding"

    def __call__(self, input: list[str]) -> list[list[float]]:
        return [self._embed_text(text) for text in input]

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self(input)

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        return self(input)

    def _embed_text(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = self._tokenize(text)

        for token in tokens:
            index = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16) % self.dimensions
            vector[index] += 1.0

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector

        return [value / norm for value in vector]

    def _tokenize(self, text: str) -> list[str]:
        chars = [char for char in text if not char.isspace()]
        tokens = chars[:]

        for index in range(len(chars) - 1):
            tokens.append(chars[index] + chars[index + 1])

        return tokens


def get_embedding_function():
    global embedding_function

    if embedding_function is None:
        if os.getenv("USE_SENTENCE_TRANSFORMER", "false").lower() == "true":
            if embedding_functions is None:
                raise RuntimeError("sentence-transformers 未安装，无法创建 embedding 函数")

            embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="paraphrase-multilingual-MiniLM-L12-v2"
            )
        else:
            embedding_function = SimpleChineseEmbeddingFunction()

    return embedding_function


def load_documents() -> list[dict]:
    documents = []

    for file_path in KNOWLEDGE_DIR.glob("*.txt"):
        with file_path.open("r", encoding="utf-8") as file:
            documents.append({
                "source": file_path.name,
                "content": file.read()
            })

    return documents


def split_documents(
    documents: list[dict],
    chunk_size: int = 500,
    overlap: int = 100
) -> list[dict]:
    chunks = []

    for document in documents:
        source = document["source"]
        content = document["content"]

        start = 0
        chunk_index = 0

        while start < len(content):
            end = start + chunk_size
            chunk_text = content[start:end]

            chunks.append({
                "id": f"{source}-{chunk_index}",
                "source": source,
                "content": chunk_text
            })

            chunk_index += 1
            start = end - overlap

    return chunks


def get_collection():
    if chromadb is None:
        raise RuntimeError("chromadb 或 sentence-transformers 未安装，无法使用向量检索")

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=get_embedding_function()
    )

    return collection


def build_vector_store():
    collection = get_collection()

    if collection.count() > 0:
        return collection

    documents = load_documents()
    chunks = split_documents(documents)

    ids = []
    texts = []
    metadatas = []

    for chunk in chunks:
        ids.append(chunk["id"])
        texts.append(chunk["content"])
        metadatas.append({
            "source": chunk["source"]
        })

    if ids:
        collection.add(
            ids=ids,
            documents=texts,
            metadatas=metadatas
        )

    return collection


def retrieve_from_vector_store(query: str, top_k: int = 3) -> dict:
    if chromadb is None:
        return {
            "context": "",
            "sources": [],
            "error": "chromadb 未安装"
        }

    try:
        collection = build_vector_store()

        results = collection.query(
            query_texts=[query],
            n_results=top_k
        )
    except Exception as error:
        return {
            "context": "",
            "sources": [],
            "error": f"向量检索失败：{error}"
        }

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    if not documents:
        return {
            "context": "",
            "sources": []
        }

    context_parts = []
    sources = []

    for document, metadata in zip(documents, metadatas):
        source = metadata["source"]

        context_parts.append(
            f"来源：{source}\n内容：{document}"
        )

        if source not in sources:
            sources.append(source)

    return {
        "context": "\n\n".join(context_parts),
        "sources": sources
    }
