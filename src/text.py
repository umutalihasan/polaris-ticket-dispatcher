"""Единое объединение полей для будущих train и inference."""


def combine_text(subject: str | None, text: str | None) -> str:
    """Объединить историческую тему и текст без внешних пробелов.

    Проверка обязательных полей рабочей формы выполняется отдельно.
    """
    return f"{subject or ''} {text or ''}".strip()
