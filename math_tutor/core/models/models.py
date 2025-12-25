# models.py
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from ...app.settings import Settings, ModelSettings



def _make_chatopenai_llm_from_config(config: ModelSettings) -> ChatOpenAI:
    """Creates ChatOpenAI model from ModelSettings."""
    return ChatOpenAI(
        base_url=config.base_url,
        api_key=config.api_key,
        model=config.model_name,
        temperature=config.temperature,
        stream_usage=config.stream_usage,
        extra_body=config.extra_body,
    )

def _make_ollama_llm_from_config(config: ModelSettings) -> ChatOllama:
    """Creates ChatOllama model from ModelSettings."""
    return ChatOllama(
        base_url=config.base_url,
        model=config.model_name,
        temperature=config.temperature,
        streaming=config.stream_usage,
        # extra_body is not used by ChatOllama but we keep signature parity
    )

def create_model(
    kind: str,
    settings: Settings,
) -> ChatOpenAI | ChatOllama:
    """Creates primary or secondary model based on `settings`."""
    def _factory(config: ModelSettings):
        if config.backend == "ollama":
            return _make_ollama_llm_from_config(config)
        return _make_chatopenai_llm_from_config(config)

    if kind == "primary":
        return _factory(settings.primary_model)

    if kind == "secondary":
        if not settings.enable_second_model:
            raise RuntimeError(
                "Requested secondary model, but enable_second_model is False in settings."
            )
        if settings.secondary_model is None:
            raise RuntimeError(
                "Requested secondary model, but secondary_model is not defined."
            )

        return _factory(settings.secondary_model)

    raise ValueError(f"Unknown model kind: {kind}")
