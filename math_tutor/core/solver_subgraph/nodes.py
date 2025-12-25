from pydantic import BaseModel, Field
from typing import List, Literal
from langgraph.types import Command
from langchain_core.messages import SystemMessage, ToolMessage

from ..main_graph.state import ChatState
from ..prompts import HINT_SYSTEM_PROMPT, MAIN_SYSTEM_PROMPT



def make_tool_node(tools):
    def tool_node(state: ChatState):
        """Performs the tool call."""
        tool_calls = state["messages"][-1].tool_calls
        tools_by_name = {tool.name: tool for tool in tools}
        
        result = []
        for tool_call in tool_calls:
            tool_name = tool_call["name"]
            tool = tools_by_name[tool_name]
            observation = tool.invoke(tool_call["args"])
            if hasattr(observation, "content"):
                content = observation.content
            elif hasattr(observation, "model_dump_json"):
                content = observation.model_dump_json()
            else:
                content = str(observation)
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
    hints: List[str] = Field(
        description="List of textual hints corresponding to the steps of the solution."
    )

def make_hint_node(model):
    def hint_node(state: ChatState):
        """Provide hints corresponding to the problem."""
        system_prompt = HINT_SYSTEM_PROMPT
        message = state['math_solution']
        input = [SystemMessage(content=system_prompt)] + message
        llm_with_structured_output = model.with_structured_output(Hints)
        result = llm_with_structured_output.invoke(input)
        return {'hints': [result]}
    return hint_node

def make_main_node(model):
    def main_node(state: ChatState):
        """The main LLM agent inside the SOLVER_SUBGRAPH: decides whether to call math_solver and generates the model’s response."""
        system_prompt = MAIN_SYSTEM_PROMPT
        messages = state['messages'] # т.к. после каждой задачи история обнуляется, можно подавать все `messages`
        input = [SystemMessage(content=system_prompt)] + messages
        output = model.invoke(input)
        return {'messages': [output]}
    return main_node

def should_continue(state: ChatState) -> Literal["tool", "not_math_problem_node"]:
    """Decide if we should continue the loop or stop based upon whether the LLM made a tool call."""
    messages = state["messages"]
    last_message = messages[-1]
    if last_message.tool_calls:
        return "tool"
    return "not_math_problem_node"

def not_math_problem_node(state: ChatState):
    return Command(
        goto='wait_for_problem_node',
        graph=Command.PARENT
    )

def math_problem_node(state: ChatState):
    return Command(
        goto='ask_mode_node',
        graph=Command.PARENT,
        update=dict(state) # looks kind of strange
    )
