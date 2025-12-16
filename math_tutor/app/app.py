from fastapi.responses import StreamingResponse
from fastapi import FastAPI
from pydantic import BaseModel, Field
import gradio as gr
import json
from contextlib import asynccontextmanager

from .interface import Interface
from .interface_http import InterfaceHTTP
from ..core.main_graph import MathTutorGraph
from ..core.models.models import create_model
from ..core.prompts import GENERAL_MODEL_SYSTEM_PROMPT_FOR_MATH, MATH_MODEL_SYSTEM_PROPMPT
from .settings import settings



# PYDANTIC MODELS
class ChatRequest(BaseModel):
    thread_id: str = Field(description="Идентификатор сессии LangGraph для хранения состояния и работы interrupt.")
    user_message: str | None = Field(default=None, description="Сообщение пользователя или ответ на interrupt.")
    pending_interrupt: bool = Field(default=False, description="Флаг того, что граф ожидает ответ на interrupt.")
    is_start: bool = Field(default=False, description="Флаг начального запуска графа без пользовательского сообщения.")

class ChatResponse(BaseModel):
    answer: str
    pending_interrupt: bool


# APP
@asynccontextmanager
async def lifespan(app: FastAPI):

    llm_primary = create_model("primary", settings)
    llm_secondary = create_model("secondary", settings) if settings.enable_second_model else None

    tool_system_prompt = settings.graph.tool_system_prompt
    if tool_system_prompt == 'general_model_system_prompt_for_math':
        tool_system_prompt = GENERAL_MODEL_SYSTEM_PROMPT_FOR_MATH
    elif tool_system_prompt == 'math_model_system_prompt':
        tool_system_prompt = MATH_MODEL_SYSTEM_PROPMPT
    graph = MathTutorGraph(model1=llm_primary, tool_system_prompt=tool_system_prompt, model2=llm_secondary)

    app.state.graph = graph

    yield


app = FastAPI(lifespan=lifespan, debug=True)

@app.get("/health")
def healthcheck():
    return {"status": "ok"}

@app.post("/chat_stream", response_class=StreamingResponse, response_model=ChatResponse)
def chat_stream(request: ChatRequest):
    graph = app.state.graph
    def gen():
        if request.is_start:
            stream = graph.stream_start(thread_id=request.thread_id)
        else:
            stream = graph.stream_events(
                user_message=request.user_message,
                pending_interrupt=request.pending_interrupt,
                thread_id=request.thread_id,
            )
        for event in stream:
            yield json.dumps(event, ensure_ascii=False)

    return StreamingResponse(gen(), media_type="application/x-ndjson")


# ADD INTERFACE

# uncomment if you want to run gradio app without fastapi (in that case you should also create `graph` as global variable)
# demo = Interface(graph).create_interface()
demo = InterfaceHTTP(api_base_url=f'{settings.interface_ip}:{settings.port}').create_interface()
app = gr.mount_gradio_app(app, demo, path="/gradio")
