from fastapi.responses import StreamingResponse

from fastapi import FastAPI
from pydantic import BaseModel
from ..main_graph import MathTutorGraph
from ..models import llm

import gradio as gr
from .interface import create_interface

graph = MathTutorGraph(model1=llm, model2=llm)
app = FastAPI()

class ChatRequest(BaseModel):
    user_message: str
    thread_id: str | None = None
    pending_interrupt: bool = False

class ChatResponse(BaseModel):
    answer: str
    pending_interrupt: bool
    thread_id: str


@app.post("/chat_stream")
def chat_stream(req: ChatRequest):
    thread_id = req.thread_id or "1"

    def gen():
        stream = graph.stream_events(
            user_message=req.user_message,
            pending_interrupt=req.pending_interrupt,
            thread_id=thread_id,
        )
        for event in stream:
            yield f"data: {event['answer']}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")

demo = create_interface()
app = gr.mount_gradio_app(app, demo, path="/gradio")
