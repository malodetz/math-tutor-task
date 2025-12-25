from langgraph.graph.message import add_messages
from typing import TypedDict, Annotated



class ChatState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    math_solution: str                  
    hints_index: int
    hints: list
    hint_dialog: Annotated[list, add_messages]
    solution_questions: list
