"""Онтологія планіметрії: класи трикутників, словник елементів і формули.

`Ontology` склеює чотири частини, прочитані з одного файлу даних `resources/taxonomy.json`:
ієрархію класів, схему елементів, збірку формул і одиниці виміру. У коді немає жодної
геометричної константи — усе задано даними.
"""

import json
from pathlib import Path

from geosolver.ontology.formulas import FormulaBook
from geosolver.ontology.hierarchy import ClassHierarchy
from geosolver.ontology.schema import ElementSchema
from geosolver.ontology.units import Units
from geosolver.ontology.variables import VariableSchema


class Ontology:
    """Фрагмент планіметрії, який знає система: класи трикутників, елементи та їхні формули."""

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
        """Читає онтологію з файлу даних."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        classes = ClassHierarchy(data["classes"], data["incompatible"])
        return cls(classes, ElementSchema(data), FormulaBook(data, classes), VariableSchema(data), Units(data))
