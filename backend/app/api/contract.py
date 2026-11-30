"""Contrato OpenAPI usado para gerar os tipos do frontend (Spec 0016, B-256).

O Pydantic só marca como obrigatório no esquema o campo sem valor padrão. Campos com
``default_factory`` (listas e dicionários, como ``config`` de uma etapa ou ``metrics`` de um resumo)
ficariam opcionais, embora o backend **sempre** os devolva. Aqui eles passam a constar como
obrigatórios, para que os tipos gerados no frontend digam a verdade sobre as respostas.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel


def _app_models() -> dict[str, type[BaseModel]]:
    def walk(cls: type[BaseModel]) -> Iterator[type[BaseModel]]:
        for sub in cls.__subclasses__():
            yield sub
            yield from walk(sub)

    return {m.__name__: m for m in walk(BaseModel) if m.__module__.startswith("app.")}


def mark_factory_defaults_required(schema: dict[str, Any]) -> dict[str, Any]:
    models = _app_models()
    for name, component in schema.get("components", {}).get("schemas", {}).items():
        model = models.get(name)
        props = component.get("properties")
        if model is None or not props:
            continue
        required = list(component.get("required", []))
        for field_name, info in model.model_fields.items():
            key = info.serialization_alias or info.alias or field_name
            if info.default_factory is not None and key in props and key not in required:
                required.append(key)
        if required:
            component["required"] = sorted(required)
    return schema


def install_contract_openapi(application: FastAPI) -> None:
    """Troca o gerador do /openapi.json pelo contrato com os defaults de fábrica obrigatórios."""
    original = application.openapi

    def contract_openapi() -> dict[str, Any]:
        if application.openapi_schema is None:
            application.openapi_schema = mark_factory_defaults_required(original())
        return application.openapi_schema

    application.openapi = contract_openapi  # type: ignore[method-assign]
