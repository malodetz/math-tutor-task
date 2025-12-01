from pydantic import BaseModel
from typing import List, Literal
from ..state import ChatState
from langgraph.types import Command
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.graph import StateGraph, START, END

from ..tools import make_math_tool


def make_tool_node(tools):
    def tool_node(state: ChatState):
        """Performs the tool call"""
        tool_calls = state["messages"][-1].tool_calls
        tools_by_name = {tool.name: tool for tool in tools}
        
        result = []
        for tool_call in tool_calls:
            tool_name = tool_call["name"]
            tool = tools_by_name[tool_name]
            observation = tool.invoke(tool_call["args"])
            content = observation.content
            # content = '1. Сложи два числа. 2. Получи результат.'
            result.append(ToolMessage(content=content, tool_call_id=tool_call["id"]))

        if tool_name == 'math_solver':
            key = 'math_solution'

        if key in state:
            state.update({
                key: result
            })
        else:
            state[key] = result
        return state
    return tool_node


class Hints(BaseModel):
    hints: List[str]

def make_hint_node(model):
    def hint_node(state: ChatState):
        """ Provide hints corresponding to the problem. """
        system_prompt = """
            You are a helpful math tutor. Analyze the step-by-step solution to the math problem "
            "and generate concise and useful hints that help a student progress through each step. "
            "Focus on the logic or transformation used in each step without directly giving the answer. "
        """
        # "Each hint should correspond to one step of the solution and help the student reason their way forward.
        message = state['math_solution']
        input = [
            SystemMessage(
            content=system_prompt
            )
        ] + message
        llm_with_structured_output = model.with_structured_output(Hints)
        result = llm_with_structured_output.invoke(input)
        return {'hints': [result]}
    return hint_node

def make_main_node(model):
    def main_node(state: ChatState):
        messages = state['messages']
        output = model.invoke(
            [
            SystemMessage(
                content="""
                    You are a math tutor. You should route the recieved math problem to `math_solver` tool.
                    Do not try to solve the problem on your own
                """
            )
            ] + messages
        )
        return {'messages': [output]}
    return main_node

def should_continue(state: ChatState) -> Literal["tool", END]:
    """ Decide if we should continue the loop or stop based upon whether the LLM made a tool call"""
    messages = state["messages"]
    last_message = messages[-1]
    if last_message.tool_calls:
        return "tool"
    return END


class SolverSubgraph():
    def __init__(self, model1, model2):
        self.model1 = model1
        self.model2 = model2

    def build_graph(self):
        tools = [make_math_tool(self.model2)]
        model_with_tools = self.model1.bind_tools(tools, tool_choice='auto')

        agent_builder = StateGraph(ChatState)

        #agent_builder.add_node("supervisor", make_supervisor_node(model_with_tools), destinations=('main_node', ))
        agent_builder.add_node("tool", make_tool_node(tools))
        agent_builder.add_node("hint_node", make_hint_node(model_with_tools))
        agent_builder.add_node("main_node", make_main_node(model_with_tools))

        agent_builder.add_edge(START, "main_node")
        agent_builder.add_conditional_edges(
            "main_node",
            should_continue,
            ['tool', END]
        )
        agent_builder.add_edge('tool', 'hint_node')
        agent_builder.add_edge("hint_node", END)

        agent = agent_builder.compile()

        return agent
