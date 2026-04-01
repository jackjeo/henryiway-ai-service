from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, List, Any
from models.models import ChatRequest, ChatResponse
from core.rag import rag_service
from core.llm import llm_service
from db.redis import redis_client
import json
import uuid


router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


async def load_session_history(session_id: str) -> List[Dict[str, str]]:
    history_key = f"chat_history:{session_id}"
    history = await redis_client.get_json(history_key)
    return history or []


async def save_session_history(session_id: str, messages: List[Dict[str, str]]):
    history_key = f"chat_history:{session_id}"
    await redis_client.set_json(history_key, messages, expire=86400)


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    session_id = request.session_id or str(uuid.uuid4())

    history = await load_session_history(session_id)

    retrieved_docs = await rag_service.retrieve(request.message, top_k=5)
    context = await rag_service.augment(request.message, retrieved_docs)

    system_prompt = """你是一个企业合规管理专家，隶属于亨瑞艾维(HenryIway)平台。
你可以回答关于安全生产、环境保护、劳动法规等方面的合规问题。
请基于提供的法规上下文进行回答，如找不到相关信息，请说明并提供一般性建议。
始终在回答中引用相关法规来源。"""

    user_message = request.message
    if request.context:
        user_message = f"上下文: {request.context}\n\n问题: {request.message}"

    history.append({"role": "user", "content": user_message})

    messages_for_llm = [
        {"role": "system", "content": system_prompt},
        {"role": "system", "content": f"参考法规:\n{context}"}
    ]
    messages_for_llm.extend(history[-10:])

    answer = await llm_service.chat_async(messages=messages_for_llm[1:], system=messages_for_llm[0]["content"])

    history.append({"role": "assistant", "content": answer})
    await save_session_history(session_id, history)

    sources = [
        {
            "id": doc["payload"].get("id", ""),
            "title": doc["payload"].get("title", ""),
            "snippet": doc["payload"].get("content", "")[:200],
            "score": doc["score"]
        }
        for doc in retrieved_docs
    ]

    actions = []
    if "建议" in answer or "应该" in answer:
        actions.append({"type": "compliance_task", "description": "建议创建合规任务"})

    return ChatResponse(
        answer=answer,
        sources=sources,
        actions=actions
    )


@router.websocket("/ws")
async def chat_websocket(websocket: WebSocket):
    await websocket.accept()

    session_id = None
    history = []

    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)

            if message_data.get("type") == "start":
                session_id = message_data.get("session_id") or str(uuid.uuid4())
                history = await load_session_history(session_id)
                await websocket.send_json({
                    "type": "start",
                    "session_id": session_id
                })

            elif message_data.get("type") == "message":
                if not session_id:
                    session_id = str(uuid.uuid4())

                user_message = message_data.get("content", "")

                retrieved_docs = await rag_service.retrieve(user_message, top_k=5)
                context = await rag_service.augment(user_message, retrieved_docs)

                system_prompt = """你是一个企业合规管理专家。回答时注重专业性和实用性。"""

                history.append({"role": "user", "content": user_message})

                full_messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "system", "content": f"参考法规:\n{context}"}
                ]
                full_messages.extend(history[-10:])

                answer = await llm_service.chat_async(
                    messages=full_messages[1:],
                    system=full_messages[0]["content"]
                )

                history.append({"role": "assistant", "content": answer})
                await save_session_history(session_id, history)

                await websocket.send_json({
                    "type": "message",
                    "answer": answer,
                    "sources": [
                        {
                            "id": doc["payload"].get("id", ""),
                            "title": doc["payload"].get("title", ""),
                            "snippet": doc["payload"].get("content", "")[:200]
                        }
                        for doc in retrieved_docs
                    ]
                })

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })
