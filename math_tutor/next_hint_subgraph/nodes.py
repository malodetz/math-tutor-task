from typing import Literal
from langgraph.types import Command, interrupt
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langgraph.graph import END

from ..prompts import EXPLAINER_PROMPT
from ..main_graph.state import ChatState



EXPLAINER_TEMPLATE = ChatPromptTemplate([
    ("system", EXPLAINER_PROMPT),
    MessagesPlaceholder('messages')
])


def next_hint_node(state: ChatState) -> Command[Literal['output_node', 'is_hint_useful_node']]:
    """ """
    hints = state.get("hints", [])
    hints = hints[-1].hints
    hints_index = state.get("hints_index", 0)

    if hints_index >= len(hints):
        message = "⚠️ Все подсказки выданы. Присылайте следующую задачу"
        return Command(
            goto='output_node',
            update={'messages': [AIMessage(message)], "hints_index": hints_index}
        )

    message = f"💡 Подсказка номер {hints_index}: {hints[hints_index]}"
    prefix_message = "Отлично, тогда переходим к следующей подсказке!🎯" if hints_index > 0 else ""
    return Command(
        goto='is_hint_useful_node',
        update={
            'messages': [AIMessage(f"{prefix_message}\n\n{message}")],
            'hints_index': hints_index + 1
        }
    )
    
def is_hint_useful_node(state: ChatState) -> Command[Literal['next_hint_node', 'route_to_explainer_cycle']]:
    approval = interrupt({
        "question": "Эта подсказка тебе помогла?",
        "options": ["Да", "Нет"]
    })
    approval = approval.lower()

    if approval == 'Да':
        return Command(
            goto="next_hint_node"
        )
    return Command(goto='route_to_explainer_cycle')

def make_explainer_node(model):
    """Нода, которая подробно объясняет последнюю подсказку."""
    prompt_template = EXPLAINER_TEMPLATE
    explainer_chain = prompt_template | model

    def explainer_node(state: ChatState) -> Command[Literal['explain_more_or_next_hint_node']]:
        last_hint_index = state.get("hints_index", 0)
        hints = state.get("hints", [])
        hints = hints[-1].hints
        current_hint = hints[last_hint_index]

        math_solution = state.get("math_solution", "")

        hint_dialog = state.get('hint_dialog', [])

        llm_output = explainer_chain.invoke({
            "math_solution": math_solution,
            "current_hint": current_hint,
            "messages": hint_dialog,
        })

        return Command(
            goto='explain_more_or_next_hint_node',
            update={
                "hint_dialog": [llm_output],
                "messages": [llm_output]}
        )

    return explainer_node

def route_to_explainer_cycle(state: ChatState) -> Command[Literal['ask_first_confusion_node', 'explain_more_or_next_hint_node']]:
    hint_dialog = state.get("hint_dialog", [])
    if not hint_dialog:
        return Command(goto="ask_first_confusion_node")
    return Command(goto="explain_more_or_next_hint_node")

def ask_first_confusion_node(state: ChatState) -> Command[Literal['explainer_node']]:
    """Первый заход: студент ещё не получал объяснений по этой подсказке."""
    user_clarification = interrupt({
        "question": "Напиши, пожалуйста, что именно в подсказке тебе непонятно."
    })

    return Command(
        goto="explainer_node",
        update={
            "messages": [HumanMessage(content=user_clarification)],
            "hint_dialog": [HumanMessage(content=user_clarification)],
        }
    )

def explain_more_or_next_hint_node(state: ChatState) -> Command[Literal['next_hint_node', 'ask_more_confusion_node']]:
    """
    TODO: make validation to user answer
    """

    choice = interrupt({
        "question": "Как поступим дальше?",
        "options": ["1. Объяснить ещё раз", "2. Перейти к следующей подсказке"],
    })

    if choice == "2":
        return Command(
            goto="next_hint_node"
        )

    return Command(goto="ask_more_confusion_node")

def ask_more_confusion_node(state: ChatState) -> Command[Literal['explainer_node']]:
    new_confusion = interrupt({
        "question": "Опиши, пожалуйста, что всё ещё остаётся непонятным:"
    })

    return Command(
        goto="explainer_node",
        update={
            "messages": [HumanMessage(content=new_confusion)],
            "hint_dialog": [HumanMessage(content=new_confusion)],
        }
    )

def output_node(state: ChatState) -> Command[Literal[END]]:
    return Command(
        goto='wait_for_problem_node',
        graph=Command.PARENT,
        update={
            'hint_dialog': [],
            'hints': [],
            'hints_index': 0,
            'math_solution': ""
        }
    )
