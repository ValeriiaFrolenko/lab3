"""Складання правил видобування в один збирач.

Порядок правил важливий і не випадковий: спершу розпізнаються фігури й «один з …», далі
відношення між елементами, і лише потім числа, запит і елементи, які названі тільки іменем.
Правило, що стоїть раніше, встигає «забрати» токени, тому пізніші правила їх уже не трактують
інакше.
"""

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
    """Збирає правила в потрібному порядку."""

    def __init__(self, schema: ElementSchema, units: dict, reference_units: dict):
        self._schema = schema
        self._units = units
        self._reference_units = reference_units

    def build(self) -> FactExtractor:
        """Готовий збирач фактів."""
        lexicon = Lexicon.load(self._units, self._schema)
        values = ValueRule(QuantityGroups(lexicon), self._reference_units)
        rules = (
            MidlinesRule(), TriangleRule(), AnglePlaceRule(), PartitiveRule(), DivideRule(), DrawnToRule(), BisectsRule(),
            AngleLinkRule(), MidpointRule(), OppositeRule(), RatioRule(), values, ParallelRule(), QueryRule(), NamedElementRule(),
        )
        return FactExtractor(lexicon, self._schema, rules)
