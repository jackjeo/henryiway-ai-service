from fastapi import APIRouter
from models.models import EmbedRegulationRequest, EmbedKnowledgeRequest
from core.rag import rag_service
from core.llm import llm_service
from db.qdrant import qdrant_db
from config import settings


router = APIRouter(prefix="/api/v1/embed", tags=["embed"])


@router.post("/embed_regulations")
async def embed_regulations(request: EmbedRegulationRequest):
    regulations = request.regulations
    vectors = []
    payloads = []

    for reg in regulations:
        content = reg.get("content", "")
        chunks = rag_service.chunk_text(content)

        for i, chunk in enumerate(chunks):
            vector = await llm_service.embed_async(chunk)
            vectors.append(vector)
            payloads.append({
                "id": f"{reg['id']}_chunk_{i}",
                "regulation_id": reg["id"],
                "title": reg.get("title", ""),
                "content": chunk,
                "category": reg.get("category", ""),
                "law_type": reg.get("law_type", ""),
                "region": reg.get("region", ""),
                "chunk_index": i,
                "source": f"{reg.get('title', '')} 第{i+1}节"
            })

    qdrant_db.create_collection(vector_size=len(vectors[0]) if vectors else 1536)
    qdrant_db.insert_vectors(vectors, payloads)

    return {
        "status": "success",
        "embedded_count": len(vectors),
        "collection": settings.QDRANT_COLLECTION
    }


@router.post("/embed_knowledge")
async def embed_knowledge(request: EmbedKnowledgeRequest):
    items = request.knowledge_items
    vectors = []
    payloads = []

    for item in items:
        content = item.get("content", "")
        vector = await llm_service.embed_async(content)
        vectors.append(vector)
        payloads.append({
            "id": item.get("id", ""),
            "title": item.get("title", ""),
            "content": content,
            "category": item.get("category", ""),
            "source": item.get("source", "knowledge_base")
        })

    qdrant_db.insert_vectors(vectors, payloads, collection_name="henryiway_knowledge")

    return {
        "status": "success",
        "embedded_count": len(vectors)
    }
