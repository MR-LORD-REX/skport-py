"""Enrich mkdocstrings directives with the live Pydantic 2 field contract."""

from __future__ import annotations

import inspect
import pkgutil
import re
from collections import defaultdict
from enum import Enum
from functools import cache
from importlib import import_module
from types import UnionType
from typing import Literal, Union, get_args, get_origin, get_type_hints

from bs4 import BeautifulSoup
from griffe import Docstring
from mkdocs.exceptions import PluginError
from pydantic import BaseModel

from skport.games.endfield import clean, models
from skport.games.endfield.builds import BuildService
from skport.games.endfield.client import EndfieldClient
from skport.games.endfield.pulls import PullHistoryAPI


def path(cls):
    return f"{cls.__module__}.{cls.__qualname__}"


def link(cls):
    return f"[`{cls.__name__}`][{path(cls)}]"


MODELS = {
    path(cls): cls
    for name in models.__all__
    if inspect.isclass(cls := getattr(models, name)) and issubclass(cls, BaseModel)
}


def nested_types(annotation):
    """Unwrap containers and unions, including the recursive wiki block tree."""
    if inspect.isclass(annotation) and issubclass(annotation, BaseModel):
        yield annotation
    for arg in get_args(annotation):
        yield from nested_types(arg)


def documented_callables():
    """Find functions whose annotated inputs and outputs belong on a model page."""
    for owner in (EndfieldClient, BuildService, PullHistoryAPI, *MODELS.values()):
        for name, value in vars(owner).items():
            if name.startswith("_"):
                continue
            method = value.fget if isinstance(value, property) else getattr(owner, name)
            if inspect.isroutine(method):
                label = name if owner is EndfieldClient else f"{owner.__name__}.{name}"
                yield owner, method, label if isinstance(value, property) else f"{label}()"
    for info in pkgutil.iter_modules(clean.__path__, clean.__name__ + "."):
        for name, func in inspect.getmembers(import_module(info.name), inspect.isfunction):
            if not name.startswith("_") and func.__module__ == info.name:
                yield None, func, f"{info.name.rsplit('.', 1)[-1]}.{name}()"


@cache
def relationships():
    used_by = defaultdict(set)
    for cls in MODELS.values():
        # Several wiki fields refer to classes defined later in the same module.
        cls.model_rebuild()
        if cls.__base__ in MODELS.values() and cls.__base__ is not models.OutputModel:
            used_by[cls.__base__].add(link(cls))
        for field in cls.model_fields.values():
            for child in nested_types(field.annotation):
                if child is not cls:
                    used_by[child].add(link(cls))

    # These names are imported only under TYPE_CHECKING by some modules.
    namespace = {**vars(models), "BuildService": BuildService}
    for owner, method, label in documented_callables():
        hints = get_type_hints(method, localns=namespace)
        for annotation in hints.values():
            for cls in nested_types(annotation):
                if owner is not cls:
                    used_by[cls].add(f"[`{label}`][{path(method)}]")
    return used_by


@cache
def descriptions(cls):
    """Use the same Google parser as mkdocstrings, once per declaring class."""
    sections = Docstring(cls.__doc__ or "").parse("google", warnings=False)
    return {
        attribute.name: " ".join(attribute.description.splitlines())
        for section in sections
        if section.kind.value == "attributes"
        for attribute in section.value
    }


def type_label(annotation):
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin in (UnionType, Union):
        return " or ".join(map(type_label, args))
    if origin is Literal:
        return " or ".join(f"`{value!r}`" for value in args)
    if origin:
        # Keep the brackets outside code spans so adjacent backticks cannot merge.
        return f"`{origin.__name__}`" + r"\[" + ", ".join(map(type_label, args)) + r"\]"
    if annotation is type(None):
        return "`None`"
    if annotation.__module__.startswith("skport."):
        return link(annotation)
    return f"`{annotation.__name__}`"


def default_label(field):
    if field.is_required():
        return "**Required**"
    if field.default_factory:
        return f"New `{field.default_factory.__name__}()`"
    default = field.default.value if isinstance(field.default, Enum) else field.default
    return f"Default `{default!r}`"


def constraints(field):
    """Read the numeric and length bounds used by the output models."""
    for rule in field.metadata:
        for key, text in (("ge", "≥"), ("gt", ">"), ("min_length", "Min. length")):
            if (limit := getattr(rule, key, None)) is not None:
                yield f"{text} {limit}"


def field_table(cls):
    if not cls.model_fields:
        return
    yield '<div class="model-fields" markdown="block">\n'
    yield "| Field | Type and default | Description |"
    yield "| --- | --- | --- |"
    for name, field in cls.model_fields.items():
        owner = next(base for base in cls.__mro__ if name in inspect.get_annotations(base))
        description = descriptions(owner).get(name)
        if not description:
            raise PluginError(f"Missing Attributes entry for {path(owner)}.{name}")
        label = f"`{name}`"
        if owner is not cls:
            label += f"<br>From {link(owner)}"
        if field.alias and field.alias != name:
            label += f"<br>Alias `{field.alias}`"
        details = [type_label(field.annotation), default_label(field), *constraints(field)]
        yield f"| {label} | {'<br>'.join(details)} | {description.replace('|', '&#124;')} |"
    yield "\n</div>"


def render_model(match):
    """Keep class and method rendering in mkdocstrings and replace only the attribute table."""
    name = match[1]
    cls = MODELS.get(name)
    if cls is None:
        return match[0]
    related = sorted(relationships()[cls])
    parts = [
        f"::: {name}\n    options:\n      members: false\n      show_docstring_attributes: false",
        '<div class="model-contract" markdown="block">',
        # Allow a narrow screen to wrap the path between modules.
        f"<code>{name.replace('.', '.<wbr>')}</code>",
    ]
    if related:
        parts.append("**Used by**  " + " · ".join(related))
    parts.append("\n".join(field_table(cls)))
    parts.append("</div>")
    for member, value in vars(cls).items():
        if member.startswith("_") or not (
            isinstance(value, property | classmethod | staticmethod) or inspect.isfunction(value)
        ):
            continue
        if member in cls.model_computed_fields:
            parts.append("**Computed field** · Included in serialized output by default.")
        parts.append(f"::: {name}.{member}\n    options:\n      heading_level: 3")
    return "\n\n".join(parts)


def on_page_markdown(markdown, page, **kwargs):
    if page.file.src_uri.startswith("models/"):
        return re.sub(r"^::: (skport\.[\w.]+)$", render_model, markdown, flags=re.MULTILINE)
    return markdown


def on_page_content(html, page, **kwargs):
    """Keep field searches in the class section that Material indexes."""
    if not page.file.src_uri.startswith("models/"):
        return html
    # Mkdocstrings closes its class wrapper before the extra Markdown is
    # rendered. Material otherwise assigns the table to the page introduction.
    soup = BeautifulSoup(html, "html.parser")
    for contract in soup.select(".model-contract"):
        owner = contract.find_previous_sibling()
        if not owner or "doc-class" not in owner.get("class", []):
            raise PluginError(f"Missing model heading before {contract.code.get_text()}")
        owner.append(contract)
    return str(soup)
