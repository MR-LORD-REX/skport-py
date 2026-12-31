"""Check source coverage and the rendered SDK reference after a strict MkDocs build."""

from __future__ import annotations

import ast
import inspect
import json
import re
from collections import Counter
from importlib import import_module
from pathlib import Path
from textwrap import dedent
from types import UnionType
from typing import Literal, TypeVar, Union, get_args, get_origin
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup
from griffe import Docstring
from model_reference import MODELS, constraints, default_label, descriptions, path
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
SOURCE = ROOT / "src"
MODEL_NAMES = {model.__name__: name for name, model in MODELS.items()}


def public_definitions(tree, prefix):
    """Skip nested helpers, private classes, generated methods and typing-only overloads."""
    for node in tree.body:
        if not isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        if node.name.startswith("_") and node.name != "__init__":
            continue
        if any(ast.unparse(d) in {"overload", "typing.overload"} for d in node.decorator_list):
            continue
        name = f"{prefix}.{node.name}"
        yield name, node
        if isinstance(node, ast.ClassDef):
            yield from public_definitions(node, name)


def public_attributes(cls):
    """Collect class values, dataclass fields and instance attributes set in __init__."""
    for node in cls.body:
        if isinstance(node, ast.Assign | ast.AnnAssign):
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                if isinstance(target, ast.Name) and not target.id.startswith("_"):
                    yield target.id
        if isinstance(node, ast.FunctionDef) and node.name == "__init__":
            for target in ast.walk(node):
                if (
                    isinstance(target, ast.Attribute)
                    and isinstance(target.ctx, ast.Store)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "self"
                    and not target.attr.startswith("_")
                ):
                    yield target.attr


def check_module(tree, module, targets, counts, errors):
    """Check documented module values as well as imports advertised in __all__."""
    namespace = import_module(module)
    imports = {}
    for index, node in enumerate(tree.body):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                imports[alias.asname or alias.name] = f"{node.module}.{alias.name}"
        if not isinstance(node, ast.Assign | ast.AnnAssign):
            continue
        for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
            if not isinstance(target, ast.Name):
                continue
            value = target.id
            if value.startswith("_") and value != "__version__":
                continue
            if isinstance(getattr(namespace, value, None), TypeVar):
                continue
            name = f"{module}.{value}"
            following = tree.body[index + 1 : index + 2]
            description = following[0].value if following and isinstance(following[0], ast.Expr) else None
            if not (
                isinstance(description, ast.Constant)
                and isinstance(description.value, str)
                and description.value.strip()
            ):
                errors.append(f"{name} needs an adjacent description")
            if name not in targets:
                errors.append(f"{name} has no reference heading")
            counts["values"] += 1

    for name in getattr(namespace, "__all__", ()):
        counts["exports"] += 1
        if not hasattr(namespace, name):
            errors.append(f"{module} exports an unknown name: {name}")
            continue
        value = getattr(namespace, name)
        reference = path(value) if inspect.isclass(value) or inspect.isfunction(value) else imports.get(name)
        if (reference or f"{module}.{name}") not in targets:
            errors.append(f"{module}.{name} has no documented export target")


def check_source(targets, links, errors):
    counts = Counter()
    for file in sorted((SOURCE / "skport").rglob("*.py")):
        module = ".".join(file.relative_to(SOURCE).with_suffix("").parts).removesuffix(".__init__")
        if module != "skport._version" and any(part.startswith("_") for part in module.split(".")):
            continue
        tree = ast.parse(file.read_text(encoding="utf-8"))
        check_module(tree, module, targets, counts, errors)
        for name, node in public_definitions(tree, module):
            anchor = name.removesuffix(".__init__")
            if anchor not in targets:
                errors.append(f"{name} has no reference heading")
            doc = ast.get_docstring(node)
            if not doc:
                errors.append(f"{name} has no docstring")
                continue
            counts["docstring snippets"] += compile_examples(doc, name)
            if isinstance(node, ast.ClassDef):
                counts["classes"] += 1
                cls = import_module(module)
                for member in name.removeprefix(module + ".").split("."):
                    cls = getattr(cls, member)
                documented = {k for k, v in descriptions(cls).items() if v.strip()}
                if issubclass(cls, BaseModel):
                    if name not in MODELS:
                        errors.append(f"{name} is missing from the model reference")
                    fields = set(cls.model_fields).intersection(inspect.get_annotations(cls))
                    if fields != documented:
                        errors.append(f"{name} Attributes mismatch: {sorted(fields ^ documented)}")
                    counts["fields"] += len(fields)
                else:
                    attributes = set(public_attributes(node))
                    if missing := attributes - documented:
                        errors.append(f"{name} missing Attributes: {sorted(missing)}")
                    counts["attributes"] += len(attributes)
                continue
            counts["callables"] += 1
            args = node.args
            params = [*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg]
            expected = {p.arg for p in params if p and p.arg not in ("self", "cls")}
            sections = {s.kind.value: s.value for s in Docstring(doc).parse("google", warnings=False)}
            actual = {a.name.lstrip("*") for a in sections.get("parameters", []) if a.description}
            if expected != actual:
                errors.append(f"{name} Args mismatch: {sorted(expected ^ actual)}")
            counts["parameters"] += len(expected)
            if not node.returns or ast.unparse(node.returns) == "None":
                continue
            if not any(ast.unparse(d) == "property" for d in node.decorator_list):
                if not (sections.get("returns") or sections.get("yields")):
                    errors.append(f"{name} needs Returns or Yields")
            for ref in ast.walk(node.returns):
                if isinstance(ref, ast.Name) and ref.id in MODEL_NAMES:
                    model = MODEL_NAMES[ref.id]
                    if model not in links.get(anchor, set()):
                        errors.append(f"{name} needs a link to {model}")
                    counts["model returns"] += 1
    return counts


def type_references(annotation):
    """Collect nested model and enum references even inside unions and containers."""
    if inspect.isclass(annotation) and annotation.__module__.startswith("skport."):
        yield path(annotation)
    for arg in get_args(annotation):
        yield from type_references(arg)


def visible_type(annotation):
    """Check the reader-facing text independently of Markdown links and code spans."""
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin in (UnionType, Union):
        return " or ".join(map(visible_type, args))
    if origin is Literal:
        return " or ".join(map(repr, args))
    if origin:
        return f"{origin.__name__}[{', '.join(map(visible_type, args))}]"
    return "None" if annotation is type(None) else annotation.__name__


def check_table(heading, model, errors):
    model.model_rebuild()
    contract = heading.parent.find("div", class_="model-contract", recursive=False)
    if not contract or not contract.code or contract.code.get_text() != path(model):
        errors.append(f"{path(model)} is missing its own import path and field section")
        return 0
    if not model.model_fields:
        return 0
    table = contract.select_one(".model-fields")
    rows = {}
    if table:
        for row in table.select("tbody tr"):
            cells = row.find_all("td")
            if len(cells) == 3 and cells[0].code:
                name = cells[0].code.get_text()
                if name in rows:
                    errors.append(f"{path(model)}.{name} has duplicate field rows")
                rows[name] = cells
    if rows.keys() != model.model_fields.keys():
        errors.append(f"{path(model)} field mismatch: {sorted(rows.keys() ^ model.model_fields.keys())}")
    for name, field in model.model_fields.items():
        label = f"{path(model)}.{name}"
        if name not in rows:
            errors.append(f"{label} has no rendered field row")
            continue
        _, details, description = rows[name]
        if not description.get_text(strip=True) or not details.code or "`" in details.get_text():
            errors.append(f"{label} lacks a description or type")
        for br in details.select("br"):
            br.replace_with("\n")
        default = default_label(field).replace("`", "").strip("*")
        expected = [visible_type(field.annotation), default, *constraints(field)]
        if details.get_text().splitlines() != expected:
            errors.append(f"{label} should show {expected}, got {details.get_text()!r}")
        refs = {urlsplit(a["href"]).fragment for a in details.select("a[href]")}
        for target in type_references(field.annotation):
            if target not in refs:
                errors.append(f"{label} needs a type link to {target}")
    return len(rows)


def check_site(errors):
    targets, links, ids = set(), {}, {}
    references = set()
    row_count = 0
    for file in sorted(SITE.rglob("index.html")):
        page = file.relative_to(SITE).as_posix()
        soup = BeautifulSoup(file.read_text(encoding="utf-8"), "html.parser")
        names = Counter(tag["id"] for tag in soup.find_all(id=True))
        ids[page] = set(names)
        for name, count in names.items():
            if count > 1:
                errors.append(f"{page} has duplicate ID {name}")
        for tag in soup.select("a[href], link[href], img[src], script[src]"):
            url = tag.get("href") or tag.get("src")
            if not url or urlsplit(url).scheme or url.startswith("//"):
                continue
            parsed = urlsplit(urljoin("/" + page, url))
            target = unquote(parsed.path.lstrip("/"))
            if not target or target.endswith("/"):
                target += "index.html"
            references.add((page, target, unquote(parsed.fragment)))
        for heading in soup.select('article [id^="skport."]'):
            name = heading["id"]
            if name in targets:
                errors.append(f"Multiple reference locations for {name}")
            targets.add(name)
            if name in MODELS:
                row_count += check_table(heading, MODELS[name], errors)
            if {"doc-function", "doc-attribute"}.intersection(heading.parent.get("class", [])):
                # Require a direct link in the return description, even when the
                # same type also appears in the signature or a parameter.
                links[name] = {
                    urlsplit(a["href"]).fragment
                    for section in heading.parent.select(".doc-contents > p")
                    if section.get_text(strip=True) in {"Returns:", "Yields:"}
                    if (table := section.find_next_sibling("table"))
                    for a in table.select("td .doc-md-description a[href]")
                }
        if soup.find("autoref"):
            errors.append(f"{page} contains an unresolved Python reference")
    for page, target, fragment in sorted(references):
        if target not in ids and not (SITE / target).is_file():
            errors.append(f"{page} links to missing file {target}")
        elif fragment and target in ids and fragment not in ids[target]:
            errors.append(f"{page} links to missing anchor {target}#{fragment}")
    index = json.loads((SITE / "search/search_index.json").read_text(encoding="utf-8"))
    indexed = {urlsplit(doc["location"]).fragment: doc["text"] for doc in index["docs"]}
    for name in sorted(targets - indexed.keys()):
        errors.append(f"Reference missing from search: {name}")
    for name, model in MODELS.items():
        missing = [
            field for field in model.model_fields if f"<code>{field}</code>" not in indexed.get(name, "")
        ]
        if missing:
            errors.append(f"{name} missing fields in its search entry: {missing}")
    print(f"{len(ids)} pages, {len(references)} local targets by page, {row_count} model field rows")
    return targets, links


def compile_examples(text, source):
    """Compile snippets including those meant to be pasted into an existing coroutine."""
    blocks = re.findall(r"^[ \t]*```python\n(.*?)^[ \t]*```", text, re.M | re.S)
    for block in blocks:
        compile(dedent(block), str(source), "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    return len(blocks)


def main():
    if not (SITE / "index.html").is_file():
        raise SystemExit("Build the site first with python -m mkdocs build --strict")
    errors = []
    targets, links = check_site(errors)
    counts = check_source(targets, links, errors)
    for file in [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]:
        counts["Markdown snippets"] += compile_examples(file.read_text(encoding="utf-8"), file)
    print(f"{len(MODELS)} models, " + ", ".join(f"{v} {k}" for k, v in counts.items()))
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
