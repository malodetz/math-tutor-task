import re


single_dollar_pattern = re.compile(
    r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)"
)
def upgrade_inline_latex(text: str) -> str:
    """Converts inline `$...$` into `$$...$$` blocks for correct latex rendering in Gradio Chatbot."""
    return single_dollar_pattern.sub(r"$$\1$$", text)

def to_list(element):
    """Convert an object to a list if needed."""
    element = [element] if not isinstance(element, list) else element
    return element
