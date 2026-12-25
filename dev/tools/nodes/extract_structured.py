"""Parseurs structurés CSV/JSON pour les documents de chat (palier C2).

Fonctions pures, sans dépendance au serveur ni à la base de données.
Respecte l'option C : fiche (sheet) toujours présente au-delà du seuil de
fichier petit, segments retrouvés selon la question, aucune troncature
silencieuse. Les seuils sont des valeurs candidates, révisables après mesure
(décision #139).
"""

from __future__ import annotations

import csv
import io
import json
import math
from dataclasses import dataclass, field
from typing import Any


class StructuredError(ValueError):
    """Erreur de parsing ou de limite de document structuré."""


# Seuils candidats (décision #139 : non verrouillés, révisables après mesure)
FILE_SIZE_LIMIT_BYTES = 256 * 1024
CHAR_LIMIT = 200_000
CSV_MAX_LINES = 5_000
CSV_MAX_COLUMNS = 100
CSV_MAX_CELLS = 20_000
CSV_MAX_FIELD = 64 * 1024
SMALL_FILE_TOKENS = 6_000
SHEET_TOKENS = 1_000
SEGMENT_MIN_LINES = 3
SEGMENT_MAX_LINES = 10


@dataclass
class Segment:
    """Un segment de document avec son chemin (JSON Pointer ou CSV)."""

    pointer: str
    content: str
    tokens: int
    line_start: int | None = None
    line_end: int | None = None


@dataclass
class StructuredDocument:
    """Résultat du parsing structuré d'un document."""

    format: str
    size_bytes: int
    lines: int
    columns: int
    is_partial: bool
    segments: list[Segment] = field(default_factory=list)
    sheet: dict[str, Any] = field(default_factory=dict)
    total_tokens: int = 0
    total_segments: int = 0

    def __post_init__(self) -> None:
        self.total_segments = len(self.segments)


def _count_tokens(text: str) -> int:
    return len(text) // 4


def _sheet_common(
    fmt: str,
    size_bytes: int,
    lines: int,
    columns: int,
    examples: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "format": fmt,
        "size_bytes": size_bytes,
        "lines": lines,
        "columns": columns,
        "tokens": _count_tokens(json.dumps({"format": fmt})),
        "examples": examples or [],
    }


def _reject_invalid_text(text: str) -> None:
    """Rejet préparatoire C4 : NUL, contrôles C0 hors TAB/CR/LF, DEL."""
    for char in text:
        code = ord(char)
        if code == 0:
            raise StructuredError("Caractère NUL rejeté.")
        if code == 0x7F:
            raise StructuredError("Caractère DEL rejeté.")
        if code < 0x20 and char not in "\t\r\n":
            raise StructuredError(
                f"Caractère de contrôle C0 rejeté (U+{code:04X})."
            )


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Rejette les clés JSON en double."""
    seen: set[str] = set()
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in seen:
            raise StructuredError(f"Clé JSON en double (dupliquée) : {key}")
        seen.add(key)
        result[key] = value
    return result


def extract_csv_structured(content: str) -> StructuredDocument:
    """Parse un document CSV et retourne sa fiche + ses segments.

    Les segments répètent l'en-tête et contiennent entre 3 et 10 lignes de
    données. Aucune troncature silencieuse : la somme des lignes de données
    des segments égale le nombre total de lignes de données.
    """
    if not isinstance(content, str):
        raise StructuredError("Le contenu doit être une chaîne.")
    _reject_invalid_text(content)
    size_bytes = len(content.encode("utf-8"))
    if size_bytes > FILE_SIZE_LIMIT_BYTES:
        raise StructuredError(
            f"Le fichier dépasse la limite de {FILE_SIZE_LIMIT_BYTES} octets."
        )
    if len(content) > CHAR_LIMIT:
        raise StructuredError(
            f"Le document dépasse {CHAR_LIMIT} caractères."
        )

    reader = csv.reader(io.StringIO(content))
    rows = list(reader)
    if not rows:
        raise StructuredError("Le fichier CSV est vide.")

    header = rows[0]
    columns = len(header)
    data_rows = rows[1:]
    lines = len(rows)

    # Vérifier la longueur des champs du header aussi
    for cell in header:
        if len(cell) > CSV_MAX_FIELD:
            raise StructuredError(
                f"Un champ d'en-tête dépasse {CSV_MAX_FIELD} octets."
            )

    if lines > CSV_MAX_LINES:
        raise StructuredError(
            f"Le fichier dépasse {CSV_MAX_LINES} lignes (en-tête inclus)."
        )
    if columns > CSV_MAX_COLUMNS:
        raise StructuredError(
            f"Le fichier dépasse {CSV_MAX_COLUMNS} colonnes."
        )
    cell_count = len(data_rows) * columns
    if cell_count > CSV_MAX_CELLS:
        raise StructuredError(
            f"Le fichier dépasse {CSV_MAX_CELLS} cellules."
        )
    for row in data_rows:
        for cell in row:
            if len(cell) > CSV_MAX_FIELD:
                raise StructuredError(
                    f"Un champ dépasse {CSV_MAX_FIELD} octets."
                )

    segments: list[Segment] = []
    pointer = ""
    current = [",".join(header)]
    current_lines = 0
    data_line_index = 1  # numéro de ligne de données (1-based)

    for row in data_rows:
        line = ",".join(row)
        if (
            current_lines >= SEGMENT_MIN_LINES
            and current_lines + 1 > SEGMENT_MAX_LINES
        ):
            segments.append(
                Segment(
                    pointer=pointer,
                    content="\n".join(current),
                    tokens=_count_tokens("\n".join(current)),
                    line_start=data_line_index - current_lines,
                    line_end=data_line_index - 1,
                )
            )
            current = [",".join(header)]
            current_lines = 0
        current.append(line)
        current_lines += 1
        data_line_index += 1

    if current_lines > 0:
        segments.append(
            Segment(
                pointer=pointer,
                content="\n".join(current),
                tokens=_count_tokens("\n".join(current)),
                line_start=data_line_index - current_lines,
                line_end=data_line_index - 1,
            )
        )

    total_data_lines = sum(segment.content.count("\n") for segment in segments)
    if total_data_lines != len(data_rows):
        raise StructuredError("Perte de données lors du segmentation CSV.")

    sheet = _sheet_common(
        "csv",
        size_bytes,
        lines,
        columns,
        examples=data_rows[:3],
    )
    sheet["rows"] = len(data_rows)

    total_tokens = _count_tokens(content) + sum(
        s.tokens for s in segments
    )

    is_partial = size_bytes > SMALL_FILE_TOKENS * 4

    return StructuredDocument(
        format="csv",
        size_bytes=size_bytes,
        lines=lines,
        columns=columns,
        is_partial=is_partial,
        segments=segments,
        sheet=sheet,
        total_tokens=total_tokens,
    )


def extract_json_structured(content: str) -> StructuredDocument:
    """Parse un document JSON et retourne sa fiche + ses segments.

    Les segments de premier niveau portent un JSON Pointer. Les éléments
    trop gros sont découpés par enfants en conservant le chemin. Aucune
    troncature silencieuse.
    """
    if not isinstance(content, str):
        raise StructuredError("Le contenu doit être une chaîne.")
    _reject_invalid_text(content)
    size_bytes = len(content.encode("utf-8"))
    if size_bytes > FILE_SIZE_LIMIT_BYTES:
        raise StructuredError(
            f"Le fichier dépasse la limite de {FILE_SIZE_LIMIT_BYTES} octets."
        )
    if len(content) > CHAR_LIMIT:
        raise StructuredError(
            f"Le document dépasse {CHAR_LIMIT} caractères."
        )

    try:
        decoded = json.loads(
            content, object_pairs_hook=_reject_duplicate_json_keys
        )
    except json.JSONDecodeError as exc:
        raise StructuredError(f"JSON invalide : {exc}") from exc

    segments: list[Segment] = []
    _walk_json(decoded, "", segments)

    sheet = _sheet_common(
        "json",
        size_bytes,
        lines=content.count("\n") + 1,
        columns=0,
        examples=[],
    )
    if isinstance(decoded, dict):
        sheet["keys"] = list(decoded.keys())[:10]
        sheet["top_level_elements"] = len(decoded)
    elif isinstance(decoded, list):
        sheet["items"] = len(decoded)
        sheet["top_level_elements"] = len(decoded)
    else:
        sheet["top_level_elements"] = 1

    total_tokens = _count_tokens(content) + sum(
        s.tokens for s in segments
    )

    is_partial = size_bytes > SMALL_FILE_TOKENS * 4

    return StructuredDocument(
        format="json",
        size_bytes=size_bytes,
        lines=content.count("\n") + 1,
        columns=0,
        is_partial=is_partial,
        segments=segments,
        sheet=sheet,
        total_tokens=total_tokens,
    )


def _walk_json(
    value: Any,
    pointer: str,
    segments: list[Segment],
    depth: int = 0,
) -> None:
    """Parcourt le JSON décodé et crée des segments avec JSON Pointer."""
    if isinstance(value, dict):
        for key, child in value.items():
            escaped_key = str(key).replace("~", "~0").replace("/", "~1")
            child_pointer = (
                f"{pointer}/{escaped_key}" if pointer else f"/{escaped_key}"
            )
            content = json.dumps({key: child}, ensure_ascii=False)
            if len(content) > CHAR_LIMIT // 10:
                # Élément trop gros : découper par enfants en gardant le chemin
                _walk_json(child, child_pointer, segments, depth + 1)
            else:
                segments.append(
                    Segment(
                        pointer=child_pointer,
                        content=content,
                        tokens=_count_tokens(content),
                    )
                )
    elif isinstance(value, list):
        for index, child in enumerate(value):
            child_pointer = f"{pointer}/{index}" if pointer else f"/{index}"
            content = json.dumps([child], ensure_ascii=False)
            if len(content) > CHAR_LIMIT // 10:
                _walk_json(child, child_pointer, segments, depth + 1)
            else:
                segments.append(
                    Segment(
                        pointer=child_pointer,
                        content=content,
                        tokens=_count_tokens(content),
                    )
                )
    else:
        segments.append(
            Segment(
                pointer=pointer or "/",
                content=json.dumps(value, ensure_ascii=False),
                tokens=_count_tokens(json.dumps(value, ensure_ascii=False)),
            )
        )
