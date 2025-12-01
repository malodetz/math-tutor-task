from ..state import ChatState
from typing import Literal
from langgraph.types import Command, interrupt
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import StateGraph
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


def next_hint_node(state: ChatState) -> Command[Literal['output_node', 'human_approval']]:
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
        goto='human_approval',
        update={
            'messages': [AIMessage(f"{prefix_message}\n{message}")],
            'hints_index': hints_index + 1
        }
    )
    
def human_approval(state: ChatState) -> Command:
    approval = interrupt({
        "question": f"Эта подсказка тебе помогла?",
        "options": ["Да", "Нет"]
    })
    if approval == 'Да':
        return Command(
            goto="next_hint_node"
        )
    return Command(goto='route_to_explainer_cycle')

def make_explainer_node(model):
    """Нода, которая подробно объясняет последнюю подсказку с помощью LLM и ChatPromptTemplate."""

    # 1) Описываем системный промпт через ChatPromptTemplate
    explainer_prompt = ChatPromptTemplate.from_messages([
        ("system", 
            """
            `Ты — терпеливый преподаватель математики.

            Студент уже получил подсказку, но она оказалась ему непонятной.
            Твоя задача — ПОДРОБНО объяснить именно эту подсказку простым и понятным языком.

            Правила:
            - Объясни, что означает подсказка, по шагам.
            - Покажи, какие именно операции или преобразования нужно сделать.
            - Разбей объяснение на логичные маленькие шаги.
            - НЕ раскрывай полный ответ к задаче, только помоги сделать СЛЕДУЮЩИЙ шаг.
            - Если студент написал, что именно ему непонятно, сначала ответь именно на это.
            - Отвечай на том же языке, на котором писал студент (если он писал по-русски — по-русски).

            Контекст для тебя (можешь использовать его при объяснении):

            Полное решение (НЕ показывай его целиком студенту):
            {math_solution}

            Подсказка, которую нужно объяснить: `{current_hint}`
            """.strip()),
            MessagesPlaceholder('messages')
    ])
    explainer_chain = explainer_prompt | model

    def explainer_node(state: ChatState):
        last_hint_index = state.get("hints_index", 0)
        hints = state.get("hints", [])
        hints = hints[-1].hints
        current_hint = hints[last_hint_index]

        math_solution = state.get("math_solution", "")

        hint_dialog = state.get('hint_dialog', [])

        # llm_output = explainer_chain.invoke({
        #     "math_solution": math_solution,
        #     "current_hint": current_hint,
        #     "messages": hint_dialog,
        # })
        llm_output = AIMessage('ОБЪЯСНЯЮ')
        return Command(
            goto='human_approval_2',
            update={
                "hint_dialog": [llm_output],
                "messages": [llm_output]}
        )

    return explainer_node

def route_to_explainer_cycle(state):
    hint_dialog = state.get("hint_dialog", [])
    if not hint_dialog:
        return Command(goto="ask_first_confusion_node")
    return Command(goto="human_approval_2")

def ask_first_confusion_node(state):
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

def human_approval_2(state):
    """
    Нода цикла объяснений:
    - показывает последнее объяснение
    - спрашивает, что делать дальше
    """
    hint_dialog = state.get('hint_dialog', [])
    # сюда мы попадаем только если hint_dialog уже не пустой

    last_explanation = hint_dialog[-1].content

    choice = interrupt({
        "question": "Как поступим дальше?",
        "explanations": last_explanation,
        "options": ["1. Объяснить ещё раз", "2. Перейти к следующей подсказке"],
    })

    if choice == "2":
        return Command(
            goto="next_hint_node",
            # update={
            #     "messages": [AIMessage("Супер! Переходим к следующей подсказке. ✨")]
            # }
        )

    return Command(goto="ask_more_confusion_node")

def ask_more_confusion_node(state):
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

def output_node(state: ChatState) -> Command:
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

class NextHintSubgraph():
    def __init__(self, model1, model2):
        self.model1 = model1
        self.model2 = model2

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
