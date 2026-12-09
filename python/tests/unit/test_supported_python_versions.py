"""WorkerBee supports Python 3.12 (``python = ">=3.12,<4"``), tested in CI on a newer one.

``typing.get_type_hints()`` of Python 3.12.0 - 3.12.3 (e.g. Ubuntu 24.04) cannot resolve type parameters of
classes and functions in the syntax of PEP 695 (``class C[T]``, ``def f[T]``) under
``from __future__ import annotations`` (CPython gh-114053): it raises ``NameError``. The package declares them
as ``TypeVar``/``ParamSpec`` - checked in the source, as newer Pythons do not show the error. Type aliases
(``type A = ...``) are not affected.
"""

from __future__ import annotations

import ast
from pathlib import Path

import workerbee

PACKAGE_DIR = Path(workerbee.__file__).parent


def _pep695_type_parameters(module: Path) -> list[str]:
    """Classes and functions of the module with type parameters in the syntax of PEP 695, as ``<path>:<line> <name>``."""
    return [
        f"{module.relative_to(PACKAGE_DIR)}:{node.lineno} {node.name}"
        for node in ast.walk(ast.parse(module.read_text(), filename=str(module)))
        if isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) and node.type_params
    ]


def test_package_declares_no_type_parameters_of_classes_and_functions_in_the_syntax_of_pep_695() -> None:
    # ARRANGE
    modules = sorted(PACKAGE_DIR.rglob("*.py"))
    assert modules, PACKAGE_DIR

    # ACT
    places = [place for module in modules for place in _pep695_type_parameters(module)]

    # ASSERT
    assert not places, "\n".join(places)
