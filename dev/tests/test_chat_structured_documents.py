"""Tests cibles pour les parseurs structurés CSV/JSON (palier C2).

Ces tests precedent l'implementation de `dev/tools/nodes/extract_structured.py`
(TDD). Ils verifient : parsing, limites exact/+1, fiche (sheet) toujours
presente au-dela du seuil, segments CSV avec entete repete, segments JSON
avec JSON Pointer, decoupage des elements volumineux par enfants, contexte
total sans troncature silencieuse et locators FTS5.
"""

from __future__ import annotations

import csv
import io
import json
import math
import sys
from dataclasses import asdict
from pathlib import Path

import pytest

from dev.tools.nodes import extract_structured as structured

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import chat  # noqa: E402

# Seuils candidats (non verrouilles, revisables apres mesure - decision #139)
FILE_SIZE_LIMIT = 256 * 1024
CHAR_LIMIT = 200_000
CSV_MAX_LINES = 5_000
CSV_MAX_COLUMNS = 100
CSV_MAX_CELLS = 20_000
CSV_MAX_FIELD = 64 * 1024
SMALL_FILE_TOKENS = 6_000
SHEET_TOKENS = 1_000
SEGMENT_MIN_LINES = 3
SEGMENT_MAX_LINES = 10


def _csv(rows: list[list[str]], header: list[str] | None = None) -> str:
    lines = []
    if header is not None:
        lines.append(",".join(header))
    for row in rows:
        lines.append(",".join(row))
    return "\n".join(lines)


def _json_pointer(*parts: str) -> str:
    pointer = ""
    for part in parts:
        escaped = str(part).replace("~", "~0").replace("/", "~1")
        pointer += "/" + escaped
    return pointer


# -- Parsing de base --------------------------------------------------------

def test_csv_small_file_returns_sheet_and_one_segment() -> None:
    content = _csv([["a", "1"], ["b", "2"]], header=["clef", "valeur"])
    doc = structured.extract_csv_structured(content)

    assert doc.format == "csv"
    assert doc.size_bytes == len(content.encode("utf-8"))
    assert doc.lines == 3
    assert doc.columns == 2
    assert doc.is_partial is False
    assert len(doc.segments) == 1
    assert doc.segments[0].pointer == ""
    assert doc.segments[0].content.startswith("clef,valeur")
    assert doc.sheet is not None
    assert doc.sheet["format"] == "csv"
    assert doc.sheet["lines"] == 3
    assert doc.sheet["columns"] == 2


def test_json_small_file_returns_sheet_and_segments() -> None:
    content = json.dumps({"nom": "Citadelle", "items": [1, 2, 3]})
    doc = structured.extract_json_structured(content)

    assert doc.format == "json"
    assert doc.is_partial is False
    assert len(doc.segments) == 2  # "nom" et "items"
    assert doc.segments[0].pointer == _json_pointer("nom")
    assert doc.segments[0].content == '{"nom": "Citadelle"}'
    assert doc.segments[1].pointer == _json_pointer("items")
    assert doc.sheet is not None
    assert doc.sheet["format"] == "json"
    assert doc.sheet["keys"] == ["nom", "items"]
    assert doc.sheet["types"] == ["string", "array"]
    assert doc.sheet["examples"]
    assert doc.sheet["tokens"] <= SHEET_TOKENS


# -- Limites exactes et +1 --------------------------------------------------

def test_csv_exact_max_lines_accepted() -> None:
    rows = [["v"]] * (CSV_MAX_LINES - 1)  # + header = CSV_MAX_LINES
    content = _csv(rows, header=["col"])
    doc = structured.extract_csv_structured(content)
    assert doc.lines == CSV_MAX_LINES
    assert doc.is_partial is False


def test_csv_max_lines_plus_one_rejected() -> None:
    rows = [["v"]] * CSV_MAX_LINES  # + header = CSV_MAX_LINES + 1
    content = _csv(rows, header=["col"])
    with pytest.raises(structured.StructuredError, match="lignes"):
        structured.extract_csv_structured(content)


def test_csv_exact_max_columns_accepted() -> None:
    rows = [["v"] * CSV_MAX_COLUMNS]
    content = _csv(rows)
    doc = structured.extract_csv_structured(content)
    assert doc.columns == CSV_MAX_COLUMNS


def test_csv_max_columns_plus_one_rejected() -> None:
    rows = [["v"] * (CSV_MAX_COLUMNS + 1)]
    content = _csv(rows)
    with pytest.raises(structured.StructuredError, match="colonnes"):
        structured.extract_csv_structured(content)


def test_csv_exact_max_cells_accepted() -> None:
    rows = [["v"] * 100 for _ in range(200)]
    content = _csv(rows, header=["col"] * 100)
    doc = structured.extract_csv_structured(content)
    assert doc.lines == 201
    assert doc.columns == 100


def test_csv_rejects_row_with_missing_columns() -> None:
    content = _csv([["one"]], header=["first", "second"])

    with pytest.raises(structured.StructuredError, match="colonnes"):
        structured.extract_csv_structured(content)


def test_csv_max_cells_plus_one_rejected() -> None:
    # 201 lignes de donnees + entete = 201 lignes, 100 colonnes => 20 100 cellules
    rows = [["v"] * 100 for _ in range(201)]
    content = _csv(rows, header=["col"] * 100)
    with pytest.raises(structured.StructuredError, match="cellules"):
        structured.extract_csv_structured(content)


def test_csv_field_exact_limit_accepted() -> None:
    long_field = "x" * CSV_MAX_FIELD
    content = _csv([[long_field]], header=["col"])
    doc = structured.extract_csv_structured(content)
    assert long_field in doc.segments[0].content


def test_csv_field_plus_one_limit_rejected() -> None:
    long_field = "x" * (CSV_MAX_FIELD + 1)
    content = _csv([[long_field]], header=["col"])
    with pytest.raises(structured.StructuredError, match="champ"):
        structured.extract_csv_structured(content)


def test_csv_field_limit_counts_utf8_bytes() -> None:
    field = "é" * (CSV_MAX_FIELD // 2) + "x"
    content = _csv([[field]], header=["col"])

    with pytest.raises(structured.StructuredError, match="champ"):
        structured.extract_csv_structured(content)


def test_csv_header_repetition_cannot_expand_worker_result_unboundedly() -> None:
    header = ["h" * 60_000] * 3
    rows = [["v"] * 3 for _ in range(30)]
    content = _csv(rows, header=header)

    with pytest.raises(structured.StructuredLimitError, match="segmenté"):
        structured.extract_csv_structured(content)


def test_csv_rejects_data_row_wider_than_header_limit() -> None:
    content = _csv([["v"] * (CSV_MAX_COLUMNS + 1)], header=["col"])

    with pytest.raises(structured.StructuredError, match="colonnes"):
        structured.extract_csv_structured(content)


def test_csv_segments_round_trip_quoted_commas_quotes_and_newlines() -> None:
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["name", "note"])
    writer.writerow(["Alice, Bob", 'said "hi"\nthen left'])
    content = output.getvalue()

    doc = structured.extract_csv_structured(content)
    rows = list(csv.reader(io.StringIO(doc.segments[0].content)))

    assert rows == [
        ["name", "note"],
        ["Alice, Bob", 'said "hi"\nthen left'],
    ]
    assert doc.lines == 3
    assert doc.segments[0].line_start == 2
    assert doc.segments[0].line_end == 3


# -- Segments CSV : entete repete, 3-10 lignes ------------------------------

def test_csv_segments_repeat_header_and_respect_line_window() -> None:
    rows = [["v", str(i)] for i in range(25)]
    content = _csv(rows, header=["clef", "valeur"])
    doc = structured.extract_csv_structured(content)

    assert len(doc.segments) > 1
    for segment in doc.segments:
        # Chaque segment commence par l'en-tete
        assert segment.content.startswith("clef,valeur\n")
        # Nombre de lignes de donnees dans le segment (entete exclu)
        data_lines = segment.content.count("\n")
        assert 1 <= data_lines <= SEGMENT_MAX_LINES


def test_csv_minimum_segment_lines_when_possible() -> None:
    rows = [["v", str(i)] for i in range(5)]
    content = _csv(rows, header=["clef", "valeur"])
    doc = structured.extract_csv_structured(content)

    # Un seul segment de 5 lignes de donnees, dans la fenetre [3, 10]
    assert len(doc.segments) == 1
    assert doc.segments[0].content.count("\n") == 5


# -- Segments JSON : JSON Pointer, decoupage par enfants -------------------

def test_json_segments_have_pointers() -> None:
    content = json.dumps({"a": 1, "b": {"c": 2}, "d": [3, 4]})
    doc = structured.extract_json_structured(content)

    pointers = {segment.pointer for segment in doc.segments}
    assert _json_pointer("a") in pointers
    assert _json_pointer("b") in pointers
    assert _json_pointer("d") in pointers


def test_json_pointer_escapes_slash_and_tilde_in_keys() -> None:
    doc = structured.extract_json_structured(json.dumps({"a/b~c": 1}))

    assert doc.segments[0].pointer == _json_pointer("a/b~c")


def test_json_large_element_split_by_children_keeps_pointer() -> None:
    # Un enfant trop gros (dict avec beaucoup d'entrees) declenche le decoupage
    # par enfants en conservant le chemin du parent.
    big_dict = {f"k_{i}": i for i in range(2000)}
    content = json.dumps({"grande_liste": [big_dict]})
    doc = structured.extract_json_structured(content)

    assert doc.is_partial is True
    segments = [
        s
        for s in doc.segments
        if s.pointer.startswith(_json_pointer("grande_liste"))
    ]
    assert len(segments) > 1
    for segment in segments:
        assert segment.pointer.startswith(_json_pointer("grande_liste"))


# -- Fiche (sheet) ----------------------------------------------------------

def test_sheet_always_present_above_small_file_threshold() -> None:
    # 4999 lignes de donnees + entete = 5000 lignes (limite exacte)
    # Fichier > ~24 000 octets => is_partial True par taille
    content = _csv([["x" * 10, "y" * 10]] * 4999, header=["a", "b"])
    doc = structured.extract_csv_structured(content)

    assert doc.sheet is not None
    assert doc.sheet["format"] == "csv"
    assert doc.sheet["size_bytes"] == doc.size_bytes
    assert doc.sheet["lines"] == doc.lines
    assert doc.sheet["columns"] == doc.columns
    assert doc.is_partial is True


def test_sheet_contains_examples_and_statistics() -> None:
    content = _csv([["nom", "age"], ["Alice", "30"], ["Bob", "25"]])
    doc = structured.extract_csv_structured(content)

    sheet = doc.sheet
    assert "examples" in sheet or "exemples" in sheet
    assert isinstance(sheet.get("lines"), int)
    assert isinstance(sheet.get("columns"), int)
    assert sheet["headers"] == ["nom", "age"]
    assert sheet["column_types"] == ["text", "text"]
    assert sheet["tokens"] <= SHEET_TOKENS


# -- Pas de troncature silencieuse -----------------------------------------

def test_large_csv_is_partial_with_segments_not_silent_truncation() -> None:
    # Fichier > ~24 000 octets pour etre vraiment partiel (option C),
    # avec moins de 5000 lignes pour rester sous la limite de lignes.
    rows = [["v", str(i) * 20] for i in range(1500)]
    content = _csv(rows, header=["clef", "valeur"])
    doc = structured.extract_csv_structured(content)

    assert doc.size_bytes > SMALL_FILE_TOKENS * 4
    assert doc.is_partial is True
    assert len(doc.segments) > 1
    # Tous les segments ensemble doivent couvrir les donnees (sans perte silencieuse).
    # Chaque segment a l'entete repete, donc count("\n") = lignes de donnees.
    total_data_lines = sum(s.content.count("\n") for s in doc.segments)
    assert total_data_lines == len(rows)


def test_large_json_is_partial_with_segments() -> None:
    # Fichier > ~24 000 octets pour etre vraiment partiel (option C)
    content = json.dumps({f"clef_{i}": "v" * 200 for i in range(500)})
    doc = structured.extract_json_structured(content)

    assert doc.is_partial is True
    assert len(doc.segments) > 1
    pointers = {s.pointer for s in doc.segments}
    assert len(pointers) == 500


# -- Rejets -----------------------------------------------------------------

def test_invalid_csv_rejected() -> None:
    # Pas de structure CSV valide (chaine vide)
    with pytest.raises(structured.StructuredError):
        structured.extract_csv_structured("")


def test_invalid_json_rejected() -> None:
    with pytest.raises(structured.StructuredError, match="JSON"):
        structured.extract_json_structured("{pas de fermeture")


def test_json_duplicate_keys_rejected() -> None:
    content = '{"meme":1,"meme":2}'
    with pytest.raises(structured.StructuredError, match="dupliqu"):
        structured.extract_json_structured(content)


def test_control_character_rejected() -> None:
    # Caractère de contrôle C0 (tabulation verticale) dans le JSON
    with pytest.raises(structured.StructuredError, match="contrôle|controle"):
        structured.extract_json_structured('{"a":"' + "\x0b" + '"}')


def test_file_size_limit_rejected() -> None:
    content = "x" * (FILE_SIZE_LIMIT + 1)
    with pytest.raises(structured.StructuredError, match="taille|octets"):
        structured.extract_csv_structured(content)


def test_json_exact_file_size_limit_is_accepted() -> None:
    content = '"' + "é" * ((FILE_SIZE_LIMIT - 2) // 2) + '"'

    assert len(content.encode("utf-8")) == FILE_SIZE_LIMIT
    assert structured.extract_json_structured(content).size_bytes == FILE_SIZE_LIMIT


def test_json_file_size_limit_plus_one_is_rejected() -> None:
    content = '"' + "é" * ((FILE_SIZE_LIMIT - 2) // 2) + "x" + '"'

    with pytest.raises(structured.StructuredLimitError, match="octets"):
        structured.extract_json_structured(content)


def test_json_exact_character_limit_is_accepted() -> None:
    content = '"' + "x" * (CHAR_LIMIT - 2) + '"'

    assert len(content) == CHAR_LIMIT
    assert structured.extract_json_structured(content).size_bytes == CHAR_LIMIT


def test_char_limit_rejected() -> None:
    content = "a,b\n" + "x," * (CHAR_LIMIT // 2)
    with pytest.raises(structured.StructuredError, match="caracteres|200"):
        structured.extract_csv_structured(content)


# -- Budget et tokens -------------------------------------------------------

def test_total_tokens_are_reported_and_positive() -> None:
    content = _csv([["a", "1"], ["b", "2"]], header=["clef", "valeur"])
    doc = structured.extract_csv_structured(content)

    assert doc.total_tokens is not None
    assert doc.total_tokens > 0
    assert math.isfinite(doc.total_tokens)


def test_segments_sum_respects_budget_without_silent_loss() -> None:
    rows = [["v", str(i)] for i in range(30)]
    content = _csv(rows, header=["clef", "valeur"])
    doc = structured.extract_csv_structured(content)

    assert doc.total_segments == len(doc.segments)
    assert all(s.tokens is not None and s.tokens > 0 for s in doc.segments)


@pytest.mark.parametrize("bad_content", ["not json", "[1,", '{"a":]', "123,456"])
def test_malformed_inputs_raise_structured_error(bad_content: str) -> None:
    with pytest.raises(structured.StructuredError):
        structured.extract_json_structured(bad_content)


@pytest.mark.parametrize("bad_number", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_json_rejects_non_finite_numbers(bad_number: str) -> None:
    with pytest.raises(structured.StructuredError):
        structured.extract_json_structured(bad_number)


@pytest.mark.parametrize(
    "escaped",
    [
        r"\u0000",
        r"\u0001",
        r"\u001f",
        r"\u007f",
        r"\u0080",
        r"\u009f",
        r"\ud800",
        r"\udfff",
    ],
)
def test_json_rejects_decoded_controls_and_unpaired_surrogates(escaped: str) -> None:
    with pytest.raises(structured.StructuredError):
        structured.extract_json_structured('{"value":"' + escaped + '"}')


@pytest.mark.parametrize(
    "escaped",
    [
        r"\u0000",
        r"\u0001",
        r"\u007f",
        r"\u0080",
        r"\u009f",
        r"\ud800",
        r"\udfff",
    ],
)
def test_json_rejects_decoded_controls_and_surrogates_in_keys(escaped: str) -> None:
    with pytest.raises(structured.StructuredError):
        structured.extract_json_structured('{"' + escaped + '":1}')


def test_json_accepts_escaped_whitespace_controls_and_valid_surrogate_pair() -> None:
    doc = structured.extract_json_structured(
        r'{"text":"tab\tline\nreturn\r","emoji":"\ud83d\ude00"}'
    )

    assert any("😀" in segment.content for segment in doc.segments)


def test_small_structured_context_includes_original_document_in_full() -> None:
    source = '{"nom":"Citadelle"}'
    parsed = structured.extract_json_structured(source)
    stored = json.dumps(
        {"source": source, "document": asdict(parsed)},
        ensure_ascii=False,
    )

    context, is_partial = chat._build_document_context(
        stored,
        "nom",
        {"format": "json"},
    )

    assert context == source
    assert is_partial is False


def test_structured_context_retrieval_keeps_json_pointer_and_coverage() -> None:
    document = {
        "source": '{"special":"specialtarget","unrelated":"otherterm"}',
        "document": {
            "format": "json",
            "size_bytes": 30_000,
            "lines": 1,
            "columns": 0,
            "is_partial": True,
            "segments": [
                {
                    "pointer": "/special",
                    "content": '{"special":"specialtarget"}',
                    "tokens": 8,
                    "line_start": None,
                    "line_end": None,
                },
                {
                    "pointer": "/unrelated",
                    "content": '{"unrelated":"otherterm"}',
                    "tokens": 8,
                    "line_start": None,
                    "line_end": None,
                },
            ],
            "sheet": {"format": "json", "keys": ["special", "unrelated"]},
            "total_tokens": 7000,
            "total_segments": 2,
        },
    }

    context, is_partial = chat._build_document_context(
        json.dumps(document),
        "specialtarget",
        {"format": "json"},
    )

    assert is_partial is True
    assert '"keys":["special","unrelated"]' in context
    assert "JSON Pointer /special" in context
    assert "specialtarget" in context
    assert "otherterm" not in context
    assert "1/2 segments consultés" in context
