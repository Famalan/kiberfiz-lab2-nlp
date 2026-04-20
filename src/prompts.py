"""Десять произвольных промптов для проверки локальной модели Qwen2.5:0.5B.

Набор намеренно разнообразен по доменам и стилям (фактологический вопрос,
арифметика, код, перевод, структурированный вывод, креатив, рассуждение),
чтобы отчёт демонстрировал широту, а не один навык.
"""

PROMPTS: list[str] = [
    "Расскажи кратко, чем известен Алан Тьюринг.",
    "What is the capital of Australia and which ocean borders it?",
    "Сколько будет 17 * 24? Покажи рассуждение.",
    "Translate to English: 'Привет, как дела? Сегодня отличная погода.'",
    "Write a Python function `is_prime(n: int) -> bool` that returns True for primes.",
    "Дай определение термина 'киберфизическая система' в трёх предложениях.",
    "List three pros and three cons of using SQLite for a small web app.",
    "Объясни простыми словами, что такое градиентный спуск.",
    "Return a JSON object with keys 'name', 'role' and 'years' for a fictional engineer.",
    "Сочини короткий хайку про осенний лист.",
]
