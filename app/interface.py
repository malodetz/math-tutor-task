# Interface
import uuid
import gradio as gr

from ..main_graph.main_graph import MathTutorGraph


class Interface:
    """
    Обёртка над Gradio-интерфейсом, которая принимает graph снаружи.
    """

    def __init__(self, graph: MathTutorGraph):
        self.graph = graph

    def on_submit(
        self,
        user_message: str,
        chat_history: list[dict], # "UI-state" для работы gr.ChatBot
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

        stream = self.graph.stream_events(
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
                # дописываем/обновляем последнее сообщение ассистента
                chat_history[-1]["content"] = answer

            # стримим обновления в Gradio
            yield chat_history, got_interrupt, thread_id

        # если граф вообще ничего не вернул
        if not assistant_started:
            chat_history = chat_history + [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": "(граф ничего не вернул)"},
            ]
            yield chat_history, got_interrupt, thread_id

    def on_load(
        self,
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

        init_stream = self.graph.stream_start(thread_id)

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

    def create_interface(self) -> gr.Blocks:
        with gr.Blocks() as demo:
            chatbot = gr.Chatbot(height=450, type="messages")
            msg = gr.Textbox(label="Введите задачу или ответ на interrupt")
            send_btn = gr.Button("▶ Отправить")

            with gr.Row():
                yes_btn = gr.Button("✅ Да")
                no_btn = gr.Button("❌ Нет")

            pending_interrupt_state = gr.State(False)
            thread_id_state = gr.State(str(uuid.uuid4()))

            # старт графа
            demo.load(
                fn=self.on_load,
                inputs=[chatbot, pending_interrupt_state, thread_id_state],
                outputs=[chatbot, pending_interrupt_state, thread_id_state],
            )

            # отправка сообщений
            send_btn.click(
                fn=self.on_submit,
                inputs=[msg, chatbot, pending_interrupt_state, thread_id_state],
                outputs=[chatbot, pending_interrupt_state, thread_id_state],
            )

            msg.submit(
                fn=self.on_submit,
                inputs=[msg, chatbot, pending_interrupt_state, thread_id_state],
                outputs=[chatbot, pending_interrupt_state, thread_id_state],
            )

            yes_btn.click(
                fn=self.on_submit,
                inputs=[gr.State("Да"), chatbot, pending_interrupt_state, thread_id_state],
                outputs=[chatbot, pending_interrupt_state, thread_id_state],
            )

            no_btn.click(
                fn=self.on_submit,
                inputs=[gr.State("Нет"), chatbot, pending_interrupt_state, thread_id_state],
                outputs=[chatbot, pending_interrupt_state, thread_id_state],
            )

        return demo
