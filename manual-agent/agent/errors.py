class DecisionError(Exception):
    """Рішення моделі неможливо виконати: невалідний JSON, невідома дія, хибні аргументи."""


class LLMUnavailableError(Exception):
    """Модель недоступна (мережа, квота, 5xx): подальші кроки безглузді."""