# models.py
from langchain_openai import ChatOpenAI
from ...app.settings import Settings, ModelSettings



def _make_chatopenai_llm_from_config(config: ModelSettings) -> ChatOpenAI:
    """Creates ChatOpenAI model from ModelSettings."""
    return ChatOpenAI(
        base_url=config.BASE_URL,
        api_key=config.API_KEY,
        model=config.MODEL_NAME,
        temperature=config.TEMPERATURE,
        stream_usage=config.STREAM_USAGE,
        extra_body=config.EXTRA_BODY,
    )

def create_model(
    kind: str,
    settings: Settings,
) -> ChatOpenAI:
    """Creates primary or secondary model based on `settings`."""
    if kind == "primary":
        return _make_chatopenai_llm_from_config(settings.PRIMARY_MODEL)

    if kind == "secondary":
        if not settings.ENABLE_SECOND_MODEL:
            raise RuntimeError(
                "Requested secondary model, but ENABLE_SECOND_MODEL is False in settings."
            )
        if settings.SECONDARY_MODEL is None:
            raise RuntimeError(
                "Requested secondary model, but SECONDARY_MODEL is not defined."
            )

        return _make_chatopenai_llm_from_config(settings.SECONDARY_MODEL)

    raise ValueError(f"Unknown model kind: {kind}")
