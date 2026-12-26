"""Journal de sécurité dédié pour les événements [security]."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from paths import get_data_dir

SECURITY_LOG_FILE = get_data_dir() / "security.log"


def log_security(event: str, detail: str | None = None) -> None:
    """Écrit un événement de sécurité dans le journal dédié security.log.

    Le fichier est créé s'il est absent et ouvert en ajout (append). Aucun
    contenu de conversation, mot de passe ou secret n'est journalisé.

    Les erreurs d'écriture (droits, disque) sont absorbées en interne afin de
    ne jamais perturber l'appelant : le journal de sécurité est un bonus
    d'audit, jamais une cause de panne fonctionnelle.
    """
    try:
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%fZ")
        line = f"[{timestamp}] [security] {event}"
        if detail:
            line += f": {detail}"
        line += "\n"
        SECURITY_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with SECURITY_LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(line)
    except OSError:
        pass
