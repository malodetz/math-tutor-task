from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command, interrupt
from langchain_core.prompts import ChatPromptTemplate

from .state import ChatState
from ..utils.utils import upgrade_inline_latex
from ..prompts import SOLUTION_EXPLAINER_PROMPT



def wait_for_problem_node(state: ChatState) -> Command:
    """Requests a new problem from the user and passes it to the solver subgraph."""
    problem = interrupt({
        "question": "✏️ Пришли следующую задачу по математике."
    })
    problem = upgrade_inline_latex(problem)
    return Command(
        goto="solver_subgraph",
        update={"messages": [HumanMessage(content=problem)]}
    )
    
def ask_mode_node(state: ChatState) -> Command:
    """Asks in which mode the solution should be provided: with hints or as a full solution immediately."""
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

def full_solution_node(state: ChatState) -> Command:
    """Sends the full solution and asks for follow-up questions."""
    math_solution = state['math_solution'][0].content
    math_solution = upgrade_inline_latex(math_solution)
    message = f"Полное решение:\n\n{math_solution}\n\nЕсть ли вопросы по решению?"
    return Command(
        update={'messages': [AIMessage(message)],},
        goto='solution_questions_node'
    )


def solution_questions_node(state: ChatState) -> Command:
    """Handles user's questions about the full solution."""
    user_question = interrupt({
        "question": "Есть ли вопросы по решению? Напиши их (или ответь 'нет')."
    })

    if str(user_question).strip().lower() in {"нет", "no", "none"}:
        return Command(
            goto='wait_for_problem_node',
            update={'messages': [AIMessage("Отлично! Пришли следующую задачу.")]}
        )

    return Command(
        goto='solution_explainer_node',
        update={
            'messages': [AIMessage("Давай разберём твой вопрос по решению.")],
            'solution_questions': [user_question],
        }
    )


def make_solution_explainer_node(model):
    prompt_template = ChatPromptTemplate.from_template(SOLUTION_EXPLAINER_PROMPT)
    chain = prompt_template | model

    def solution_explainer_node(state: ChatState) -> Command:
        math_solution = state['math_solution'][0].content
        student_question = state.get('solution_questions', [])[-1]
        response = chain.invoke({
            "math_solution": math_solution,
            "student_question": student_question,
        })
        return Command(
            goto='solution_questions_node',
            update={
                "messages": [response],
            }
        )

    return solution_explainer_node
