"""Tests des nœuds SQL en lecture seule et de recherche Web non configurée."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from nodes.query_sql import query_sql
from nodes.search_web import search_web


def test_query_sql_returns_select_rows_as_dicts():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE items (id INTEGER, name TEXT)")
    conn.execute("INSERT INTO items VALUES (?, ?)", (1, "Nexxus"))

    rows = query_sql(
        conn,
        "SELECT name FROM items WHERE id = ?",
        (1,),
    )

    assert rows == [{"name": "Nexxus"}]
    conn.close()


def test_query_sql_refuses_non_select_and_preserves_data():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE items (id INTEGER)")
    conn.execute("INSERT INTO items VALUES (1)")

    with pytest.raises(
        ValueError,
        match="Seules les requêtes SELECT sont autorisées",
    ):
        query_sql(conn, "DELETE FROM items")

    assert conn.execute("SELECT id FROM items").fetchall() == [(1,)]
    conn.close()


def test_search_web_retourne_resultats_mockes():
    faux_reponse = {
        "AbstractText": "Le langage Python est un langage de programmation.",
        "AbstractURL": "https://duckduckgo.com/python",
        "AbstractSource": "DuckDuckGo",
        "RelatedTopics": [
            {
                "Text": "Python (langage)",
                "FirstURL": "https://duckduckgo.com/python-langage",
            },
            {"Text": "Guide Python", "FirstURL": "https://duckduckgo.com/guide-python"},
        ],
    }

    mock_response = MagicMock()
    mock_response.__enter__.return_value = mock_response
    mock_response.read = MagicMock(
        return_value=json.dumps(faux_reponse).encode("utf-8")
    )

    with patch("urllib.request.urlopen", return_value=mock_response):
        results = search_web("Python")

    assert len(results) >= 1
    assert results[0]["title"] == "DuckDuckGo"
    assert results[0]["snippet"] == "Le langage Python est un langage de programmation."
    assert results[0]["url"] == "https://duckduckgo.com/python"


def test_search_web_erreur_reseau_levne_runtime_error():
    with patch(
        "urllib.request.urlopen",
        side_effect=OSError("pas de réseau"),
    ):
        with pytest.raises(RuntimeError, match="Recherche Web échouée"):
            search_web("Python")
