from langgraph.graph import StateGraph
from .nodes import *

from ..base.base_graph import BaseGraph



class NextHintSubgraph(BaseGraph):
    def __init__(self, model1=None):
        super().__init__(model1=model1)

    def build_graph(self,):
        builder = StateGraph(ChatState)
        
        explainer_node = make_explainer_node(self.model1)

        builder.add_node("output_node", output_node)
        builder.add_node("next_hint_node", next_hint_node, destinations=('output_node', 'human_approval'))
        builder.add_node("explainer_node", explainer_node)
        builder.add_node("route_to_explainer_cycle", route_to_explainer_cycle)
        builder.add_node("ask_first_confusion_node", ask_first_confusion_node)
        builder.add_node("ask_more_confusion_node", ask_more_confusion_node)
        builder.add_node("human_approval", human_approval, destinations=('next_hint_node', 'route_to_explainer_cycle'))
        builder.add_node("human_approval_2", human_approval_2, destinations=('next_hint_node', 'ask_more_confusion_node'))

        builder.set_entry_point("next_hint_node")
        #builder.add_edge("next_hint_node", "human_approval")
        #builder.add_edge("explainer_node", "human_approval_2")

        return builder.compile()