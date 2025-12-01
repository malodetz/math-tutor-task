# Interface
from typing import List, Dict, Any
import uuid

import gradio as gr

#from settings import settings    
#from models import create_model
from ..main_graph.main_graph import MathTutorGraph

from ..models import llm


#llm = create_model(settings)
graph = MathTutorGraph(model1=llm, model2=llm)


def on_submit(
    user_message: str,
    chat_history: list[dict],
    pending_interrupt: bool,
    thread_id: str,
):
    """
    Обычная отправка сообщения:
    - user_message: текст от пользователя
    - chat_history: история чата (Gradio Chatbot, type="messages")
    - pending_interrupt: ждём ли сейчас ответ на interrupt
    - thread_id: id потока для LangGraph
    """

    stream = graph.stream_events(
        user_message=user_message,
        pending_interrupt=pending_interrupt,
        thread_id=thread_id,
    )

    assistant_started = False
    got_interrupt = False

    for event in stream:
        answer = event["answer"]
        got_interrupt = event["got_interrupt"]

        if not assistant_started:
            chat_history = chat_history + [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": answer},
            ]
            assistant_started = True
        else:
            chat_history[-1]["content"] = answer

        yield chat_history, got_interrupt, thread_id

    if not assistant_started:
        chat_history = chat_history + [
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": "(граф ничего не вернул)"},
        ]
        yield chat_history, got_interrupt, thread_id

def on_load(
    chat_history: list[dict],
    pending_interrupt: bool,
    thread_id: str,
):
    """
    Вызывается автоматически при загрузке Gradio-интерфейса.
    Стартует граф: отправляем {} → получаем первый interrupt-вопрос.
    """

    # если по какой-то причине история уже есть — ничего не делаем
    if chat_history:
        return chat_history, pending_interrupt, thread_id

    init_stream = graph.stream_start(thread_id)

    answer = None
    got_interrupt = False

    for event in init_stream:
        answer = event["answer"]
        got_interrupt = event["got_interrupt"]

    if answer is not None:
        chat_history = chat_history + [
            {"role": "assistant", "content": answer}
        ]

    pending_interrupt = got_interrupt  # True — ждём ввод задачи

    return chat_history, pending_interrupt, thread_id

def create_interface() -> gr.Blocks:
    with gr.Blocks() as demo:
        chatbot = gr.Chatbot(height=450, type="messages")
        msg = gr.Textbox(label="Введите задачу или ответ на interrupt")
        send_btn = gr.Button("▶ Отправить")

        with gr.Row():
            yes_btn = gr.Button("✅ Да")
            no_btn = gr.Button("❌ Нет")

        pending_interrupt_state = gr.State(False)
        thread_id_state = gr.State(str(uuid.uuid4()))
        
        demo.load(
            fn=on_load,
            inputs=[chatbot, pending_interrupt_state, thread_id_state],
            outputs=[chatbot, pending_interrupt_state, thread_id_state],
        )

        # обычная отправка
        send_btn.click(
            fn=on_submit,
            inputs=[msg, chatbot, pending_interrupt_state, thread_id_state],
            outputs=[chatbot, pending_interrupt_state, thread_id_state],
        )

        msg.submit(
            fn=on_submit,
            inputs=[msg, chatbot, pending_interrupt_state, thread_id_state],
            outputs=[chatbot, pending_interrupt_state, thread_id_state],
        )

        # быстрые ответы на interrupt ("Да"/"Нет")
        yes_btn.click(
            fn=on_submit,
            inputs=[gr.State("Да"), chatbot, pending_interrupt_state, thread_id_state],
            outputs=[chatbot, pending_interrupt_state, thread_id_state],
        )

        no_btn.click(
            fn=on_submit,
            inputs=[gr.State("Нет"), chatbot, pending_interrupt_state, thread_id_state],
            outputs=[chatbot, pending_interrupt_state, thread_id_state],
        )

    return demo
