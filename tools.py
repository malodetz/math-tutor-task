from langchain_core.tools import tool
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage


class MathSolverInput(BaseModel):
    query: str = Field(description="Math problem for math model")

def make_math_tool(model):

    @tool(args_schema=MathSolverInput)
    def math_solver(query):
        """ The math solver intended to solve math problems. """
        input = [
            SystemMessage(
                content='Please reason step by step, and put your final answer within \\boxed{}. Mark each step with number.'
            )
        ] + \
            [HumanMessage(query)]
        return model.invoke(input)
    return math_solver
