from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command, interrupt
from .state import ChatState

from langchain_core.messages import SystemMessage

from pydantic import BaseModel
from typing import Literal



def wait_for_problem_node(state: ChatState) -> Command:
    problem = interrupt({
        "question": "✏️ Пришли следующую задачу по математике."
    })

    if problem.strip().lower() in {"q", "quit", "exit"}:
        return Command(goto="wait_for_problem_node")

    return Command(
        goto="solver_subgraph",
        update={"messages": [HumanMessage(content=problem)]}
    )
    
def ask_mode_node(state: ChatState) -> Command:
    mode_choice = interrupt({
        "question": "Как ты хочешь решить задачу?",
        "options": [
            "1. С подсказками",
            "2. Выдать сразу полное решение"
        ]
    })

    choice = str(mode_choice).strip()

    if choice == '1':
        return Command(
            goto='next_hint_subgraph',
            update={
                'messages': [AIMessage(content='🟢 Выбран подсказочный режим')]
            }
        )

    elif choice == '2':
        return Command(
            goto='full_solution_node',
            update={
                'messages': [AIMessage(content='⚪️ Выдано полное решение без подсказок')]
            }
        )

    # сюда попадаем только если ввёл не 1 и не 2
    return Command(
        goto='ask_mode_node',
        update={
            'messages': [
                AIMessage(
                    content="Пожалуйста, выбери вариант **1** или **2** 🙂"
                )
            ]
        },
    )

import re
_single_dollar_pattern = re.compile(
    r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)"
)
def _upgrade_inline_latex(text: str) -> str:
    return _single_dollar_pattern.sub(r"$$\1$$", text)

def full_solution_node(state: ChatState):
    math_solution = state['math_solution'][0].content
    math_solution = _upgrade_inline_latex(math_solution)
    message = f"Полное решение:\n\n{math_solution}"
    return Command(
        update={'messages': [AIMessage(message)],},
        goto='wait_for_problem_node'
    )
