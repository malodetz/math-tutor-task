# settings.py

import os
from typing import Union, Dict, Any, Optional

from pydantic import Field, BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict
from ..prompts import GENERAL_MODEL_SYSTEM_PROMPT_FOR_MATH

ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")


class ModelSettings(BaseModel):
    BASE_URL: str = Field(description="LLM base URL")
    API_KEY: str = Field(description="LLM API key ")
    MODEL_NAME: str = Field(description="LLM model name")

    TEMPERATURE: float = 0.01
    STREAM_USAGE: bool = True
    EXTRA_BODY: Optional[Dict[str, Any]] = {
        "chat_template_kwargs": {"enable_thinking": False}
    }
    
class GraphSettings(BaseModel):
    tool_system_prompt: str = GENERAL_MODEL_SYSTEM_PROMPT_FOR_MATH

class Settings(BaseSettings):
    """Settings for the application."""
    model_config = SettingsConfigDict(
        cli_parse_args=True,
        env_file=ENV_PATH,
        extra="ignore",
        env_nested_delimiter="__",
        case_sensitive=False
    )

    # Uvicorn
    host: str#= "0.0.0.0"
    port: int = 10002
    url: str

    # PRIMARY модель
    PRIMARY_MODEL: ModelSettings

    # SECONDARY модель
    ENABLE_SECOND_MODEL: bool = False
    SECONDARY_MODEL: Optional[ModelSettings] = None

    # Graph
    graph: GraphSettings = GraphSettings()

settings = Settings()
