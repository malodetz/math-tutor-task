from langgraph.graph import StateGraph
from langchain_core.messages import HumanMessage
from ..state import ChatState
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from .nodes import wait_for_problem_node, ask_mode_node, full_solution_node
from ..solver_subgraph.graph import SolverSubgraph
from ..next_hint_subgraph.graph import NextHintSubgraph

from langchain_core.messages import AIMessage, HumanMessage



class MathTutorGraph:
    def __init__(
        self,
        model1=None,
        model2=None,
    ):
        self.model1 = model1
        self.model2 = model2
        self.checkpointer = InMemorySaver()

        self.graph = self.build_graph()

        self.show_nodes = {"next_hint_node", "full_solution_node", 'explainer_node', 'ask_mode_node', 'main_node'}
        self._seen_interrupt_ids_by_thread: dict[str, set[str]] = {}

    def build_graph(self):
        """
        """
        graph_builder = StateGraph(ChatState)
        solver_subgraph = SolverSubgraph(self.model1, self.model2).build_graph()
        next_hint_subgraph = NextHintSubgraph(self.model1, self.model2).build_graph()

        #graph_builder.add_node("make_validate_problem_node", make_validate_problem_node(self.model1), destinations=('wait_for_problem_node', 'solver_subgraph'))
        graph_builder.add_node("wait_for_problem_node", wait_for_problem_node, destinations=('solver_subgraph', 'wait_for_problem_node'))
        graph_builder.add_node("ask_mode_node", ask_mode_node, destinations=('next_hint_subgraph', 'full_solution_node', 'ask_mode_node'))
        graph_builder.add_node("solver_subgraph", solver_subgraph, destinations=('wait_for_problem_node', 'ask_mode_node'))
        graph_builder.add_node("next_hint_subgraph", next_hint_subgraph)
        graph_builder.add_node("full_solution_node", full_solution_node)
        
        graph_builder.set_entry_point('wait_for_problem_node')
        #graph_builder.add_edge('wait_for_problem_node', 'make_validate_problem_node')
        graph_builder.add_edge('wait_for_problem_node', 'solver_subgraph')
        #graph_builder.add_edge('solver_subgraph', 'ask_mode_node')
        graph_builder.add_edge('next_hint_subgraph', 'wait_for_problem_node')
        graph_builder.add_edge('full_solution_node', 'wait_for_problem_node')

        compiled = graph_builder.compile(checkpointer=self.checkpointer)
        return compiled

    def stream_start(self, thread_id: str = "1"):
        """
        Запускает граф «с нуля»:
        отправляет пустой dict {}, чтобы сработал первый interrupt
        (wait_for_problem_node) и вернулся вопрос
        про новую задачу.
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
        Стриминг ОТВЕТА графа на сообщение пользователя.
        (как мы обсуждали раньше, без chat_history внутри класса)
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
        Внутренний помощник: общая логика стриминга для
        старта (пустой dict) и обычных шагов (сообщение пользователя).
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
                    # print('u', update_values)
                    # print('id', id_)
                    # print('seen_interrupt_ids', seen_interrupt_ids)
                    if id_ in seen_interrupt_ids:
                        continue
                    seen_interrupt_ids.add(id_)

                    text = "\n\n" + (question or "")
                    if options:
                        text += "\n\n" + "\n".join(options)

                    answer_buffer += text

                if node_name in self.show_nodes and update_values is not None and "messages" in update_values:
                    msg = update_values["messages"][-1]
                    if isinstance(msg, AIMessage):
                        text = msg.content
                        answer_buffer += "\n\n" + text

        yield {
            "answer": answer_buffer,
            "got_interrupt": got_interrupt,
        }

        # если вообще ничего не пришло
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
