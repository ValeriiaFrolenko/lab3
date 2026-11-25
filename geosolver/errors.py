class GeosolverError(Exception):
    """Base class for errors raised by pipeline stages."""


class GrammarError(GeosolverError):
    """A grammar given as data is defective: undefined symbols, conflicts, missing actions."""


class FormalSyntaxError(GeosolverError):
    """A formal record does not match the record grammar."""

    def __init__(self, message: str, position: int = None):
        super().__init__(message if position is None else f"{message} (position {position})")
        self.position = position


class FormalSemanticError(GeosolverError):
    """A formal record is syntactically correct but has no valid geometric meaning."""
