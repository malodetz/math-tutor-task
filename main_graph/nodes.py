from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command, interrupt
from ..state import ChatState

from langchain_core.messages import SystemMessage

from pydantic import BaseModel
from typing import Literal


# def make_validate_problem_node(llm):
#     """
#     LLM-классификатор как supervisor:
#     решает, идти ли в solver_subgraph или вернуть юзера обратно
#     к wait_for_problem_node.
#     """

#     SYSTEM_PROMPT = """
#     You are a strict router for a math tutor.
#     Your task is to decide where to route the user's last message.

#     Return a JSON object with a single field `next`.

#     Possible values:
#     - "solver_subgraph" — if the message contains a math problem or a question that
#     requires math reasoning, calculations, equations, inequalities, geometry,
#     word problems with numbers, etc.

#     - "wait_for_problem_node" — if the message is NOT a math problem
#     (chitchat, general questions without calculations, greetings, etc.).
#     """

#     class ProblemRoute(BaseModel):
#         next: Literal["solver_subgraph", "wait_for_problem_node"]

#     def validate_problem_node(state: ChatState) -> Command[Literal["solver_subgraph", "wait_for_problem_node"]]:
        
#         # если юзер ничего не отправил
#         messages = state.get("messages", [])
#         if not messages:
#             return Command(goto="wait_for_problem_node")

#         last_message = messages[-1]

#         classifier_llm = llm.with_structured_output(ProblemRoute)
#         route = classifier_llm.invoke([
#             SystemMessage(content=SYSTEM_PROMPT),
#             last_message,
#         ])

#         goto = route.next

#         if goto == "wait_for_problem_node":
#             warning = (
#                 "Сейчас я могу помогать только с **математическими задачами**...\n\n"
#             )
#             return Command(
#                 goto="wait_for_problem_node",
#                 update={
#                     "messages": [AIMessage(content=warning)]
#                 },
#             )

#         return Command(goto="solver_subgraph")

#     return validate_problem_node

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
    print('inside_ask_mode_node', state.get('hints'))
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
    
def full_solution_node(state: ChatState):
    message = f"Полное решение:\n{state['math_solution']}"
    return Command(
        update={'messages': [AIMessage(message)],},
        goto='wait_for_problem_node'
    )
    
def math_problem_node(state: ChatState):
    return Command(
        goto='ask_mode_node',
        # graph=Command.PARENT
    )
