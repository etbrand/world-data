# Generated copy of py-common/worlddata_core/text.py: edit that file, then run
# `python scripts/sync_shared.py` from the repository root.
"""Text helpers."""

import unicodedata

import pandas as pd


def sort_key(name: str) -> str:
    """A key that sorts names as people (and R's locale-aware order()) do:
    accents and case ignored, so "Côte d'Ivoire" comes after "Costa Rica",
    not after "Czechia" as plain string order puts it."""
    decomposed = unicodedata.normalize("NFKD", name)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def none_for_missing(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """`df` with None, not NaN, for missing values in text `columns`: pandas
    turns None into NaN when it builds a frame, and NaN is truthy, so
    `if row["flag"]` would be wrong."""
    for col in columns:
        df[col] = df[col].astype("object").where(df[col].notna(), None)
    return df


def sort_by_name(df: pd.DataFrame, column: str = "name") -> pd.DataFrame:
    """`df` in name order (see sort_key()), renumbered."""
    return df.sort_values(column, key=lambda s: s.map(sort_key), kind="stable").reset_index(drop=True)
