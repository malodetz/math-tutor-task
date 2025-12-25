from typing import Literal
from langgraph.types import Command, interrupt
from langgraph.graph import END
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from pydantic import BaseModel, Field

from ..prompts import (
    EXPLAINER_PROMPT,
    GUIDING_QUESTION_PROMPT,
    EVALUATE_ANSWER_PROMPT,
)
from ..main_graph.state import ChatState
from ..utils.utils import upgrade_inline_latex



EXPLAINER_TEMPLATE = ChatPromptTemplate([
    ("system", EXPLAINER_PROMPT),
    MessagesPlaceholder('messages')
])

GUIDING_QUESTION_TEMPLATE = ChatPromptTemplate.from_template(GUIDING_QUESTION_PROMPT)
EVALUATE_ANSWER_TEMPLATE = ChatPromptTemplate.from_template(EVALUATE_ANSWER_PROMPT)


class EvaluateAnswer(BaseModel):
    is_correct: bool = Field(description="Whether the student's answer is correct.")
    tutor_reply: str = Field(description="Tutor feedback for the student.")


def make_next_hint_node(model):
    """Creates a node that provides the next hint along with a guiding question."""
    question_chain = GUIDING_QUESTION_TEMPLATE | model

    def next_hint_node(state: ChatState) -> Command[Literal['output_node', 'evaluate_answer_node']]:
        hints = state.get("hints", [])
        hints = hints[-1].hints if hints else []
        hints_index = state.get("hints_index", 0)

        if hints_index >= len(hints):
            message = "⚠️ Все подсказки выданы. Присылайте следующую задачу"
            return Command(
                goto='output_node',
                update={'messages': [AIMessage(message)], "hints_index": hints_index}
            )

        current_hint = upgrade_inline_latex(hints[hints_index])
        question = question_chain.invoke({"hint": current_hint}).content

        message = f"💡 Подсказка номер {hints_index + 1}: {current_hint}\n\n❓ Вопрос: {question}"
        prefix_message = "Отлично, давай посмотрим, понял ли ты предыдущую подсказку.🎯" if hints_index > 0 else ""
        return Command(
            goto='evaluate_answer_node',
            update={
                'messages': [AIMessage(f"{prefix_message}\n\n{message}")],
                'current_hint': current_hint,
            }
        )

    return next_hint_node


def make_evaluate_answer_node(model):
    """Creates a node that evaluates student's answer to the guiding question."""
    eval_chain = EVALUATE_ANSWER_TEMPLATE | model.with_structured_output(EvaluateAnswer)

    def _extract_math_solution(state: ChatState) -> str:
        math_solution = state.get("math_solution", "")
        if isinstance(math_solution, list) and math_solution:
            last = math_solution[-1]
            if hasattr(last, "content"):
                return str(last.content)
        return str(math_solution or "")

    def evaluate_answer_node(state: ChatState) -> Command[Literal['next_hint_node', 'route_to_explainer_cycle']]:
        student_answer = interrupt({
            "question": "Напиши, пожалуйста, свой ответ на вопрос по подсказке:"
        })

        hints_index = state.get("hints_index", 0)
        current_hint = state.get("current_hint", "")
        math_solution = _extract_math_solution(state)

        evaluation = eval_chain.invoke({
            "hint": current_hint,
            "student_answer": student_answer,
            "math_solution": math_solution,
        })

        feedback_message = AIMessage(content=evaluation.tutor_reply)

        if evaluation.is_correct:
            return Command(
                goto="next_hint_node",
                update={
                    "messages": [feedback_message],
                    "hints_index": hints_index + 1,
                    "hint_dialog": [],
                }
            )

        # incorrect answer: keep working with current hint, reuse explainer cycle
        return Command(
            goto='route_to_explainer_cycle',
            update={
                "messages": [HumanMessage(content=student_answer), feedback_message],
                "hint_dialog": [
                    HumanMessage(content=student_answer),
                    feedback_message,
                ],
                "hints_index": hints_index,
            }
        )

    return evaluate_answer_node

def make_explainer_node(model):
    """A node that provides a detailed explanation of the latest hint."""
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
    """An auxiliary node used to avoid placing two interrupts inside a single node.
    It routes the graph either to the initial clarification request or to the continuation of the explanation cycle.
    """
    hint_dialog = state.get("hint_dialog", [])
    if not hint_dialog:
        return Command(goto="ask_first_confusion_node")
    return Command(goto="explain_more_or_next_hint_node")

def ask_first_confusion_node(state: ChatState) -> Command[Literal['explainer_node']]:
    """The first pass: the student has not yet received any explanations for this hint."""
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
    """Asks whether the student needs further explanation of the hint or whether it’s time to move on to the next one."""
    # TODO: make validation to user answer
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
    """Captures the student's additional question about what still remains unclear."""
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
    """An auxiliary node used to reset the state."""
    return Command(
        goto='wait_for_problem_node',
        graph=Command.PARENT,
        update={
            'hint_dialog': [],
            'hints': [],
            'hints_index': 0,
            'math_solution': "",
            'current_hint': "",
        }
    )
