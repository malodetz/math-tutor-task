# models.py
from langchain_openai import ChatOpenAI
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

def create_model(
    kind: str,
    settings: Settings,
) -> ChatOpenAI:
    """Creates primary or secondary model based on `settings`."""
    if kind == "primary":
        return _make_chatopenai_llm_from_config(settings.primary_model)

    if kind == "secondary":
        if not settings.enable_second_model:
            raise RuntimeError(
                "Requested secondary model, but enable_second_model is False in settings."
            )
        if settings.secondary_model is None:
            raise RuntimeError(
                "Requested secondary model, but secondary_model is not defined."
            )

        return _make_chatopenai_llm_from_config(settings.secondary_model)

    raise ValueError(f"Unknown model kind: {kind}")
