# settings.py

import os
from typing import Dict, Any, Optional, Literal
from pydantic import Field, BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
print(ENV_PATH)


class ModelSettings(BaseModel):
    base_url: str = Field(description="LLM base URL")
    api_key: str = Field(description="LLM API key ")
    model_name: str = Field(description="LLM model name")

    temperature: float = 0.01
    stream_usage: bool = True
    extra_body: Optional[Dict[str, Any]] | None = None

class GraphSettings(BaseModel):
    tool_system_prompt: Literal["general_model_system_prompt_for_math", "math_model_system_prompt"] = Field(
        default="general_model_system_prompt_for_math",
        description=("Defines which system prompt is used by the tool-calling LLM inside the graph.")
    )

class Settings(BaseSettings):
    """Settings for the application."""
    model_config = SettingsConfigDict(
        #cli_parse_args=True,
        env_file=ENV_PATH,
        extra="ignore",
        env_nested_delimiter="__",
        case_sensitive=False
    )

    # Uvicorn
    host: str
    port: int
    
    # Gradio InterfaceHTTP
    interface_ip: str

    # PRIMARY модель
    primary_model: ModelSettings

    # SECONDARY модель
    enable_second_model: bool = False
    secondary_model: Optional[ModelSettings] | None = None

    # Graph
    graph: GraphSettings

settings = Settings()
