from langchain_core.tools import tool
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage



class MathSolverInput(BaseModel):
    query: str = Field(description="Math problem for math model extracted from user message")


class MathSolution(BaseModel):
    steps: list[str] = Field(description="Step-by-step reasoning, each step concise.")
    final_answer: str = Field(description="Final numeric or algebraic answer.")

def make_math_tool(model, system_prompt):
    @tool(args_schema=MathSolverInput)
    def math_solver(query):
        """The math solver intended to solve math problems.
        Call this tool if the input user message contains math related problem.
        """
        input_messages = [SystemMessage(content=system_prompt), HumanMessage(query)]
        llm_with_structured_output = model.with_structured_output(MathSolution)
        return llm_with_structured_output.invoke(input_messages)
    return math_solver
