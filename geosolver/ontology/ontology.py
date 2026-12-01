import json
from pathlib import Path
from geosolver.ontology.formulas import FormulaBook
from geosolver.ontology.hierarchy import ClassHierarchy
from geosolver.ontology.schema import ElementSchema
from geosolver.ontology.units import Units
from geosolver.ontology.variables import VariableSchema
class Ontology:
    """The fragment of plane geometry the system knows: classes of triangles and the vocabulary of
    elements, with the formulas of every class. All of it comes from one data file."""
    DEFAULT_FILE = Path(__file__).parent / "resources" / "taxonomy.json"
    def __init__(self, classes: ClassHierarchy, schema: ElementSchema, formulas: FormulaBook,
                 variables: VariableSchema, units: Units):
        self.classes = classes
        self.schema = schema
        self.formulas = formulas
        self.variables = variables
        self.units = units
    @classmethod
    def load(cls, path: Path = DEFAULT_FILE) -> "Ontology":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        classes = ClassHierarchy(data["classes"], data["incompatible"])
        return cls(classes, ElementSchema(data), FormulaBook(data, classes), VariableSchema(data), Units(data))
