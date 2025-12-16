import json
import httpx
import gradio as gr
import uuid



class InterfaceHTTP:
    """Gradio as UI wrapper over fastapi app"""

    def __init__(self, api_base_url: str):
        self.api_base_url = api_base_url.rstrip("/")

    def stream_answer(self, payload: dict):
        """Sends a streaming POST request to the /chat_stream endpoint and yields parsed JSON chunks."""
        post_url = f"{self.api_base_url}/chat_stream"

        with httpx.Client(timeout=None) as client:
            with client.stream("POST", post_url, json=payload) as response:
                for line in response.iter_lines():
                    if not line:
                        continue
                    json_chunk = json.loads(line)
                    yield json_chunk

    def on_submit(self, user_message: str, chat_history: list[dict], pending_interrupt: bool, thread_id: str):
        """Handles user message submission, proxies it to the API, and streams the answer into the chat history."""
        payload = {
            "user_message": user_message,
            "thread_id": thread_id,
            "pending_interrupt": pending_interrupt,
            "is_start": False,
        }

        assistant_started = False
        got_interrupt_flag = False

        for event in self.stream_answer(payload):
            answer = event["answer"]
            got_interrupt_flag = event["got_interrupt"]

            if not assistant_started:
                chat_history = chat_history + [
                    {"role": "user", "content": user_message},
                    {"role": "assistant", "content": answer},
                ]
                assistant_started = True
            else:
                chat_history[-1]["content"] = answer

            yield chat_history, got_interrupt_flag, thread_id

        if not assistant_started:
            chat_history = chat_history + [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": "(сервер ничего не вернул)"},
            ]
            yield chat_history, got_interrupt_flag, thread_id

    def on_load(self, chat_history: list[dict], pending_interrupt: bool, thread_id: str,):
        """Initializes the chat on page load by sending a start request to the API and streaming the first answer."""
        # если по какой-то причине история уже есть — ничего не делаем
        if chat_history:
            return chat_history, pending_interrupt, thread_id

        payload = {
            "user_message": None,
            "thread_id": thread_id,
            "pending_interrupt": False,
            "is_start": True,
        }

        answer = None
        got_interrupt_flag = False

        for event in self.stream_answer(payload):
            answer = event["answer"]
            got_interrupt_flag = event["got_interrupt"]

        if answer is not None:
            chat_history = chat_history + [
                {"role": "assistant", "content": answer}
            ]

        pending_interrupt = got_interrupt_flag  # True — ждём ввод задачи

        return chat_history, pending_interrupt, thread_id

    def create_interface(self) -> gr.Blocks:
        # TODO: add `latext_delimeters`` for correct rendering of latex
        with gr.Blocks() as demo:
            chatbot = gr.Chatbot(height=450, type="messages")
            textbox = gr.Textbox(label="Введите задачу или ответ на interrupt")
            send_btn = gr.Button("▶ Отправить")

            with gr.Row():
                yes_btn = gr.Button("✅ Да")
                no_btn = gr.Button("❌ Нет")

            pending_interrupt_state = gr.State(False)
            thread_id_state = gr.State(str(uuid.uuid4()))

            # автозагрузка: дергаем /chat_stream с is_start=True
            demo.load(
                fn=self.on_load,
                inputs=[chatbot, pending_interrupt_state, thread_id_state],
                outputs=[chatbot, pending_interrupt_state, thread_id_state],
            )

            # обычная отправка
            send_btn.click(
                fn=self.on_submit,
                inputs=[textbox, chatbot, pending_interrupt_state, thread_id_state],
                outputs=[chatbot, pending_interrupt_state, thread_id_state],
            )

            textbox.submit(
                fn=self.on_submit,
                inputs=[textbox, chatbot, pending_interrupt_state, thread_id_state],
                outputs=[chatbot, pending_interrupt_state, thread_id_state],
            )

            # быстрые ответы "Да"/"Нет" на interrupt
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