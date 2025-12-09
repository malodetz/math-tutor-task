import re


single_dollar_pattern = re.compile(
    r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)"
)
def upgrade_inline_latex(text: str) -> str:
    return single_dollar_pattern.sub(r"$$\1$$", text)
