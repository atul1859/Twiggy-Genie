import json

from fastapi import APIRouter, Depends, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agent import genie
from app.database import db
from routes.auth import current_user, read_token

router = APIRouter(prefix="/api/chat", tags=["Genie"])


class ChatMessage(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


@router.post("")
def chat(body: ChatMessage, authorization: str = Header(default=""), user: dict = Depends(current_user)):
    async def stream():
        async for event in genie.run_turn(user, read_token(authorization), body.message):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.delete("")
def reset(user: dict = Depends(current_user)):
    db().chats.delete_one({"_id": user["id"]})
    db().carts.delete_one({"_id": user["id"]})
    return {"message": "New chat started"}
