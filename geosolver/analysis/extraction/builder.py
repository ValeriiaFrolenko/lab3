from geosolver.analysis.extraction.extractor import FactExtractor
from geosolver.analysis.extraction.lexicon import Lexicon
from geosolver.analysis.extraction.quantities import QuantityGroups
from geosolver.analysis.extraction.rules.figure import (
    AnglePlaceRule, MidlinesRule, NamedElementRule, PartitiveRule, TriangleRule,
)
from geosolver.analysis.extraction.rules.numbers import RatioRule
from geosolver.analysis.extraction.rules.query import QueryRule
from geosolver.analysis.extraction.rules.relations import (
    AngleLinkRule, BisectsRule, DivideRule, DrawnToRule, MidpointRule, OppositeRule, ParallelRule,
)
from geosolver.analysis.extraction.rules.values import ValueRule
from geosolver.ontology.schema import ElementSchema


class FactExtractorBuilder:
    """Puts the rules together. The order matters: the figures and the partitive phrases first, then the
    relations, then the numbers, the query and the elements that only have a name."""

    def __init__(self, schema: ElementSchema, units: dict, reference_units: dict):
        self._schema = schema
        self._units = units
        self._reference_units = reference_units

    def build(self) -> FactExtractor:
        lexicon = Lexicon.load(self._units, self._schema)
        values = ValueRule(QuantityGroups(lexicon), self._reference_units)
        rules = (
            MidlinesRule(), TriangleRule(), AnglePlaceRule(), PartitiveRule(), DivideRule(), DrawnToRule(), BisectsRule(),
            AngleLinkRule(), MidpointRule(), OppositeRule(), RatioRule(), values, ParallelRule(), QueryRule(), NamedElementRule(),
        )
        return FactExtractor(lexicon, self._schema, rules)
