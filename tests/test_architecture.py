"""Тест архітектури: правила, які тримають код у формі.

Перевіряються три твердження, і жодне з них не залежить від конкретної задачі:

* немає вільних функцій — усе поведінково живе в класах, тож знайти відповідальність легко;
* методи не довші за 20 рядків, а класи — за 150: довгий метод майже завжди робить кілька справ;
* компонент імпортує лише дозволені компоненти. Кроки конвеєра залежать тільки від моделі й
  інтерфейсу кроку, тому жоден крок не може знати інший; рушій записів не знає жодної мови записів.

Останнє твердження й робить кроки взаємозамінними: його порушення не видно в поведінці одразу, але
саме воно перетворює архітектуру на набір зв'язаних частин.
"""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "geosolver"
MAX_METHOD_LINES = 20
MAX_CLASS_LINES = 150
# Які компоненти може імпортувати компонент. Модуль помилок дозволений усюди.
ALLOWED_DEPENDENCIES = {
    "model": set(),
    "ontology": set(),
    "binding": {"model", "ontology", "pipeline"},
    "solving": {"model", "ontology", "pipeline"},
    "pipeline": {"model"},
    "preprocessing": {"model", "pipeline"},
    "analysis.formal.engine": set(),
    "analysis.formal": {"model", "pipeline", "analysis.formal.engine"},
    "analysis.udpipe": {"model", "pipeline"},
    "analysis.extraction": {"model", "ontology", "pipeline"},
    "bank": {"model", "pipeline"},
    "application": {"model", "ontology", "binding", "solving", "pipeline", "preprocessing", "analysis.formal",
                    "analysis.udpipe", "analysis.extraction", "bank"},
}
def source_files():
    return sorted(path for path in PACKAGE.rglob("*.py") if path.name != "__init__.py")
def parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))
def component_of(module_name: str):
    parts = module_name.split(".")[1:]
    for length in (3, 2, 1):
        candidate = ".".join(parts[:length])
        if candidate in ALLOWED_DEPENDENCIES:
            return candidate
    return None
def imported_modules(tree: ast.Module):
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("geosolver"):
            yield node.module
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names if alias.name.startswith("geosolver"))
def module_name(path: Path) -> str:
    return ".".join(("geosolver",) + path.relative_to(PACKAGE).with_suffix("").parts)
def length(node) -> int:
    return node.end_lineno - node.lineno + 1
@pytest.mark.parametrize("path", source_files(), ids=lambda path: module_name(path))
def test_no_free_functions(path):
    functions = [node.name for node in parse(path).body if isinstance(node, ast.FunctionDef)]
    assert not functions, f"free functions {functions}: use classes"
@pytest.mark.parametrize("path", source_files(), ids=lambda path: module_name(path))
def test_size_of_classes_and_methods(path):
    for node in ast.walk(parse(path)):
        if isinstance(node, ast.ClassDef):
            assert length(node) <= MAX_CLASS_LINES, f"class {node.name} has {length(node)} lines"
        if isinstance(node, ast.FunctionDef):
            assert length(node) <= MAX_METHOD_LINES, f"method {node.name} has {length(node)} lines"
@pytest.mark.parametrize("path", source_files(), ids=lambda path: module_name(path))
def test_components_import_only_what_they_are_allowed_to(path):
    component = component_of(module_name(path))
    if component is None:
        return
    for imported in imported_modules(parse(path)):
        target = component_of(imported)
        if target in (None, component) or imported == "geosolver.errors":
            continue
        assert target in ALLOWED_DEPENDENCIES[component], f"{component} must not import {imported}"
def test_every_step_declares_its_name_and_fields():
    from geosolver.application.factory import ApplicationFactory
    from tests.fakes import FakeConlluSource
    pipeline = ApplicationFactory(conllu_source=FakeConlluSource()).create_pipeline("analysis")
    assert all(pipeline.step_names), "a step has an empty name"
    assert len(set(pipeline.step_names)) == len(pipeline.step_names)
