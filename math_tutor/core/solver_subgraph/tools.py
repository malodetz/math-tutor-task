from langchain_core.tools import tool
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage



class MathSolverInput(BaseModel):
    query: str = Field(description="Math problem for math model extracted from user message")

def make_math_tool(model, system_prompt):
    @tool(args_schema=MathSolverInput)
    def math_solver(query):
        """The math solver intended to solve math problems.
        Call this tool if the input user message contains math related problem.
        """
        input = [SystemMessage(content=system_prompt)] + [HumanMessage(query)]
        return model.invoke(input)
    return math_solver
