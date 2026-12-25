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
from dataclasses import asdict, dataclass, field
from typing import Any


class StructuredError(ValueError):
    """Erreur de parsing ou de limite de document structuré."""


class StructuredLimitError(StructuredError):
    """Un document ou son résultat segmenté dépasse une limite d'import."""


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
MAX_SEGMENT_CHARS = 4_000
# Reserve the other half of the worker response cap for the sheet and envelope.
MAX_SEGMENT_SERIALIZED_BYTES = 512 * 1024
SHEET_MAX_FIELDS = 12
SHEET_SAMPLE_CHARS = 64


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
    return max(1, len(text) // 4) if text else 0


def _text_size_bytes(text: str) -> int:
    try:
        return len(text.encode("utf-8", errors="strict"))
    except UnicodeEncodeError as exc:
        raise StructuredError("Le document contient du texte non UTF-8.") from exc


def _append_segment(
    segments: list[Segment],
    segment: Segment,
    serialized_bytes: int,
) -> int:
    segment_bytes = len(
        json.dumps(asdict(segment), ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
    )
    if serialized_bytes + segment_bytes > MAX_SEGMENT_SERIALIZED_BYTES:
        raise StructuredLimitError("Le résultat segmenté dépasse sa limite.")
    segments.append(segment)
    return serialized_bytes + segment_bytes


def _csv_record(cells: list[str]) -> str:
    output = io.StringIO(newline="")
    csv.writer(output, lineterminator="\n").writerow(cells)
    return output.getvalue().removesuffix("\n")


def _sheet_common(
    fmt: str,
    size_bytes: int,
    lines: int,
    columns: int,
    examples: list[Any] | None = None,
) -> dict[str, Any]:
    return {
        "format": fmt,
        "size_bytes": size_bytes,
        "lines": lines,
        "columns": columns,
        "tokens": _count_tokens(json.dumps({"format": fmt})),
        "examples": examples or [],
    }


def _sheet_label(value: str) -> str:
    if len(value) <= SHEET_SAMPLE_CHARS:
        return value
    return f"[texte de {len(value)} caractères]"


def _json_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    return "object"


def _json_example(value: Any) -> Any:
    if isinstance(value, str):
        return _sheet_label(value)
    if isinstance(value, list):
        return f"tableau ({len(value)} éléments)"
    if isinstance(value, dict):
        return f"objet ({len(value)} clés)"
    return value


def _finalize_sheet(sheet: dict[str, Any]) -> None:
    sheet["tokens"] = _count_tokens(
        json.dumps(
            {key: value for key, value in sheet.items() if key != "tokens"},
            ensure_ascii=False,
        )
    )
    if sheet["tokens"] > SHEET_TOKENS:
        raise StructuredLimitError("La fiche du document dépasse sa limite.")


def _reject_invalid_text(text: str) -> None:
    """Rejette NUL, contrôles C0/C1, DEL et substituts isolés."""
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
        if 0x80 <= code <= 0x9F:
            raise StructuredError(
                f"Caractère de contrôle C1 rejeté (U+{code:04X})."
            )
        if 0xD800 <= code <= 0xDFFF:
            raise StructuredError(
                f"Substitut Unicode isolé rejeté (U+{code:04X})."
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


def _reject_json_constant(value: str) -> None:
    raise StructuredError(f"Constante JSON invalide : {value}")


def _validate_json_values(value: Any, depth: int = 0) -> None:
    if depth > 100:
        raise StructuredLimitError("Le document JSON est trop profondément imbriqué.")
    if isinstance(value, str):
        _reject_invalid_text(value)
    if isinstance(value, float) and not math.isfinite(value):
        raise StructuredError("Les nombres JSON doivent être finis.")
    if isinstance(value, dict):
        for key, child in value.items():
            _reject_invalid_text(key)
            _validate_json_values(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            _validate_json_values(child, depth + 1)


def extract_csv_structured(content: str) -> StructuredDocument:
    """Parse un document CSV et retourne sa fiche + ses segments.

    Les segments répètent l'en-tête et contiennent entre 3 et 10 lignes de
    données. Aucune troncature silencieuse : la somme des lignes de données
    des segments égale le nombre total de lignes de données.
    """
    if not isinstance(content, str):
        raise StructuredError("Le contenu doit être une chaîne.")
    _reject_invalid_text(content)
    size_bytes = _text_size_bytes(content)
    if size_bytes > FILE_SIZE_LIMIT_BYTES:
        raise StructuredLimitError(
            f"Le fichier dépasse la limite de {FILE_SIZE_LIMIT_BYTES} octets."
        )
    if len(content) > CHAR_LIMIT:
        raise StructuredLimitError(
            f"Le document dépasse {CHAR_LIMIT} caractères."
        )

    reader = csv.reader(io.StringIO(content, newline=""), strict=True)
    records: list[tuple[list[str], int, int]] = []
    header: list[str] | None = None
    last_line = 0
    cell_count = 0
    try:
        for row in reader:
            line_start = last_line + 1
            last_line = reader.line_num
            if last_line > CSV_MAX_LINES:
                raise StructuredLimitError(
                    f"Le fichier dépasse {CSV_MAX_LINES} lignes."
                )
            if not row:
                raise StructuredError("Le fichier contient une ligne CSV vide.")
            if len(row) > CSV_MAX_COLUMNS:
                raise StructuredLimitError(
                    f"Le fichier dépasse {CSV_MAX_COLUMNS} colonnes."
                )
            for cell in row:
                if _text_size_bytes(cell) > CSV_MAX_FIELD:
                    raise StructuredLimitError(
                        f"Un champ dépasse {CSV_MAX_FIELD} octets."
                    )
            if header is None:
                header = row
                continue
            if len(row) != len(header):
                raise StructuredError(
                    "Le nombre de colonnes diffère de l'en-tête CSV."
                )
            cell_count += len(row)
            if cell_count > CSV_MAX_CELLS:
                raise StructuredLimitError(
                    f"Le fichier dépasse {CSV_MAX_CELLS} cellules."
                )
            records.append((row, line_start, last_line))
    except csv.Error as exc:
        raise StructuredError("CSV invalide.") from exc

    if header is None:
        raise StructuredError("Le fichier CSV est vide.")
    columns = len(header)
    if columns == 0:
        raise StructuredError("L'en-tête CSV ne contient aucune colonne.")

    segments: list[Segment] = []
    header_line = _csv_record(header)
    current = [header_line]
    current_lines = 0
    current_start: int | None = None
    current_end: int | None = None
    serialized_bytes = 0
    for row, line_start, line_end in records:
        if (
            current_lines >= SEGMENT_MIN_LINES
            and current_lines + 1 > SEGMENT_MAX_LINES
        ):
            serialized_bytes = _append_segment(
                segments,
                Segment(
                    pointer="",
                    content="\n".join(current),
                    tokens=_count_tokens("\n".join(current)),
                    line_start=current_start,
                    line_end=current_end,
                ),
                serialized_bytes,
            )
            current = [header_line]
            current_lines = 0
            current_start = None
        if current_start is None:
            current_start = line_start
        current.append(_csv_record(row))
        current_lines += 1
        current_end = line_end

    if current_lines > 0:
        _append_segment(
            segments,
            Segment(
                pointer="",
                content="\n".join(current),
                tokens=_count_tokens("\n".join(current)),
                line_start=current_start,
                line_end=current_end,
            ),
            serialized_bytes,
        )

    total_data_rows = sum(
        len(list(csv.reader(io.StringIO(segment.content, newline=""), strict=True)))
        - 1
        for segment in segments
    )
    if total_data_rows != len(records):
        raise StructuredError("Perte de données lors de la segmentation CSV.")

    sheet = _sheet_common(
        "csv",
        size_bytes,
        last_line,
        columns,
        examples=[
            [_sheet_label(cell) for cell in row[:5]]
            for row, _, _ in records[:3]
        ],
    )
    sheet["rows"] = len(records)
    sheet["headers"] = [
        _sheet_label(cell) for cell in header[:SHEET_MAX_FIELDS]
    ]
    sheet["column_types"] = ["text"] * len(sheet["headers"])
    if columns > SHEET_MAX_FIELDS:
        sheet["columns_omitted"] = columns - SHEET_MAX_FIELDS
    sheet["empty_cells"] = sum(
        cell == "" for row, _, _ in records for cell in row
    )
    _finalize_sheet(sheet)

    total_tokens = _count_tokens(content) + sum(s.tokens for s in segments)

    is_partial = len(content) // 4 > SMALL_FILE_TOKENS

    return StructuredDocument(
        format="csv",
        size_bytes=size_bytes,
        lines=last_line,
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
    size_bytes = _text_size_bytes(content)
    if size_bytes > FILE_SIZE_LIMIT_BYTES:
        raise StructuredLimitError(
            f"Le fichier dépasse la limite de {FILE_SIZE_LIMIT_BYTES} octets."
        )
    if len(content) > CHAR_LIMIT:
        raise StructuredLimitError(
            f"Le document dépasse {CHAR_LIMIT} caractères."
        )

    try:
        decoded = json.loads(
            content,
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
    except StructuredError:
        raise
    except RecursionError as exc:
        raise StructuredLimitError(
            "Le document JSON est trop profondément imbriqué."
        ) from exc
    except ValueError as exc:
        raise StructuredError(f"JSON invalide : {exc}") from exc
    _validate_json_values(decoded)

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
        keys = list(decoded.keys())
        sheet["keys"] = [_sheet_label(key) for key in keys[:SHEET_MAX_FIELDS]]
        sheet["types"] = [
            _json_type(value)
            for value in list(decoded.values())[:SHEET_MAX_FIELDS]
        ]
        sheet["top_level_elements"] = len(decoded)
        if len(keys) > SHEET_MAX_FIELDS:
            sheet["keys_omitted"] = len(keys) - SHEET_MAX_FIELDS
        sheet["examples"] = [
            {
                "key": _sheet_label(key),
                "type": _json_type(value),
                "value": _json_example(value),
            }
            for key, value in list(decoded.items())[:3]
        ]
    elif isinstance(decoded, list):
        sheet["items"] = len(decoded)
        sheet["top_level_elements"] = len(decoded)
        sheet["types"] = [_json_type(value) for value in decoded[:SHEET_MAX_FIELDS]]
        sheet["examples"] = [
            {
                "pointer": f"/{index}",
                "type": _json_type(value),
                "value": _json_example(value),
            }
            for index, value in enumerate(decoded[:3])
        ]
    else:
        sheet["top_level_elements"] = 1
        sheet["types"] = [_json_type(decoded)]
        sheet["examples"] = [
            {
                "pointer": "/",
                "type": _json_type(decoded),
                "value": _json_example(decoded),
            }
        ]
    _finalize_sheet(sheet)

    total_tokens = _count_tokens(content) + sum(s.tokens for s in segments)

    is_partial = len(content) // 4 > SMALL_FILE_TOKENS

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
    serialized_bytes: int = 0,
) -> int:
    """Parcourt le JSON décodé et crée des segments avec JSON Pointer."""
    if depth > 100:
        raise StructuredLimitError("Le document JSON est trop profondément imbriqué.")
    if isinstance(value, dict):
        for key, child in value.items():
            escaped_key = str(key).replace("~", "~0").replace("/", "~1")
            child_pointer = (
                f"{pointer}/{escaped_key}" if pointer else f"/{escaped_key}"
            )
            content = json.dumps({key: child}, ensure_ascii=False)
            if len(content) > MAX_SEGMENT_CHARS:
                # Élément trop gros : découper par enfants en gardant le chemin
                serialized_bytes = _walk_json(
                    child,
                    child_pointer,
                    segments,
                    depth + 1,
                    serialized_bytes,
                )
            else:
                serialized_bytes = _append_segment(
                    segments,
                    Segment(
                        pointer=child_pointer,
                        content=content,
                        tokens=_count_tokens(content),
                    ),
                    serialized_bytes,
                )
    elif isinstance(value, list):
        for index, child in enumerate(value):
            child_pointer = f"{pointer}/{index}" if pointer else f"/{index}"
            content = json.dumps([child], ensure_ascii=False)
            if len(content) > MAX_SEGMENT_CHARS:
                serialized_bytes = _walk_json(
                    child,
                    child_pointer,
                    segments,
                    depth + 1,
                    serialized_bytes,
                )
            else:
                serialized_bytes = _append_segment(
                    segments,
                    Segment(
                        pointer=child_pointer,
                        content=content,
                        tokens=_count_tokens(content),
                    ),
                    serialized_bytes,
                )
    else:
        content = json.dumps(value, ensure_ascii=False)
        serialized_bytes = _append_segment(
            segments,
            Segment(
                pointer=pointer or "/",
                content=content,
                tokens=_count_tokens(content),
            ),
            serialized_bytes,
        )
    return serialized_bytes
