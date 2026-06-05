from pathlib import Path
import os

from app.services.vector_store import retrieve_from_vector_store
from app.services.llm import call_llm


# 知识库目录：项目根目录/docs/knowledge
KNOWLEDGE_DIR = Path(__file__).parent.parent.parent / "docs" / "knowledge"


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
        while start < len(content):
            end = start + chunk_size
            chunk_text = content[start:end]

            chunks.append({
                "source": source,
                "content": chunk_text
            })

            start = end - overlap

    return chunks


def calculate_chunk_score(query: str, content: str) -> int:
    keywords = [
        "北京", "上海",
        "航班", "机票", "退改签", "规则", "政策", "行李",
        "酒店", "入住", "证件", "住宿"
    ]

    score = 0

    for keyword in keywords:
        if keyword in query and keyword in content:
            score += 1

    return score


def retrieve_knowledge(query: str, top_k: int = 3) -> dict:
    documents = load_documents()
    chunks = split_documents(documents)

    scored_chunks = []

    for chunk in chunks:
        score = calculate_chunk_score(query, chunk["content"])

        if score > 0:
            scored_chunks.append({
                "source": chunk["source"],
                "content": chunk["content"],
                "score": score
            })

    if not scored_chunks:
        return {
            "context": "",
            "sources": []
        }

    scored_chunks.sort(key=lambda item: item["score"], reverse=True)
    selected_chunks = scored_chunks[:top_k]

    context = "\n\n".join([
        f"来源：{chunk['source']}\n内容：{chunk['content']}"
        for chunk in selected_chunks
    ])

    sources = []
    for chunk in selected_chunks:
        if chunk["source"] not in sources:
            sources.append(chunk["source"])

    return {
        "context": context,
        "sources": sources
    }

def rag_answer_with_sources(query: str, provider: str = "deepseek") -> dict:
    if os.getenv("ENABLE_VECTOR_RAG", "false").lower() == "true":
        retrieval_result = retrieve_from_vector_store(query)
    else:
        retrieval_result = retrieve_knowledge(query)

    if not retrieval_result["context"]:
        retrieval_result = retrieve_knowledge(query)

    context = retrieval_result["context"]
    sources = retrieval_result["sources"]

    if not context:
        answer = call_llm(query, provider)
        return {
            "answer": answer,
            "sources": []
        }

    prompt = f"""
你是一个智能旅游助手。
请根据知识库内容回答用户问题。

要求：
1. 回答控制在 300 字以内。
2. 不要使用 Markdown 符号，比如 ###、**、---。
3. 不要输出太长的大段文字。
4. 用自然中文回答，像真实旅游助手一样。
5. 如果是路线问题，按“第一天、第二天”分段。
6. 如果是政策问题，按“核心规则、注意事项”回答。
7. 只能基于知识库内容回答，不要编造具体价格、政策或不存在的信息。

用户问题：
{query}

知识库内容：
{context}

请直接给用户最终回答。
"""

    answer = call_llm(prompt, provider)

    return {
        "answer": answer,
        "sources": sources
    }


def rag_answer(query: str, provider: str = "deepseek") -> str:
    result = rag_answer_with_sources(query, provider)
    answer = result["answer"]
    sources = result["sources"]

    if sources:
        source_text = "\n\n参考来源：\n" + "\n".join([
            f"- {source}" for source in sources
        ])
        return answer + source_text

    return answer

"""
调用向量检索
拼 prompt
调用大模型
返回答案和来源
"""
