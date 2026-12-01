class GeosolverError(Exception):
    """Base class for errors raised by pipeline stages."""
class PipelineError(GeosolverError):
    """The pipeline is configured or used in a way that breaks the contract between steps."""
class BankError(GeosolverError):
    """The file of the problem bank does not have the expected format."""


class UDPipeError(GeosolverError):
    """The UDPipe service could not be reached or returned an unexpected answer."""
class GrammarError(GeosolverError):
    """A grammar given as data is defective: undefined symbols, conflicts, missing actions."""
class FormalSyntaxError(GeosolverError):
    """A formal record does not match the record grammar."""
    def __init__(self, message: str, position: int = None):
        super().__init__(message if position is None else f"{message} (position {position})")
        self.position = position
class FormalSemanticError(GeosolverError):
    """A formal record is syntactically correct but has no valid geometric meaning."""
class TaxonomyError(GeosolverError):
    """The taxonomy given as data is defective, or a problem uses a concept the taxonomy does not have."""
class BindingError(GeosolverError):
    """An element of the problem cannot be identified, or the described facts contradict each other."""
class SolvingError(GeosolverError):
    """The problem cannot be solved: it is unsolvable with the known formulas, ambiguous or contradictory."""


class ExtractionError(GeosolverError):
    """The text cannot be turned into facts without guessing."""
