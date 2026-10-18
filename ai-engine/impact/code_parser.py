
import ast
from pathlib import Path


def extract_code_components(file_path):
    """Extract top-level classes and functions from a Python file."""

    path = Path(file_path)
    source_code = path.read_text(encoding="utf-8")

    tree = ast.parse(source_code)
    components = {}

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            components[node.name] = ast.get_docstring(node) or ""

        elif isinstance(node, ast.ClassDef):
            components[node.name] = ast.get_docstring(node) or ""

    return components


if __name__ == "__main__":
    components = extract_code_components(
        "requirements/requirement_processor.py"
    )

    print("EXTRACTED SOURCE-CODE COMPONENTS")
    print("-" * 40)

    for name, description in components.items():
        print(f"{name}: {description}")
