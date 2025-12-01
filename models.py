from langchain_openai import ChatOpenAI

API_KEY = 'XwSTU_dJlSNBaJ88zjejJ1reT_Hz8dzGAtTEL9djBVo'

base_url = "http://82.202.247.220:8000/v1/"
model_name = "Qwen/Qwen3-14B-AWQ"
extra_body = {"chat_template_kwargs": {"enable_thinking": False}}
temperature = 0.01

llm = ChatOpenAI(
    base_url=base_url, 
    api_key=API_KEY, 
    model=model_name,
    extra_body=extra_body,
    stream_usage=True,
    temperature=temperature,
)
