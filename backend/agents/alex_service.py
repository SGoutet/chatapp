"""
Standalone service for Alex agent (runs in Docker)
"""
from fastapi import FastAPI
from pydantic import BaseModel
from alex_agent import get_alex_agent
import uvicorn

app = FastAPI(title="Alex Agent Service")


class MessageRequest(BaseModel):
    message: str
    conversation_history: list = []


class MessageResponse(BaseModel):
    response: str


@app.post("/process", response_model=MessageResponse)
async def process_message(request: MessageRequest):
    """Process a message through Alex agent"""
    agent = get_alex_agent()
    response = agent.process_message(
        request.message,
        request.conversation_history
    )
    return MessageResponse(response=response)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)


