# models.py
from langchain_openai import ChatOpenAI
from ..app.settings import Settings, ModelSettings



def _make_chatopenai_llm_from_cfg(cfg: ModelSettings) -> ChatOpenAI:
    """Создаёт ChatOpenAI из ModelSettings."""
    return ChatOpenAI(
        base_url=cfg.BASE_URL,
        api_key=cfg.API_KEY,
        model=cfg.MODEL_NAME,
        temperature=cfg.TEMPERATURE,
        stream_usage=cfg.STREAM_USAGE,
        extra_body=cfg.EXTRA_BODY,
    )

def create_model(
    kind: str,
    settings: Settings,
) -> ChatOpenAI:
    """
    Создаёт primary или secondary модель на основе settings.
    """

    if kind == "primary":
        return _make_chatopenai_llm_from_cfg(settings.PRIMARY_MODEL)

    if kind == "secondary":
        if not settings.ENABLE_SECOND_MODEL:
            raise RuntimeError(
                "Requested secondary model, but ENABLE_SECOND_MODEL is False in settings."
            )
        if settings.SECONDARY_MODEL is None:
            raise RuntimeError(
                "Requested secondary model, but SECONDARY_MODEL is not defined."
            )

        return _make_chatopenai_llm_from_cfg(settings.SECONDARY_MODEL)

    raise ValueError(f"Unknown model kind: {kind}")
