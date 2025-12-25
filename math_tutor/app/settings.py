# settings.py

import os
from typing import Dict, Any, Optional, Literal
from pydantic import Field, BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict



class ModelSettings(BaseModel):
    backend: Literal["openai", "ollama"] = Field(
        default="openai",
        description="LLM backend to use."
    )
    base_url: str = Field(description="LLM base URL")
    api_key: str = Field(default="", description="LLM API key (not required for Ollama)")
    model_name: str = Field(description="LLM model name (or Ollama model)")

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
