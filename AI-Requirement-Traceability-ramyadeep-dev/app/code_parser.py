"""Static Python AST extraction. Uploaded source is parsed, never imported or executed."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Mapping


class SourceParseError(ValueError):
    pass


@dataclass
class ParsedComponent:
    component_type: str
    name: str
    qualified_name: str
    parent_class: str | None
    arguments: list[str]
    line_number: int
    end_line_number: int
    test_framework: str | None = None


@dataclass
class ParsedDependency:
    dependency_type: str
    target_name: str
    line_number: int
    source_qualified_name: str


@dataclass
class ParsedFile:
    path: str
    module_name: str
    components: list[ParsedComponent] = field(default_factory=list)
    dependencies: list[ParsedDependency] = field(default_factory=list)


def parse_python_files(files: Mapping[str, str]) -> list[ParsedFile]:
    parsed: list[ParsedFile] = []
    for path, source in sorted(files.items()):
        module_name = _module_name(path)
        try:
            tree = ast.parse(source, filename=path, type_comments=True)
        except (SyntaxError, ValueError) as exc:
            line = f" at line {exc.lineno}" if isinstance(exc, SyntaxError) and exc.lineno else ""
            raise SourceParseError(f"Could not parse {path}{line}: {exc.msg if isinstance(exc, SyntaxError) else exc}") from exc
        file_result = ParsedFile(path=path, module_name=module_name)
        visitor = _Extractor(file_result, module_name)
        visitor.visit(tree)
        file_result.components[0].end_line_number = max(1, len(source.splitlines()))
        parsed.append(file_result)
    return parsed


class _Extractor(ast.NodeVisitor):
    def __init__(self, result: ParsedFile, module_name: str):
        self.result = result
        self.module_name = module_name
        self.scope: list[ParsedComponent] = []
        self.class_stack: list[tuple[str, bool]] = []
        self.class_bases: dict[str, list[str]] = {}
        module = ParsedComponent(
            component_type="module",
            name=module_name.rsplit(".", 1)[-1],
            qualified_name=module_name,
            parent_class=None,
            arguments=[],
            line_number=1,
            end_line_number=1,
        )
        result.components.append(module)
        self.scope.append(module)

    @property
    def current(self) -> ParsedComponent:
        return self.scope[-1]

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        parent_class = next((name for name, _ in reversed(self.class_stack)), None)
        qualified = f"{self.current.qualified_name}.{node.name}"
        component = self._add_component("class", node.name, qualified, parent_class, [], node)
        base_names = [_safe_unparse(base) for base in node.bases]
        self.class_bases[qualified] = base_names
        test_case_class = node.name.startswith("Test") or any(
            base_text.split(".")[-1] == "TestCase" for base_text in base_names
        )
        self.class_stack.append((qualified, test_case_class))
        self.scope.append(component)
        for base in node.bases:
            self.result.dependencies.append(
                ParsedDependency("inherits", _safe_unparse(base), _line(base), qualified)
            )
        for decorator in node.decorator_list:
            self.visit(decorator)
        for statement in node.body:
            self.visit(statement)
        self.scope.pop()
        self.class_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node, asynchronous=False)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node, asynchronous=True)

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef, *, asynchronous: bool) -> None:
        direct_class = self.current.component_type == "class"
        parent_class = self.current.qualified_name if direct_class else None
        if direct_class:
            component_type = "async_method" if asynchronous else "method"
        elif asynchronous:
            component_type = "async_function"
        else:
            component_type = "function"
        qualified = f"{self.current.qualified_name}.{node.name}"
        test_framework = None
        if node.name.startswith("test_"):
            if direct_class and self.class_stack:
                class_name, test_class = self.class_stack[-1]
                if test_class:
                    bases = self.class_bases.get(class_name, [])
                    test_framework = "unittest" if any(x.split(".")[-1] == "TestCase" for x in bases) else "pytest"
            elif not direct_class:
                test_framework = "pytest"
        component = self._add_component(
            component_type,
            node.name,
            qualified,
            parent_class,
            _arguments(node.args),
            node,
            test_framework=test_framework,
        )
        self.scope.append(component)
        for child in node.decorator_list:
            self.visit(child)
        for child in node.body:
            self.visit(child)
        self.scope.pop()

    def _add_component(
        self,
        component_type: str,
        name: str,
        qualified_name: str,
        parent_class: str | None,
        arguments: list[str],
        node: ast.AST,
        test_framework: str | None = None,
    ) -> ParsedComponent:
        component = ParsedComponent(
            component_type=component_type,
            name=name,
            qualified_name=qualified_name,
            parent_class=parent_class,
            arguments=arguments,
            line_number=_line(node),
            end_line_number=getattr(node, "end_lineno", _line(node)) or _line(node),
            test_framework=test_framework,
        )
        self.result.components.append(component)
        return component

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.result.dependencies.append(
                ParsedDependency("import", alias.name, node.lineno, self.current.qualified_name)
            )

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        prefix = ("." * node.level) + (node.module or "")
        for alias in node.names:
            target = f"{prefix}.{alias.name}" if node.module else f"{prefix}{alias.name}"
            self.result.dependencies.append(
                ParsedDependency("import", target, node.lineno, self.current.qualified_name)
            )

    def visit_Call(self, node: ast.Call) -> None:
        target = _safe_unparse(node.func)
        if (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in {"self", "cls"}
            and self.current.parent_class
        ):
            target = f"{self.current.parent_class}.{node.func.attr}"
        self.result.dependencies.append(
            ParsedDependency("calls", target, node.lineno, self.current.qualified_name)
        )
        self.generic_visit(node)


def classify_test_components(parsed_files: list[ParsedFile]) -> list[tuple[ParsedFile, ParsedComponent]]:
    return [
        (file_result, component)
        for file_result in parsed_files
        for component in file_result.components
        if component.test_framework is not None
    ]


def _module_name(path: str) -> str:
    pure = PurePosixPath(path)
    parts = list(pure.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts) or "uploaded_module"


def _arguments(arguments: ast.arguments) -> list[str]:
    values = [arg.arg for arg in arguments.posonlyargs]
    if arguments.posonlyargs and arguments.args:
        values.append("/")
    values.extend(arg.arg for arg in arguments.args)
    if arguments.vararg:
        values.append("*" + arguments.vararg.arg)
    elif arguments.kwonlyargs:
        values.append("*")
    for arg in arguments.kwonlyargs:
        values.append(arg.arg)
    if arguments.kwarg:
        values.append("**" + arguments.kwarg.arg)
    return values


def _safe_unparse(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except (AttributeError, ValueError):
        return node.__class__.__name__


def _line(node: ast.AST) -> int:
    return int(getattr(node, "lineno", 1) or 1)
