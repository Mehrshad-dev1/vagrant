from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.layout import layout
from backend.agent import generate_diagram


app = FastAPI(title="Diagram Agent")

# allow CORS for React frontend running on localhost ports 5173 and 3000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]
    current_diagram: dict | None = None


class ChatResponse(BaseModel):
    reply: str
    diagram: dict


@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    if not req.messages:
        raise HTTPException(
            status_code=400,
            detail="At least one message is required",
        )

    if req.messages[-1].role != "user":
        raise HTTPException(
            status_code=400,
            detail="The last message must be a user request",
        )

    messages = [message.model_dump() for message in req.messages]

    diagram = generate_diagram(
        messages,
        current=req.current_diagram,
    )

    diagram = layout(diagram)

    reply = (
        f"Diagram with {len(diagram['nodes'])} shapes "
        f"and {len(diagram['edges'])} arrows has been drawn."
    )

    return {
        "reply": reply,
        "diagram": diagram,
    }
"""
messages = [{"role": "system", "content": "You are a helpful assistant."}]
    messages += [m.model_dump() for m in req.messages]
    try:
        reply = chat(messages)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM error: {e}")
    return ChatResponse(reply=reply)
"""