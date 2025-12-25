from langgraph.graph import StateGraph

from .state import ChatState
from .nodes import (
    wait_for_problem_node,
    ask_mode_node,
    full_solution_node,
    solution_questions_node,
    make_solution_explainer_node,
)
from ..solver_subgraph.graph import SolverSubgraph
from ..next_hint_subgraph.graph import NextHintSubgraph
from ..base.base_graph import BaseGraph



class MathTutorGraph(BaseGraph):
    def __init__(self, model1, tool_system_prompt=None, model2=None):
        show_nodes = {
            "next_hint_node",
            "full_solution_node",
            "explainer_node",
            "ask_mode_node",
            "main_node",
            "solution_explainer_node",
            "solution_questions_node",
        }
        super().__init__(model1=model1, tool_system_prompt=tool_system_prompt, model2=model2, show_nodes=show_nodes)

    def build_graph(self):
        graph_builder = StateGraph(ChatState)
        solver_subgraph = SolverSubgraph(self.model1, self.tool_system_prompt, self.model2).build_graph()
        next_hint_subgraph = NextHintSubgraph(self.model1).build_graph()
        solution_explainer_node = make_solution_explainer_node(self.model1)

        graph_builder.add_node("wait_for_problem_node", wait_for_problem_node,
                               destinations=('solver_subgraph', 'wait_for_problem_node'))
        graph_builder.add_node("ask_mode_node", ask_mode_node,
                               destinations=('next_hint_subgraph', 'full_solution_node', 'ask_mode_node'))
        graph_builder.add_node("solver_subgraph", solver_subgraph,
                               destinations=('wait_for_problem_node', 'ask_mode_node'))
        graph_builder.add_node("next_hint_subgraph", next_hint_subgraph)
        graph_builder.add_node("full_solution_node", full_solution_node)
        graph_builder.add_node("solution_questions_node", solution_questions_node,
                               destinations=('solution_explainer_node', 'wait_for_problem_node'))
        graph_builder.add_node("solution_explainer_node", solution_explainer_node,
                               destinations=('solution_questions_node',))
        
        graph_builder.set_entry_point('wait_for_problem_node')
        graph_builder.add_edge('wait_for_problem_node', 'solver_subgraph')
        graph_builder.add_edge('next_hint_subgraph', 'wait_for_problem_node')
        graph_builder.add_edge('full_solution_node', 'solution_questions_node')
        graph_builder.add_edge('solution_explainer_node', 'solution_questions_node')

        compiled = graph_builder.compile(checkpointer=self.checkpointer)
        return compiled
