import json
from pathlib import Path
from geosolver.ontology.hierarchy import ClassHierarchy
from geosolver.ontology.schema import ElementSchema
class Ontology:
    """The fragment of plane geometry the system knows: classes of triangles and the vocabulary of
    elements. Both come from one data file."""
    DEFAULT_FILE = Path(__file__).parent / "resources" / "taxonomy.json"
    def __init__(self, classes: ClassHierarchy, schema: ElementSchema):
        self.classes = classes
        self.schema = schema
    @classmethod
    def load(cls, path: Path = DEFAULT_FILE) -> "Ontology":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(ClassHierarchy(data["classes"], data["incompatible"]), ElementSchema(data))
