from langgraph.graph import StateGraph
from .nodes import *
from .tools import make_math_tool

from ..base.base_graph import BaseGraph



class SolverSubgraph(BaseGraph):
    def __init__(self, model1, tool_system_prompt, model2=None):
        super().__init__(model1=model1, tool_system_prompt=tool_system_prompt, model2=model2)

    def build_graph(self):
        tools = [make_math_tool(self.model2, self.tool_system_prompt)]
        model_with_tools = self.model1.bind_tools(tools, tool_choice='auto')

        agent_builder = StateGraph(ChatState)

        agent_builder.add_node("tool", make_tool_node(tools))
        agent_builder.add_node("not_math_problem_node", not_math_problem_node)
        agent_builder.add_node("math_problem_node", math_problem_node)
        agent_builder.add_node("hint_node", make_hint_node(model_with_tools))
        agent_builder.add_node("main_node", make_main_node(model_with_tools))

        agent_builder.add_edge(START, "main_node")
        agent_builder.add_conditional_edges(
            "main_node",
            should_continue,
            ['tool', "not_math_problem_node"] # END
        )
        agent_builder.add_edge('tool', 'hint_node')
        agent_builder.add_edge("hint_node", "math_problem_node")

        agent = agent_builder.compile()

        return agent
