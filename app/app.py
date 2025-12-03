from fastapi.responses import StreamingResponse
from fastapi import FastAPI
from pydantic import BaseModel
import gradio as gr

from .interface import Interface
from ..main_graph import MathTutorGraph
from ..models.models import create_model
from .settings import settings


llm_primary = create_model("primary", settings)
llm_secondary = create_model("secondary", settings) if settings.ENABLE_SECOND_MODEL else None
graph = MathTutorGraph(model1=llm_primary, tool_system_prompt=settings.graph.tool_system_prompt, model2=llm_secondary)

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

demo = Interface(graph).create_interface()
app = gr.mount_gradio_app(app, demo, path="/gradio")
