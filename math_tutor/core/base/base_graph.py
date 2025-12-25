from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from ..utils.utils import to_list
from ..prompts import TOOL_SYSTEM_PROMPTS, DEFAULT_TOOL_SYSTEM_PROMPT_KEY



class BaseGraph:
    """
    Base class for building langraph conversational graphs
    """
    def __init__(self, model1, tool_system_prompt=None, model2=None, show_nodes=None):
        self.model1 = model1
        self.model2 = model2 or self.model1
        self.tool_system_prompt = self._resolve_tool_system_prompt(tool_system_prompt)
        self.show_nodes = set(show_nodes or [])
        self.checkpointer = InMemorySaver()

        self.graph = self.build_graph()

        self._seen_interrupt_ids_by_thread: dict[str, set[str]] = {}
        
    def _resolve_tool_system_prompt(self, tool_system_prompt):
        if tool_system_prompt is None:
            return TOOL_SYSTEM_PROMPTS[DEFAULT_TOOL_SYSTEM_PROMPT_KEY]

        if isinstance(tool_system_prompt, str) and tool_system_prompt in TOOL_SYSTEM_PROMPTS:
            return TOOL_SYSTEM_PROMPTS[tool_system_prompt]

        return tool_system_prompt

    def build_graph(self):
        raise NotImplementedError

    def stream_start(self, thread_id: str, callbacks=None):
        """Starts the graph from scratch: sends an empty dict {} so that the first interrupt triggers
        and the question about a new problem is returned.
        """
        inp = {}
        for event in self._stream_from_input(inp, thread_id, callbacks=callbacks):
            yield event

    def stream_events(
        self,
        user_message: str,
        pending_interrupt: bool,
        thread_id: str,
        stream_mode=['updates'],
        callbacks=None
    ):
        """Streams the graph’s response to the user's message."""
        if pending_interrupt:
            inp = Command(resume=user_message)
        else:
            inp = {"messages": [HumanMessage(user_message)]}

        for event in self._stream_from_input(inp, thread_id, stream_mode=stream_mode, callbacks=callbacks):
            yield event

    def _get_seen_interrupt_ids(self, thread_id: str) -> set[str]:
        """Returns (and, if necessary, creates) the set of interrupt IDs for the given thread_id."""
        if thread_id not in self._seen_interrupt_ids_by_thread:
            self._seen_interrupt_ids_by_thread[thread_id] = set()
        return self._seen_interrupt_ids_by_thread[thread_id]

    def _stream_from_input(self, inp, thread_id: str, stream_mode=['updates'], callbacks=None):
        # TODO: make 'messages' streaming
        got_interrupt = False
        answer_buffer = ""

        config = self.create_config(thread_id, callbacks=callbacks)
        seen_interrupt_ids = self._get_seen_interrupt_ids(thread_id)

        for _, mode, chunk in self.graph.stream(
            inp,
            subgraphs=True,
            config=config,
            stream_mode=stream_mode,
        ):
            if isinstance(chunk, dict):
                got_interrupt = bool((chunk or {}).get("__interrupt__", False))

            if mode == 'updates':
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

            elif mode == 'messages':
                node_name = None
                msg_chunk = chunk
                if isinstance(chunk, tuple) and len(chunk) == 2:
                    node_name, msg_chunk = chunk

                # skip nodes we do not want to show
                if node_name is not None and self.show_nodes and node_name not in self.show_nodes:
                    continue

                content = None
                if hasattr(msg_chunk, "content"):
                    content = msg_chunk.content
                elif isinstance(msg_chunk, str):
                    content = msg_chunk

                if content:
                    if isinstance(content, list):
                        content = "".join([part for part in content if isinstance(part, str)])
                    answer_buffer += str(content)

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
    def create_config(thread_id, callbacks=None):
        callbacks = to_list(callbacks) if callbacks is not None else callbacks
        config = {"configurable": {"thread_id": thread_id}}
        if callbacks is not None:
            config = {**config, 'callbacks': callbacks}
        return config

    def get_state(self, thread_id, subgraphs=True):
        config = self.create_config(thread_id)
        snapshot = self.graph.get_state(config=config, subgraphs=subgraphs)
        return snapshot.values

    def draw_graph(self, xray=True, **kwargs):
        from IPython.display import Image, display
        display(Image(self.graph.get_graph(xray=xray).draw_mermaid_png()), **kwargs)
