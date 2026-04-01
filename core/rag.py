from typing import List, Dict, Any, Optional
from db.qdrant import qdrant_db
from core.llm import llm_service


class RAGService:
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_text(self, text: str) -> List[str]:
        chunks = []
        start = 0
        while start < len(text):
            end = start + self.chunk_size
            chunks.append(text[start:end])
            start = end - self.chunk_overlap
        return chunks

    async def retrieve(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        query_vector = await llm_service.embed_async(query)
        results = qdrant_db.search(
            query_vector=query_vector,
            top_k=top_k,
            query_filter=filters
        )
        return results

    async def rerank(
        self,
        query: str,
        results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        if not results:
            return results

        cross_encoder_prompt = [
            (query, r["payload"].get("content", ""))
            for r in results
        ]

        scored_results = []
        for r in cross_encoder_prompt:
            q, d = r
            score_prompt = f"Query: {q}\nDocument: {d}\nIs relevant: "
            try:
                response = llm_service.chat(
                    messages=[{"role": "user", "content": score_prompt}],
                    system="Return a score between 0 and 1 indicating relevance."
                )
                score = float(response.strip()) if response.strip().replace('.', '').isdigit() else 0.5
            except:
                score = r.get("score", 0.5)
            scored_results.append((score, r))

        scored_results.sort(key=lambda x: x[0], reverse=True)
        return [r for _, r in scored_results]

    async def augment(
        self,
        query: str,
        retrieved_docs: List[Dict[str, Any]]
    ) -> str:
        context_parts = []
        for i, doc in enumerate(retrieved_docs, 1):
            content = doc["payload"].get("content", "")
            source = doc["payload"].get("source", "Unknown")
            context_parts.append(f"[{i}] {content}\n(Source: {source})")

        context = "\n\n".join(context_parts)
        return context


rag_service = RAGService()
