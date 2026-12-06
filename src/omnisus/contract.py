"""The library's public outputs as one JSON document, for consumers outside Python (#250)."""

from __future__ import annotations

import hashlib
from typing import Any

from omnisus._version import __version__
from omnisus.metadata import canonical_json, describe_dataset
from omnisus.products import Product, describe_datasets, products
from omnisus.research import municipality_join_key_sql, reference_join_sql
from omnisus.sources._base import ScopeKey
from omnisus.transforms.analytics import SourceContext, analytical_projection, harmonised_inputs

CONTRACT_VERSION = "1.0.0"
"""Version of the export's shape; ``docs/dicionario/schemas/contract.schema.json`` checks it."""


def _projection(name: str, dictionary: dict[str, Any]) -> dict[str, Any] | None:
    """``analytical_projection`` for a relation that has every input column, whose date
    inputs are not ``DATE`` and whose sources are validated; ``None`` without rules.

    Only a date input's type changes an expression (``DATE`` is read as is, any other
    type as text), so the inputs are passed as ``VARCHAR``. The expressions depend on
    whether every source is validated, not on which one, so the first validated source
    stands for all of them.
    """
    rules = dictionary["analytics"]
    if not rules:
        return None
    inputs = sorted({field for fields in harmonised_inputs(rules).values() for field in fields})
    observed = dict.fromkeys(inputs, "VARCHAR")
    contexts = [
        SourceContext(
            ScopeKey(source.get("uf"), source["ano"], source.get("mes")),
            source["release"],
            source["source_sha256"],
        )
        for source in rules.get("validated_sources", [])[:1]
    ]
    projection = analytical_projection(name, observed_schema=observed, scopes=contexts)
    return {
        "inputs": inputs,
        "rule_version": projection.rule_version,
        "metadata_hash": projection.metadata_hash,
        "columns": [
            {"name": c.name, "sql_type": c.sql_type, "expression": c.expression}
            for c in projection.columns
        ],
        "unavailable": [{"field": u.field, "reason": u.reason} for u in projection.unavailable],
    }


def _product(product: Product, summary: dict[str, Any] | None) -> dict[str, Any]:
    try:
        dictionary: dict[str, Any] | None = describe_dataset(product.name)
    except FileNotFoundError:
        dictionary = None
    fields = [] if dictionary is None else dictionary["schema"]["fields"]
    return {
        "name": product.name,
        "scope_fields": list(product.scope_fields),
        "policies": list(product.policies),
        "reconcile_by": product.reconcile_by,
        "inventory": product.inventory,
        "summary": summary,
        "dictionary": dictionary,
        "analytical_projection": None
        if dictionary is None
        else _projection(product.name, dictionary),
        "reference_joins": {
            field["name"]: reference_join_sql(product.name, field["name"])
            for field in fields
            if len(field.get("foreignKeys", [])) == 1
        },
    }


def contract() -> dict[str, Any]:
    """Every product with its dictionary, projection SQL and joins, as one JSON document.

    For a reader of the lake outside Python, e.g. DuckDB from another language. It is
    composed of the public functions and changes only when they do. Works offline.
    ``content`` holds ``products``: one entry per :func:`~omnisus.products` value, in
    that order, with its ``name`` (the lake relation), ``scope_fields``, ``policies``,
    ``reconcile_by``, ``inventory``, ``summary`` (its :func:`~omnisus.describe_datasets`
    row, ``None`` outside the FTP registry), ``dictionary``
    (:func:`~omnisus.describe_dataset`, ``None`` without a packaged dictionary),
    ``analytical_projection`` and ``reference_joins`` (``{field:``
    :func:`~omnisus.reference_join_sql` ``}``, unpinned, alias ``d``, lake ``lake``).
    ``content`` also holds ``municipality_join_key_sql``: ``{"6": sql, "7": sql}`` from
    :func:`~omnisus.municipality_join_key_sql`, where the column is ``"{column}"``;
    put the column name, with any ``"`` doubled, in place of ``{column}``.

    ``analytical_projection`` is ``None`` for a dataset without analytical rules;
    otherwise it is :func:`~omnisus.analytical_projection` (``rule_version``,
    ``metadata_hash``, ``columns``, ``unavailable``) with the input columns it read
    (``inputs``). That SQL holds for a relation that has every input column, none of
    the date inputs (``dictionary.analytics.dates``) typed ``DATE`` in its ``DESCRIBE``,
    and only validated sources: every source in it must be in
    ``dictionary.analytics.validated_sources`` (ADR 0003). Otherwise call the function.

    Returns:
        A new dict with ``contract_version`` (this shape, ``"1.0.0"``),
        ``omnisus_version``, ``content`` and ``content_sha256``: the SHA-256 of
        ``content`` as UTF-8 JSON with sorted keys, no spaces and no ASCII escapes.
        Two exports with equal ``content_sha256`` have equal content, whatever the
        version. ``omnisus contract`` prints the same document in that encoding.

    Examples:
        >>> import omnisus as sus
        >>> exported = sus.contract()
        >>> sorted(exported)
        ['content', 'content_sha256', 'contract_version', 'omnisus_version']
        >>> sim = next(p for p in exported["content"]["products"] if p["name"] == "sim_obitos")
        >>> sim["analytical_projection"]["rule_version"]
        '1.2.0'
    """
    summaries = {row["name"]: row for row in describe_datasets().to_dicts()}
    content = {
        "products": [_product(product, summaries.get(product.name)) for product in products()],
        "municipality_join_key_sql": {
            str(digits): municipality_join_key_sql("{column}", digits=digits) for digits in (6, 7)
        },
    }
    return {
        "contract_version": CONTRACT_VERSION,
        "omnisus_version": __version__,
        "content": content,
        "content_sha256": hashlib.sha256(canonical_json(content)).hexdigest(),
    }
