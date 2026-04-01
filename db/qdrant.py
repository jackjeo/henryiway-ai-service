from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from typing import List, Optional, Dict, Any
from config import settings


class QdrantDB:
    def __init__(self):
        self.client: Optional[QdrantClient] = None

    def connect(self):
        self.client = QdrantClient(url=settings.QDRANT_URL)

    def disconnect(self):
        self.client = None

    def create_collection(self, collection_name: str = None, vector_size: int = 1536):
        collection_name = collection_name or settings.QDRANT_COLLECTION
        if not self.client.collection_exists(collection_name):
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
            )

    def insert_vectors(
        self,
        vectors: List[List[float]],
        payloads: List[Dict[str, Any]],
        collection_name: str = None
    ):
        collection_name = collection_name or settings.QDRANT_COLLECTION
        points = [
            PointStruct(id=i, vector=vec, payload=payload)
            for i, (vec, payload) in enumerate(zip(vectors, payloads))
        ]
        self.client.upsert(collection_name=collection_name, points=points)

    def search(
        self,
        query_vector: List[float],
        top_k: int = 10,
        collection_name: str = None,
        query_filter: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        collection_name = collection_name or settings.QDRANT_COLLECTION
        results = self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=top_k,
            query_filter=query_filter
        )
        return [
            {
                "id": r.id,
                "score": r.score,
                "payload": r.payload
            }
            for r in results
        ]


qdrant_db = QdrantDB()
