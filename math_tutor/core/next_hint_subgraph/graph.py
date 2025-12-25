from langgraph.graph import StateGraph

from .nodes import *
from ..base.base_graph import BaseGraph



class NextHintSubgraph(BaseGraph):
    def __init__(self, model1):
        super().__init__(model1=model1)

    def build_graph(self,):
        graph_builder = StateGraph(ChatState)

        explainer_node = make_explainer_node(self.model1)
        next_hint = make_next_hint_node(self.model1)
        evaluate_answer = make_evaluate_answer_node(self.model1)

        graph_builder.add_node("output_node", output_node)
        graph_builder.add_node("next_hint_node", next_hint, destinations=('output_node', 'evaluate_answer_node'))
        graph_builder.add_node("evaluate_answer_node", evaluate_answer,
                               destinations=('next_hint_node', 'route_to_explainer_cycle'))
        graph_builder.add_node("explainer_node", explainer_node)
        graph_builder.add_node("route_to_explainer_cycle", route_to_explainer_cycle,
                               destinations=('ask_first_confusion_node', 'explain_more_or_next_hint_node'))
        graph_builder.add_node("ask_first_confusion_node", ask_first_confusion_node)
        graph_builder.add_node("ask_more_confusion_node", ask_more_confusion_node)
        graph_builder.add_node("explain_more_or_next_hint_node", explain_more_or_next_hint_node,
                               destinations=('next_hint_node', 'ask_more_confusion_node'))

        graph_builder.set_entry_point("next_hint_node")
        graph_builder.add_edge('explainer_node', 'explain_more_or_next_hint_node')
        graph_builder.add_edge('ask_first_confusion_node', 'explainer_node')
        graph_builder.add_edge('ask_more_confusion_node', 'explainer_node')

        return graph_builder.compile()
