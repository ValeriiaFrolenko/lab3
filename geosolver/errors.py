"""Помилки конвеєра.

Усі помилки успадковують `GeosolverError`, щоб оцінювач банку міг відрізнити відмову системи
(задача не зрозуміла або не має розв'язку) від збою коду чи сервісу. Відмова — це нормальний
результат, збій — ні.
"""


class GeosolverError(Exception):
    """Спільний предок усіх помилок етапів конвеєра."""


class PipelineError(GeosolverError):
    """Конвеєр налаштований або використаний так, що це порушує контракт між кроками."""


class BankError(GeosolverError):
    """Файл банку задач має не той формат, який очікується."""


class UDPipeError(GeosolverError):
    """Сервіс UDPipe недоступний або повернув неочікувану відповідь."""


class GrammarError(GeosolverError):
    """Граматика, задана даними, дефектна: невизначені символи, конфлікти, відсутні дії."""


class FormalSyntaxError(GeosolverError):
    """Формальний запис не відповідає граматиці записів."""

    def __init__(self, message: str, position: int = None):
        super().__init__(message if position is None else f"{message} (position {position})")
        self.position = position


class FormalSemanticError(GeosolverError):
    """Формальний запис синтаксично правильний, але не має геометричного змісту."""


class TaxonomyError(GeosolverError):
    """Таксономія, задана даними, дефектна, або задача посилається на поняття, якого в ній немає."""


class BindingError(GeosolverError):
    """Елемент задачі не вдається ототожнити, або описані факти суперечать один одному."""


class SolvingError(GeosolverError):
    """Задачу неможливо розв'язати: даних не вистачає, читання неоднозначні або умова суперечлива."""


class ExtractionError(GeosolverError):
    """Текст не можна перетворити на факти без здогаду."""
