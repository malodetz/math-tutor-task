from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command


class BaseGraph:
    """
    Base class for building langraph conversational graphs
    """

    def __init__(self, model1=None, model2=None, show_nodes=None):
        self.model1 = model1
        self.model2 = model2
        self.show_nodes = set(show_nodes or [])
        self.checkpointer = InMemorySaver()

        self.graph = self.build_graph()

        self._seen_interrupt_ids_by_thread: dict[str, set[str]] = {}

    def build_graph(self):
        raise NotImplementedError

    def stream_start(self, thread_id: str = "1"):
        """
        Запускает граф «с нуля»: отправляет пустой dict {}, чтобы сработал
        первый interrupt и вернулся вопрос про новую задачу.
        """

        inp = {}
        for event in self._stream_from_input(inp, thread_id):
            yield event

    def stream_events(
        self,
        user_message: str,
        pending_interrupt: bool,
        thread_id: str = "1",
    ):
        """
        Стриминг ответа графа на сообщение пользователя.
        """

        if pending_interrupt:
            inp = Command(resume=user_message)
        else:
            inp = {"messages": [HumanMessage(user_message)]}

        for event in self._stream_from_input(inp, thread_id):
            yield event

    def _get_seen_interrupt_ids(self, thread_id: str) -> set[str]:
        """
        Возвращает (и при необходимости создаёт) множество id interrupt'ов
        для данного thread_id.
        """

        if thread_id not in self._seen_interrupt_ids_by_thread:
            self._seen_interrupt_ids_by_thread[thread_id] = set()
        return self._seen_interrupt_ids_by_thread[thread_id]

    def _stream_from_input(self, inp, thread_id: str):
        """
        Общая логика стриминга для старта (пустой dict) и обычных шагов
        (сообщение пользователя).
        """

        got_interrupt = False
        answer_buffer = ""

        config = {"configurable": {"thread_id": thread_id}}
        seen_interrupt_ids = self._get_seen_interrupt_ids(thread_id)

        for _, mode, chunk in self.graph.stream(
            inp,
            subgraphs=True,
            config=config,
            stream_mode=["updates"],
        ):
            got_interrupt = bool((chunk or {}).get("__interrupt__", False))

            for node_name, update_values in chunk.items():
                if node_name == "__interrupt__":
                    interrupt = update_values[0]
                    interrupt_value = interrupt.value
                    question = interrupt_value.get("question")
                    options = interrupt_value.get("options")
                    id_ = interrupt.id
                    if id_ in seen_interrupt_ids:
                        continue
                    seen_interrupt_ids.add(id_)

                    text = "\n\n" + (question or "")
                    if options:
                        text += "\n\n" + "\n".join(options)

                    answer_buffer += text

                if (
                    node_name in self.show_nodes
                    and update_values is not None
                    and "messages" in update_values
                ):
                    msg = update_values["messages"][-1]
                    if isinstance(msg, AIMessage):
                        text = msg.content
                        answer_buffer += "\n\n" + text

        yield {
            "answer": answer_buffer,
            "got_interrupt": got_interrupt,
        }

        if not answer_buffer:
            answer_buffer = "(граф ничего не вернул)"
            yield {
                "answer": answer_buffer,
                "got_interrupt": got_interrupt,
            }

    def astream_events(self,):
        pass

    @staticmethod
    def create_config(thread_id):
        config = {"configurable": {"thread_id": thread_id}}
        return config

    def get_state(self, thread_id, subgraphs=True):
        config = self.create_config(thread_id)
        snapshot = self.graph.get_state(config=config, subgraphs=subgraphs)
        return snapshot.values

    def draw_graph(self, ):
        pass
