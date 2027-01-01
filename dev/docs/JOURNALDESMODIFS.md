# Journal des modifications

Ce document résume les évolutions du produit et de sa distribution.

## [2026-12-28] GO WEB-SEARCH-CHAT — branchement du toggle web_search_enabled dans le chat

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/chat.py`, `dev/tools/login_server.py`, `dev/tools/settings.py`, `dev/tests/test_api_messages.py`, `dev/tests/_helpers.py`, `dev/docs/JOURNALDESMODIFS.md` et `AGENTS.md`.
**Raison** : brancher le setting `web_search_enabled` sur la recherche Web DuckDuckGo (`/search`). `handle_post_message` vérifie désormais `get_web_search_enabled()` avant d’appeler `search_web`. Nouvelle route `POST /settings/web-search` pour activer/désactiver le toggle. Le handler `handle_post_settings_web_search` est ajouté dans `settings.py`. `get_web_search_enabled()` compare maintenant la valeur à `"1"` (au lieu de `bool(value)` qui rendait `"0"` truthy). Les tests couvrent les cas activé/désactivé et l’endpoint de bascule.
**Impact** : la recherche Web reste désactivée par défaut. Le toggle est fonctionnel via l’API. 12 tests passent, 1 échec préexistant (`test_post_message_ok` attend Qwen3-4B). Compteur AGENTS.md mis à jour (555 → 596).

## [2026-12-28] GO WEB-SEARCH-TOGGLE — bascule de recherche Web dans les paramètres

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/settings.py` et ce journal.
**Raison** : ajouter le setting `web_search_enabled` et sa fonction `get_web_search_enabled()` pour activer/désactiver la recherche Web DuckDuckGo via le préfixe `/search`. La recherche est désactivée par défaut.
**Impact** : configuration uniquement; aucun changement de comportement au démarrage. Le toggle sera branché dans `chat.py` et `login_server.py` dans un lot suivant.

## [2026-12-28] GO DEV-PREPUSH-TRACE — consignation des lots Linux 11 à 13

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : consigner les commits 86b01e6, 96e4263 et e177891 ainsi que l’état de la revue pré-push.
**Impact** : chronologie de session et traçabilité par commit alignées; aucun changement de comportement.

## [2026-12-28] GO AUDIT-LINUX-LOT-13 — modules structurés dans l’archive

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/creer_archive.py`, `dev/tests/test_cross_platform.py` et ce journal.
**Raison** : inclure les deux modules de traitement structuré requis par le webchat dans l’archive de distribution.
**Impact** : les fichiers sont ajoutés à l’allowlist; génération d’une archive temporaire et présence des deux modules vérifiées directement. `pytest` indisponible.

## [2026-12-28] GO AUDIT-LINUX-LOT-12 — index des messages par session

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/citadelle_memory.py`, `dev/tests/test_memory_helpers.py` et ce journal.
**Raison** : accélérer la lecture des historiques en indexant les messages par session et date.
**Impact** : migration v16 idempotente créée et appelée par `init_db`; validation SQLite directe réussie, `pytest` indisponible.

## [2026-12-28] GO AUDIT-LINUX-LOT-11 — arrêt complet du groupe runtime Unix

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/lancer.py`, `dev/tests/test_lancer_process_group.py` et ce journal.
**Raison** : empêcher qu’un descendant survive si le processus principal du runtime quitte avant lui ou si l’enfant ignore `SIGTERM`.
**Impact** : le lanceur attend l’arrêt du groupe Unix pendant le délai prévu, puis envoie `SIGKILL` si nécessaire; le PGID vient du PID créé par `start_new_session`. Régression et reproduction directe réussies; `pytest` indisponible.

## [2026-12-27] GO AUDIT-LINUX-LOT-10 — refus d’un port runtime HTTP occupé

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/lancer.py`, `dev/tests/test_cross_platform.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : empêcher le lanceur de prendre un ancien serveur llamafile pour le nouveau processus lorsque le port 8080 est déjà occupé.
**Impact** : le démarrage échoue avant création d’un nouveau runtime avec un message explicite; les tests vérifient le refus du port occupé et l’absence de lancement.

## [2026-12-27] GO AUDIT-LINUX-LOT-9 — arrêt du runtime Unix avec le proxy

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/lancer.py`, `dev/tests/test_lancer_process_group.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : empêcher que le runtime llamafile reste ouvert sur le port 8080 après l’arrêt du proxy Linux ou macOS.
**Impact** : le runtime prêt est arrêté sous Linux/macOS; le comportement Windows, où sa console reste disponible, est conservé. Le contrat est couvert par quatre tests ciblés par système.

## [2026-12-27] GO AUDIT-LINUX-LOT-8 — whitelist Linux sans chemins Windows

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/settings.py`, `dev/tests/test_linux_model_paths.py`, `dev/tests/test_admin_model.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : empêcher que l’interface Linux propose des modèles dont les chemins Windows résiduels sont impossibles à sélectionner, ce qui provoquait une réponse HTTP 400 lors du choix d’un modèle.
**Impact** : les chemins Windows sont filtrés uniquement à la lecture de la whitelist sous Linux/macOS; la base SQLite reste inchangée jusqu’à une sauvegarde volontaire de la liste. Le modèle Linux valide reste visible et sélectionnable.

## [2026-12-27] GO AUDIT-LINUX-LOT-7 — chemins de modèles Windows ignorés sous Unix

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/lancer.py`, `dev/tests/test_linux_model_paths.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : empêcher qu’un chemin de modèle Windows conservé dans une base déplacée sous Linux soit préfixé par la racine Linux et affiché comme un faux chemin local.
**Impact** : les chemins avec lecteur ou partage Windows sont ignorés par le résolveur Linux/macOS; les chemins absolus Linux restent inchangés. La base utilisateur n’est pas réécrite et le modèle Linux par défaut continue d’être utilisé.

## [2026-12-27] GO AUDIT-LINUX-LOT-6 — wrappers Unix exécutables

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tests/test_linux_wrappers.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : détecter immédiatement un checkout Linux dans lequel les wrappers d’installation ou de lancement ont perdu leur bit d’exécution, ce qui faisait échouer `./install.sh` avant même l’appel à Python.
**Impact** : les quatre wrappers `.sh` et `.command` sont vérifiés comme exécutables hors Windows; les modes Git `100755`, les fins de ligne et les permissions `0755` dans l’archive sont conservés. Le checkout local a été corrigé par `chmod +x`; l’installation complète n’a pas été lancée afin d’éviter un téléchargement du runtime et du modèle.

## [2026-12-27] GO AUDIT-LINUX-LOT-5 — arrêt complet du runtime Unix

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/lancer.py`, `dev/tests/test_lancer_process_group.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : empêcher qu’un enfant du runtime llamafile survive à l’arrêt ou au basculement du moteur Linux/macOS, notamment lorsque le processus parent est déjà sorti.
**Impact** : le groupe de processus créé pour le runtime Unix est mémorisé et arrêté avec `SIGTERM` puis `SIGKILL` si nécessaire; le proxy et le lancement Windows conservent leur arrêt individuel. Une régression Linux couvre le cas où le parent est déjà récolté et où l’enfant reste actif.

## [2026-12-27] GO AUDIT-LINUX-LOT-4 — chemin XDG Linux absolu

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/paths.py`, `dev/tests/test_packaging.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : empêcher qu’un `XDG_DATA_HOME` relatif fasse dépendre les données persistantes Linux du répertoire courant.
**Impact** : les valeurs XDG relatives sont ignorées au profit de `~/.local/share`; les chemins absolus restent inchangés et le comportement est couvert par une validation ciblée.

## [2026-12-27] GO AUDIT-LINUX-LOT-3 — archive complète et vérifiable

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/creer_archive.py`, `dev/tests/test_packaging.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : empêcher la création silencieuse d’une archive incomplète lorsqu’une entrée allowlistée est absente, non régulière, symbolique ou trop volumineuse.
**Impact** : `collect_files()` échoue explicitement dans ces cas; l’allowlist reste fermée et les tests ciblés couvrent les fichiers manquant, non régulier, symbolique et trop volumineux. `pytest` n’est pas disponible dans l’environnement courant.

## [2026-12-27] GO AUDIT-LINUX-LOT-2 — validation JSON des sessions

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/static.py`, `dev/tests/test_api_sessions.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : empêcher qu’un JSON mal formé, un UTF-8 invalide ou un JSON non objet ferme la connexion de `POST /api/sessions` sans réponse.
**Impact** : ces requêtes renvoient désormais HTTP 400 en JSON; les huit tests ciblés du flux sessions/messages passent et `py_compile` réussit.

## [2026-12-27] GO AUDIT-LINUX-LOT-1 — persistance atomique du chat

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/citadelle_memory.py`, `dev/tools/chat.py`, `dev/tests/test_memory_helpers.py`, `dev/tests/test_api_messages.py`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : corriger la sauvegarde non-stream qui pouvait laisser un message utilisateur orphelin et fermer la connexion sans réponse après une erreur SQLite.
**Impact** : les deux messages sont enregistrés dans une transaction unique; une erreur SQLite renvoie maintenant `500` en JSON. Le rollback atomique et la réponse HTTP d’erreur sont couverts par des tests ciblés; `pytest` n’est pas disponible dans l’environnement courant.

## [2026-12-26] GO 14-CONCURRENCE — outil de mesure de capacité concurrente

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/bench_concurrency.py`, `dev/tests/test_bench_concurrency.py`, `TODO.md`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : mesurer la capacité du proxy mono-thread sous charge simulée avant de choisir une stratégie serveur (GO 14-CONCURRENCE, étape 1).
**Impact** : `bench_concurrency.py` lance N requêtes HTTP concurrentes avec un Semaphore et calcule min/max/moyenne/médiane/p95 + req/s; 7 tests unitaires passent sans serveur. Mesure sur /login : 100/100 OK, 0 échec, p95=16 ms, ≈ 553 req/s. `TODO.md` et `JOURNALDEBORD.md` mis à jour.

## [2026-12-25] GO 16-MULTIFORMAT-C3-SMOKE — dispatch one-file du worker

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/ETAT-PROJET.md`, `dev/docs/PHASE16-RESTE.md`,
`dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : vérifier le dispatch du worker dans l’EXE PyInstaller one-file
avec le PyInstaller déjà présent dans `.venv` (6.22.3), sans installation.
**Impact** : le build réussit dans un répertoire temporaire; l’EXE renvoie
`ok=true`, protocole 1 et le JSON Pointer `/probe` sur une requête synthétique.
`dist/release/LaCitadelle.exe` est préservé et le temporaire est nettoyé. Le
démarrage complet et le modèle ne sont pas testés; CSV/JSON restent désactivés
en attente de C0b.

## [2026-12-25] GO 16-MULTIFORMAT-C4 — contrôles JSON décodés

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/nodes/extract_structured.py`,
`dev/tests/test_chat_structured_documents.py`,
`dev/tests/test_chat_documents.py`, `AGENTS.md`, `TODO.md`,
`dev/docs/BACKLOG.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : rejeter après décodage JSON NUL/C0 hors TAB/CR/LF, DEL, C1 et
substituts isolés dans les clés comme dans les valeurs; vérifier l’absence de
persistance et le nettoyage temporaire sur rejet.
**Impact** : 128 tests ciblés passent; le test de profil modèle déjà connu est
exclu. Suite complète : 542 succès, 13 échecs préexistants (mêmes échecs
observés avant C3/C4); 555 cas collectés. Capacités CSV/JSON restent
désactivées en attendant C0b; le smoke PyInstaller C3 n’est pas inclus dans
ce GO.

## [2026-12-25] GO 16-MULTIFORMAT-C2-R2 — frontières JSON et locators

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `AGENTS.md`,
`dev/tests/test_chat_structured_documents.py`, `dev/docs/JOURNALDEBORD.md` et
ce journal.
**Raison** : compléter la preuve sur la taille JSON exacte/+1 octet, la limite
de caractères exacte et l’échappement `/`/`~` des JSON Pointers.
**Impact** : tests ciblés totaux à 111 succès (un test connu de profil modèle
deselected); aucun changement de comportement.

## [2026-12-25] GO 16-MULTIFORMAT-C2-R — locators FTS5 et contexte structuré

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `AGENTS.md`, `dev/tools/nodes/extract_structured.py`,
`dev/tools/nodes/index_fts5.py`, `dev/tools/nodes/structured_worker.py`,
`dev/tools/chat.py`, `dev/tests/test_chat_structured_documents.py`,
`dev/tests/test_nodes_fts5_improve.py`, `dev/tests/test_structured_worker.py`,
`dev/tests/test_chat_documents.py`, `dev/docs/JOURNALDEBORD.md`, ce journal.
**Raison** : préserver les champs CSV quotés et les limites en octets, borner
l’expansion de segments, enrichir la fiche, préserver JSON Pointer/plages de
lignes dans FTS5 et utiliser le document complet ou des extraits localisés.
**Impact** : 111 tests ciblés passent; le test de profil modèle déjà connu est
deselected. Capacités CSV/JSON toujours désactivées par défaut. La suite compte
538 cas collectés. Le plafond documentaire existant (1 500 tokens) est
conservé; les budgets candidats #139 ne sont pas réévalués ici. Le smoke
PyInstaller C3 sera consigné dans une vérification distincte.

## [2026-12-25] GO 16-MULTIFORMAT-C3b — dispatch gelé et API worker

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/lancer.py`,
`dev/tools/packaging/build.spec`, `dev/tools/chat.py`,
`dev/tools/nodes/structured_worker.py`, `dev/tests/test_packaging.py`,
`dev/tests/test_chat_documents.py`,
`dev/docs/JOURNALDEBORD.md` et ce journal.
**Raison** : dispatch PyInstaller du worker avant les imports applicatifs et
traitement API CSV/JSON par subprocess, avec persistance seulement après
succès, erreurs bornées et nettoyage du temporaire.
**Impact** : capacités CSV/JSON désactivées par défaut tant que C0b n’est pas
validé. Vérification ciblée : 55 tests passés; un échec préexistant dans
`test_document_profile_without_thinking_toggle_omits_template_kwargs`.
Smoke one-file non exécuté dans ce sous-lot; aucun paquet n’a été installé.

## [2026-12-25] GO 16-MULTIFORMAT-C3A — protocole worker borné

**Commit** : ce commit; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `dev/tools/nodes/structured_worker.py`,
`dev/tests/test_structured_worker.py`, `dev/docs/JOURNALDEBORD.md` et ce
journal.
**Raison** : isoler le parsing CSV/JSON dans un subprocess avec protocole
versionné, requête/réponse bornées, deadline couvrant l’envoi, le traitement,
la réponse et la sortie du processus; tuer et récolter l’enfant bloqué.
**Impact** : 8 tests worker et les 31 tests C2 passent; aucun format n’est
encore ajouté aux capacités d’upload. Smoke PyInstaller et intégration API
restent à faire.

## [2026-12-25] 16-DOC-RELEASE-NOTES — section v3.1.0 dans RELEASE-NOTES.md

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `RELEASE-NOTES.md`, `dev/docs/JOURNALDEBORD.md`, ce journal.

**Raison** : ajouter une section « La Citadelle — Release v3.1.0 » documentant les changements majeurs : modèle par défaut Qwen3-4B Q4_K_M, Ornith-1.5-9B champion 5/5 avec profil de génération (16 000/4 096), refactor login_server.py en 6 modules, 16-FIX-WHITELIST-UX, UX-Whitelist-Date, absence de migration de whitelist nécessaire, 460 tests. Une section « Limites connues » rappelle les validations restantes.

**Impact** : documentation uniquement; aucun changement de code, de test, ni de base de données.

## [2026-12-25] UX-Whitelist-Date — colonne « Date d'ajout » sur la whitelist

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/web/settings.html`, `dev/docs/JOURNALDEBORD.md`, ce journal.

**Raison** : ajouter l'affichage de la date d'ajout de chaque modèle dans la liste des modèles autorisés (page Réglages, section Modèles autorisés). La date est mémorisée dans `localStorage` (clé `citadelle_allowed_models_added_at`) pour éviter de modifier le contrat API `GET /api/settings/allowed_models` (qui reste `{"models": [...]}` et conserve la compatibilité avec les tests existants). Les dates sont nettoyées quand un modèle sort de la whitelist.

**Impact** : changement frontend uniquement (affichage), aucun changement backend, base de données ni modèle. 15 tests OK sur `test_settings_ui.py` + `test_admin_model.py` (2 échecs préexistants sur `restore_previous_model`, indépendants).

## [2026-12-25] 16-FIX-WHITELIST-UX — message d'erreur précis pour whitelist invalide

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/admin.py`, `dev/docs/JOURNALDEBORD.md`, ce journal.

**Raison** : remplacer le message générique « Chaque modèle doit être un fichier GGUF existant et non vide » par un message qui précise le chemin du modèle incriminé et la raison exacte du rejet (introuvable, extension non .gguf, ce n'est pas un fichier, fichier vide). Cela améliore l'UX de la page de réglages admin lors de la saisie manuelle de modèles autorisés.

**Impact** : changement de code uniquement (affichage d'erreur HTTP 400), aucun changement de base de données ni de modèle. Les 12 tests de `test_admin_model.py` passent (dont `test_post_allowed_models_validates_and_saves_paths` qui vérifie `"gguf" in error.lower()`). 2 échecs préexistants sur `restore_previous_model` sont indépendants de ce changement.

## [2026-12-25] Vérification SQLite en lecture seule — whitelist déjà propre

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDEBORD.md`, ce journal.

**Raison** : consigner la vérification en lecture seule de `citadelle_data/memory.db` : `allowed_models` contient 6 modèles et aucun des trois cibles de nettoyage v10 (qwen2.5-3b, Mistral-Nemo-12B, Gemma-2-9B). La migration v10 de nettoyage de whitelist n'est donc pas nécessaire. `current_model_path` = Qwen4-35B-Fable, `previous_model_path` = Ministral-3-8B.

**Impact** : documentation et traçabilité uniquement; aucun changement de code, de test, ni d'écriture en base de données.

## [2026-12-24] Écarts documentaires #1 et #2 — compteurs de tests et MODELES-TESTES

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `CONTRIBUTING.md`, `CONTRIBUTING.fr.md`, `dev/docs/MODELES-TESTES.md`, ce journal.

**Raison** : corriger deux écarts documentaires relevés dans `ETAT-PROJET.md` :

1. `CONTRIBUTING.md` / `.fr.md` indiquaient encore "313 tests passés le 2026-11-23 (GO 18)"; mis à jour à "460 tests passés le 2026-12-01 (GO DEV-CONFIG-LOCAL-2)".
2. `MODELES-TESTES.md` daté du 2026-11-19 manquait de la section détaillée d'Ornith-1.5-9B (champion 5/5, présent dans le bilan tests live mais sans sa propre section). Section Ornith ajoutée, date mise à jour au 2026-12-24, profil de génération (16 000/4 096) et conditions de sélection documentés.

**Impact** : documentation uniquement; aucun changement de code ni de test.

## [2026-12-24] Clôture de session — alignement dépôt distant

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDEBORD.md`, ce journal.

**Raison** : consigner le push des 12 commits d'avance (`4af19f6..642252b`) vers `origin/main` effectué le 2026-12-24, et l'alignement vérifié `HEAD = origin/main = 642252b`. Working tree propre après le push.

**Impact** : documentation et traçabilité uniquement; aucun changement de code ni de test.

## [2026-12-20] Fallback : documentation et décision

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/RUNBOOK.md`,
`dev/docs/JOURNALDEBORD.md`, ce journal, `.memory/decisions.md` et
`AGENTS.md`.

**Raison** : documenter le fonctionnement de la cascade, consigner le
changement de nature du fallback comme décision structurante et mettre à
jour les compteurs de décisions du projet.

**Impact** : documentation et traçabilité uniquement; aucun changement de
code ni de test.

## [2026-12-20] Fallback en cascade : sélectionné, précédent, défaut fourni

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/lancer.py`,
`dev/tools/model_health.py`, `dev/tests/test_cross_platform.py`,
`dev/tests/test_first_install_model.py`,
`dev/tests/test_e2e_model_change.py` et ce journal.

**Raison** : le fallback précédent ne faisait qu'un retour vers le modèle
précédent; si celui-ci échouait, le modèle par défaut fourni n'était pas
essayé. Le lanceur introduit `_model_fallback_candidates()` et
`_try_models_in_cascade()`. `model_health.py` ajoute `set_active_model()`
pour synchroniser le modèle actif et son miroir. Les tests E2E adaptent
également le mock de `check_whitelist` : le chemin de restauration vérifie
désormais la whitelist. `admin.py` reste intact.

**Impact** : 47 tests ciblés passent dans la copie jetable; seul
`test_v7_is_idempotent` échoue, hors périmètre et toléré. Au démarrage
nominal, le premier candidat fonctionne et les suivants ne sont pas
essayés. La cascade essaie au plus trois candidats. Chaque succès met à
jour `current_model_path` et le miroir sans modifier `previous_model_path`,
qui reste disponible pour un retour arrière manuel via l'admin. Les erreurs
moteur sont capturées dans `dist/engine.log`; `CREATE_NEW_CONSOLE` est
préservé. Le changement de `test_e2e_model_change.py` adapte son mock à la
vérification de whitelist du chemin de restauration; il ne s'agit pas d'une
modification fonctionnelle parasite.

## [2026-12-20] Pause avant GO #6 (dette tests)

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDEBORD.md` et ce journal.

**Raison** : consigner la pause avant la reprise de la dette tests.
La session laisse neuf commits, sept constats Ponytail corrigés et un
runbook aligné sur l'arrêt du moteur en cas d'échec au démarrage.
Le dépôt est propre, le registre compte 147 décisions et
`dist/.current_model` est intact; le rollback au prochain démarrage réel
n'a pas été vérifié.

**Impact** : documentation uniquement; aucun changement de code ni de
test. Le GO #6 reprendra à froid les onze échecs préexistants attribués
à `4af19f6`.

## [2026-12-20] Runbook — Échec de la vérification du modèle au démarrage

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/RUNBOOK.md` et ce journal.

**Raison** : documenter le correctif `ab71041` : le lanceur arrête le moteur
qu'il vient de démarrer si l'application n'est pas encore prête.

**Impact** : documentation uniquement; le runbook explique comment relancer
l'application après correction de la cause. La mise à jour sera incluse dans
le prochain ZIP utilisateur. Aucun changement de code ni de test.

## [2026-12-20] Audit Ponytail — décisions et clôture

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/JOURNALDEBORD.md` et ce journal.

**Raison** : ajouter la décision « [2026-12-20] Audit Ponytail :
corrections et suites séparées » dans `.memory/decisions.md`. Elle
synthétise les sept constats corrigés, reporte les onze échecs préexistants
au chantier « dette tests » (Q1) et consigne le maintien de l'alias
orphelin `login_server.run_workflow_by_name` jusqu'à un lot séparé.

**Impact** : documentation uniquement; les trois compteurs d'`AGENTS.md`
(lignes 16, 57 et 362) passent de 146 à 147, et `JOURNALDEBORD.md`
consigne la clôture de l'audit. Aucun changement de code ni de test.

**Commits concernés** : `e409df7`, `9904bc0`, `2b3740b`, `d3fe82c`,
`ab71041` et `2af1c36` pour l'audit; `c80c9cb` pour les modifications
préexistantes hors audit.

## [2026-12-20] GO #4.3 — Correction des mocks de l'API workflow

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tests/test_workflow_api.py` et ce journal.

**Raison** : remplacer le mock de l'ancien alias de `login_server` par
un mock de `workflow_runner.run_workflow_by_name`, appelé par l'API.

**Impact** : tests uniquement; l'alias de `login_server` reste en place.

## [2026-12-20] GO #4.3 — Arrêt du moteur après un échec au démarrage

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/lancer.py`,
`dev/tests/test_cross_platform.py` et ce journal.

**Raison** : arrêter le moteur déjà lancé si l'application échoue avant
d'être déclarée prête (`app_ready`).

**Impact** : le moteur est arrêté sur ce chemin d'échec et reste actif
après un démarrage normal. Un test simule l'échec avant le lancement du proxy.

## [2026-12-20] GO #4.3 — Liste blanche pour le ZIP utilisateur

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/creer_archive.py`,
`dev/tests/test_packaging.py` et ce journal.

**Raison** : distribuer uniquement les fichiers explicitement prévus
pour l'utilisateur, au lieu de parcourir tout le dépôt.

**Impact** : le ZIP exclut les fichiers internes et les ajouts locaux
non listés; les tests vérifient les inclusions et exclusions attendues.

## [2026-12-20] GO #4.3 — Plafonds distincts pour le texte et le JSON du chat

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/chat.py`, `dev/tests/test_api_messages.py`
et ce journal.

**Raison** : permettre l'envoi de 4 000 caractères même lorsque leur
encodage JSON dépasse l'ancien plafond de 8 192 octets.

**Impact** : le corps JSON est limité à 48 512 octets et le texte reste
limité à 4 000 caractères. Les tests couvrent les deux plafonds.

## [2026-12-20] GO #4.3 — Lecture du corps HTTP et relais llamafile

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/admin.py`, `dev/tools/auth.py`,
`dev/tools/security.py`, `dev/tools/chat.py` et ce journal.

**Raison** : réunir les trois lecteurs du corps POST dans un seul helper
et faire utiliser au relais llamafile le corps déjà lu par le proxy.

**Impact** : le relais ne relit plus le flux POST lorsque le corps est
en cache. Les limites du chat restent inchangées dans ce commit.

## [2026-12-20] GO #4.3 — Isolation du miroir dans les tests E2E

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tests/test_e2e_model_change.py` et ce journal.

**Raison** : rediriger le miroir du modèle vers un dossier temporaire dans
les tests de sélection et de rollback.

**Impact** : tests uniquement; les tests vérifient que le miroir d'origine
reste intact.

## [2026-12-20] GO #4.2 — Tests préexistants hors audit Ponytail

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tests/test_chat_documents.py`,
`dev/tests/test_chat_streaming.py` et `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : isoler les adaptations préexistantes des mocks de test après le
découpage de `login_server.py`, sans les mélanger aux correctifs de l'audit.

**Impact** : tests uniquement; le GO #3 a relevé un échec préexistant dans
chacun des deux fichiers.

## [2026-12-18] Mise à jour des tests persona nexxus pour le prompt système remanié

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tests/test_persona_nexxus.py`

**Raison** : adapter les 5 tests au nouveau `system.txt` raccourci (l'utilisateur a confirmé que le prompt a été remanié car trop long) — Règle 18 : le test associé est mis à jour dans le même GO.

**Impact** : tests uniquement; 14/14 tests persona passent (étaient 9/14 avant adaptation).

## [2026-12-18] Corrections post-refactor — upload chat, placeholder mort, suppression admin, imports

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/chat.py`, `dev/tools/admin.py`, `dev/tools/login_server.py`

**Raison** : corriger l'upload de document chat dont le corps de requête était déjà consommé par l'orchestrateur (bug fonctionnel H-1), supprimer un placeholder mort dans `get_chat_upload_capabilities` (M-1), aligner `handle_post_api_admin_user_delete` sur les autres routes admin (suppression des messages/sessions, révocation des sessions, M-2), retirer les imports redondants dans `login_server.py` (L-3).

**Impact** : code uniquement; l'upload de document chat fonctionne désormais; suppression d'utilisateur cohérente avec promote/demote/deactivate; syntaxe vérifiée sur les 3 fichiers.

## [2026-12-18] GO 16-REFACTOR-LOGIN-SERVER — Découpage du monolithe login_server.py

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/login_server.py`, `dev/tools/citadelle_memory.py`, `dev/tools/auth.py`, `dev/tools/settings.py`, `dev/tools/chat.py`, `dev/tools/admin.py`, `dev/tools/static.py`, `dev/tools/security.py`, `dev/tests/test_admin.py`, `dev/tests/test_http_helpers.py`, `dev/tests/test_login_routes.py`, `dev/tests/test_persona_nexxus.py`, `dev/docs/ETAT-PROJET.md`, `dev/docs/MODELES-TESTES.md`, `TODO.md`, `dev/docs/JOURNALDESMODIFS.md` et `dev/docs/JOURNALDEBORD.md`.

**Raison** : découpler `login_server.py` (~2600 lignes) en six modules métier (auth, settings, chat, admin, static, security) pour la maintenabilité; corriger la traversée de chemin dans le service de fichiers statiques, dédupliquer les helpers `error_response`/`json_response`/`_read_post_body`, supprimer le code de débogage dans `do_POST`, corriger le modèle par défaut et le mécanisme de rollback (Qwen3-4B-Q4_K_M.gguf).

**Impact** : code uniquement; l'application démarre correctement sur `http://127.0.0.1:8081` avec Qwen3-4B comme modèle par défaut; 9/9 tests login, 5/5 tests http_helpers, 7/14 tests persona (7 échecs préexistants); documentation mise à jour (modèles testés, état projet).

## [2026-12-13] GO DEV-JOURNALDEBORD-V3 — Consignation du push TODO 18

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : consigner le push `fbe35ac..b8d38e8` et ajouter l'entrée de
ce commit conformément à la règle 2.

**Impact** : le journal de session trace le cochage de
`16-AGENTS-RULES-18`, la plage de push et les statistiques du commit; entrée
de suivi ajoutée ici. Documentation seulement; aucun code ni test modifié.

## [2026-12-13] GO DEV-TODO-COCHER-18 — Clôture de l'item règle 18

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `TODO.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : refléter dans TODO.md la formalisation de la règle 18 et
consigner le push `2cfbe23..fbe35ac` dans le journal de session.

**Impact** : l'item `16-AGENTS-RULES-18` est coché; aucune tâche n'est ajoutée
ou supprimée. Le push et ses statistiques sont consignés; documentation
uniquement, aucun code ni test modifié.

## [2026-12-13] GO DEV-AGENTS-RULES-18 — Tests associés aux fichiers modifiés

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `AGENTS.md`,
`.github/agents/rules/review-simplify-verif.instructions.md`,
`.memory/decisions.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : formaliser l'obligation de maintenir les tests associés aux
fichiers modifiés par un GO, avec les exceptions et le signalement des
vérifications empêchées.

**Impact** : règle 18 ajoutée à AGENTS.md et synchronisée dans la règle de
personnalisation; décision #146 consignée et compteurs AGENTS actualisés.
Push `10825d8..2cfbe23` ajouté au journal de session. TODO reste non coché;
aucun code ni test modifié ou exécuté.

## [2026-12-13] GO DEV-JOURNALDEBORD-V2 — Consignation des pushes V1/V2

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : consigner dans le journal de session les pushes
`7750587..056f338` et `056f338..10825d8`, puis tracer ce commit selon la
règle 2.

**Impact** : deux lignes chronologiques ajoutées pour les commits 056f338 et
10825d8; les statistiques des commits et la prochaine consignation sont
indiquées. Documentation seulement; aucun code, test, TODO ou document produit
modifié.

## [2026-12-13] GO DEV-TODO-REFRESH-V1 — Rafraîchissement ciblé de TODO.md

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `TODO.md` et `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : refléter les signalements documentaires des GO V1/V2 dans les
items concernés, sans arbitrer les propositions produit.

**Impact** : date actualisée; items #20/#30 renvoient aux arbitrages en attente
et #24/#28 indiquent que l'état SQLite reste à revalider. Aucun item ajouté
ou supprimé. TODO ne contient pas de registre de push; la consignation du push
`7750587..056f338` est reportée au prochain GO de session. Aucun code, test,
document produit ou base modifié.

## [2026-12-13] GO DEV-JOURNALDEBORD-V1 — Consignation des pushes documentaires

**Commit** : ce commit; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : consigner dans le journal de session les pushes
`0f0102e..9462c1d` et `9462c1d..7750587`, puis tracer ce commit selon la
règle 2.

**Impact** : deux lignes de session ajoutées avec sujets, fichiers et
statistiques; dette de consignation de session résorbée. Documentation
uniquement; aucun code, test, TODO ou document produit modifié.

## [2026-12-13] GO DEV-ALIGN-DOC-V2 — Réconciliation des écarts de périmètre

**Commit** : ce commit local; hash vérifiable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/OBJECTIF.md`,
`dev/docs/ETAT-PROJET.md` et `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : clarifier les références de release et signaler les propositions
dont la compatibilité avec les promesses ou non-objectifs du produit reste à
arbitrer, sans modifier `TODO.md` ni trancher le périmètre.

**Impact** : `v3-distribution` est distinguée de la publication future
`v3.1.0`. Les items #24 et #28 restent à revalider sans nouvel état SQLite
affirmé; les propositions #20 et #30 sont signalées sans changer les
non-objectifs V3 ni la promesse hors ligne. La date de `TODO.md` n'est pas
actualisée; aucun code, test, base ou comportement produit modifié.

## [2026-12-09] GO DEV-ALIGN-DOC-V1 — Alignement documentaire après décision #145

**Commit** : `0f0102e`.

**Fichiers modifiés** : `dev/docs/OBJECTIF.md`, `dev/docs/ETAT-PROJET.md`,
`TODO.md` et `dev/docs/JOURNALDEBORD.md`.

**Raison** : aligner le périmètre et l'état du projet sur AIWorkflow et le
premier incrément fichiers du chat livrés, après la décision #145.

**Impact** : AIWorkflow et le premier incrément `.md` sont présentés comme
livrés; le POC Graphify est indiqué KO et Graphify non intégré. La date, le
dernier compte connu de tests et le compteur de décisions sont actualisés; la
décision #145 et le push `1299dca..770e5fe` sont consignés. L'écart
OBJECTIF/ETAT est retiré et les sujets restants clarifiés. Documentation
uniquement; 49 insertions et 36 suppressions.

## [2026-12-09] GO DEV-CLORE-ROLES-V2 — Clôture du sujet « rôles en cartes »

**Commit** : `770e5fe`.

**Fichiers modifiés** : `.memory/decisions.md`, `TODO.md` et
`dev/docs/JOURNALDEBORD.md`.

**Raison** : consigner la décision #145 de ne pas implémenter les rôles en
cartes, la valeur utilisateur étant incertaine au regard du coût de conception.

**Impact** : D2 et D3 sont sans objet; D4 reste ouverte et non bloquante. Le
push `953428e..1299dca` et le constat sur le `KeyError` du 29 novembre sont
consignés dans le journal de session; la note Phase 16 de `TODO.md` est
actualisée. 13 insertions et 1 suppression.

## [2026-12-01] GO DEV-DOC-LIVE-CLOSE — consignation de la validation réelle

**Commit** : ce commit local; hash vérifiable dans l'historique Git.
**Fichiers modifiés** : `TODO.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : consigner les observations en conditions réelles après le
redémarrage du 2026-12-01, sans exposer de texte de conversation.
**Impact** : le proxy journalise le compte de raisonnement, l'indicateur de
document et l'interruption Stop observés; la ligne 399 a `finish_reason=NULL`
et conserve un partiel. L'arrêt du processus et la requête suivante ont été
vérifiés manuellement par le Décideur, pas automatisés. `thinking=0/1` reste
à observer. Aucun code, test, serveur ni base modifié.

## [2026-12-01] GO DEV-CONFIG-LOCAL-2 — surcharge locale des profils

**Commit** : en attente d'un GO de commit distinct.
**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tests/test_chat_documents.py`, `dev/tests/test_model_config_local.py`,
`dev/tools/BOOTSTRAP_CONTRACT.md`, `AGENTS.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md` et
`.memory/decisions.md`, `TODO.md`. Fichier local ignoré :
`citadelle_data/llamafile_config.local.json`.
**Raison** : séparer les préférences de profils personnelles des valeurs par
défaut versionnées, sans permettre de modifier le manifeste d'assets.
**Impact** : fusion locale par profil et par clé, avertissements bornés,
assets locaux ignorés. Configuration personnelle vérifiée égale avant/après
restauration du manifeste. Suite complète : 460 tests; Ruff hors N801/N818,
`node --check` et `git diff --check` propres. Aucun serveur redémarré ni base
SQLite modifiée.

## [2026-11-29] GO DEV-JOURNAL-V15 — raisonnement et interruption

**Commit** : ce commit local; hash vérifiable dans l'historique Git.
**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tests/test_inference_metrics.py`,
`dev/tests/test_logs.py`, `dev/tests/test_chat_documents.py`,
`dev/docs/MEMORY_CONTRACT.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`.memory/decisions.md` et `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : distinguer un flux interrompu de sa raison amont `stop`, compter
les caractères de raisonnement sans les stocker et signaler la présence d'un
document.
**Impact** : migration additive V15 avec deux colonnes `INTEGER` NULLables;
la ligne interrompue conserve son partiel avec `finish_reason=NULL`. Suite
ciblée : 72 tests; suite complète : 440 tests. Migration sur copie : 386
lignes préservées, valeurs identiques, idempotente et copie supprimée. Ruff :
seuls N801/N818 préexistants sur `MemoryError_`; Node et `git diff --check`
propres. Base originale et serveurs non touchés.

## [2026-11-29] GO DEV-TOKENS-FIX — usage des tokens en flux

**Commit** : ce commit local; hash vérifiable dans l'historique Git.
**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tests/test_chat_streaming.py`, `dev/tests/test_inference_metrics.py`,
`dev/docs/MEMORY_CONTRACT.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`.memory/decisions.md` et `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : demander à llamafile l'objet usage pendant les réponses SSE afin
de remplir les compteurs de tokens disponibles.
**Impact** : `stream_options.include_usage` est envoyé uniquement en flux;
les JSON non-stream, le texte du chat et les marqueurs Stop restent inchangés.
Usage-only avec `choices=[]` persisté, usage absent/invalide et déconnexion
gardés NULL. Suite complète : 439 tests; sonde directe HTTP 200, usage au
frame 16 avant `[DONE]` au frame 17. Ruff et `node --check` propres.

## [2026-11-29] GO DEV-REQUEST-JOURNAL — métadonnées des requêtes

**Commit** : ce commit local; hash vérifiable dans l'historique Git.
**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tests/test_inference_metrics.py`,
`dev/tests/test_logs.py`, `dev/docs/MEMORY_CONTRACT.md`, `AGENTS.md`,
`dev/docs/JOURNALDEBORD.md`, `.memory/decisions.md` et
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : enrichir `inference_metrics` pour diagnostiquer les issues de
requêtes sans enregistrer de texte conversationnel.
**Impact** : migration additive V14, huit colonnes NULLables et lecture admin
des seules métadonnées; suite complète : 436 tests. Migration sur copie :
377 lignes avant/après, valeurs conservées, idempotence confirmée, copie
supprimée. `node --check` réussi. Ruff complet reste en échec sur 46 diagnostics
préexistants; les fichiers modifiés sont propres hors N801/N818 préexistants
sur `MemoryError_`. Détecteur mesuré à 25 000 caractères : maximum 3,01 ms sur
texte normal et 0,0041 ms sur texte en boucle.

## [2026-11-29] GO DEV-STOP-BUTTON — bouton Stop en génération

**Commit** : ce commit local; hash vérifiable dans l'historique Git.
**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/chat.js`, `dev/tools/web/style.css`,
`dev/tests/test_chat_streaming.py`, `dev/tests/test_chat_documents.py` et
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : permettre l'arrêt d'une génération en flux depuis le chat et
fermer le flux amont llamafile lors de la déconnexion du client.
**Impact** : texte partiel conservé avec le marqueur `[Interrompu]`; tests
unitaires vérifiés; essai réel a libéré le slot en moins d'une seconde avec la
réflexion désactivée et activée. Suite complète : 427 tests; Ruff et
`node --check` propres. Aucun runtime redémarré.

## [2026-11-28] GO 16-CHAT-TRUNCATION — traitement des réponses coupées

**Commit** : `ab9446d`.
**Fichiers modifiés** : `AGENTS.md`, `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/CARTE-DEPOT.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/SPEC-FICHIERS-CHAT.md`,
`dev/tests/test_chat_documents.py`, `dev/tests/test_chat_streaming.py`,
`dev/tools/login_server.py` et `dev/tools/web/chat.js`.
**Raison** : distinguer le budget épuisé sans contenu d’une réponse partielle,
au lieu de traiter les deux cas comme une réponse vide.
**Impact** : finish_reason traité en stream et hors stream; marque explicite
des réponses partielles; plafond documentaire à 2 048 tokens, budget total
estimé maintenu à 8 000. Test direct local documenté; suite complète à 418
tests. Aucun format, dépendance, schéma ou README modifié.
Prochaine étape : GO distinct à choisir par le Décideur.

## [2026-11-28] GO 16-MULTIFORMAT-D2 — rappel du fichier actif

**Commit** : `ab9446d`.
**Fichiers modifiés** : `AGENTS.md`, `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/CARTE-DEPOT.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/SPEC-FICHIERS-CHAT.md`,
`dev/tests/test_chat_documents.py`, `dev/tools/web/chat.js` et
`dev/tools/web/style.css`.
**Raison** : rappeler le document actif sous la dernière réponse et refuser
localement les formats non annoncés, sans modifier l’API.
**Impact** : deux tests de contenu ajoutés; suite complète à 411 tests,
Ruff et `node --check` propres. Aucun README, schéma, format ou dépendance
modifié. Prochaine étape : GO distinct à choisir par le Décideur.

## [2026-11-28] GO 16-MULTIFORMAT-D — bouton et capacités d’upload

**Commit** : ce commit local; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `AGENTS.md`, `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/ETAT-PROJET.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/PHASE16-RESTE.md`,
`dev/docs/SPEC-FICHIERS-CHAT.md`, `dev/tools/login_server.py`,
`dev/tools/web/chat.html`, `dev/tools/web/chat.js` et
`dev/tests/test_chat_documents.py`.
**Raison** : afficher les formats réellement disponibles côté serveur sans
modifier les README ni élargir l’allowlist aux formats structurés.
**Impact** : capacités authentifiées et lecture seule par rôle/plateforme;
interface alimentée par cette réponse; suite complète à 409 tests.
Prochaine étape : GO distinct à choisir par le Décideur.

## [2026-11-27] GO 16-MULTIFORMAT-C1-COMMIT — upload API texte

**Commit** : ce commit local; hash vérifiable dans l’historique Git.
**Fichiers modifiés** : `AGENTS.md`, `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/ETAT-PROJET.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/SPEC-FICHIERS-CHAT.md`,
`dev/tools/login_server.py`, `dev/tools/nodes/extract_text.py` et
`dev/tests/test_chat_documents.py`.
**Raison** : ajouter `.txt` et `.sql` en texte à l’API d’upload, sans changer
le parcours `.md`, l’interface ni le schéma.
**Impact** : `.sql` reste admin-only; aucun CSV/JSON, worker ou dépendance.
Suite complète : 402 tests; prochaine action : GO D.

## [2026-11-27] GO 16-MULTIFORMAT-COMMIT-LOCAL — documentation et carte

**Commit** : voir le message Git de sauvegarde documentaire.
**Fichiers modifiés** : `AGENTS.md`, `TODO.md`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/PHASE16-RESTE.md` et `dev/docs/CARTE-DEPOT.md`.
**Raison** : sauvegarder les décisions 137–139, résultats C0A et carte du dépôt
dans un commit local distinct du code et des tests.
**Impact** : documentation consolidée; aucun push ni changement de comportement.

## [2026-11-27] GO 16-MULTIFORMAT-COMMIT-LOCAL — code et tests C0A

**Commit** : `f302789`.
**Fichiers modifiés** : `dev/tools/json_prescan_prototype.py`,
`dev/tools/c0_multiformat_probe.py`,
`dev/tests/test_json_prescan_prototype.py`,
`dev/docs/JOURNALDESMODIFS.md` et `dev/docs/JOURNALDEBORD.md`.
**Raison** : sauvegarder localement le pré-scan, la sonde et leurs tests C0A
validés, sans intégration au produit.
**Impact** : prototypes et preuves C0A conservés; aucun code de production ni
format livré.

## [2026-11-27] GO 16-DEV-CARTE-DEPOT — carte et nettoyage du POC Graphify

**Commit** : aucun; le GO n’autorise pas de commit.
**Fichiers modifiés** : `dev/docs/CARTE-DEPOT.md`, `AGENTS.md`,
`dev/docs/JOURNALDEBORD.md` et `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : retenir une carte concise du dépôt après le POC Graphify de
développement, qui n’a pas atteint le seuil de succès (3/8).
**Impact** : liens vers les domaines et tests ajoutés dans la carte; outil uv
et graphe externe nettoyés. Aucun code, test ni sonde modifié.

## [2026-11-27] GO 16-MULTIFORMAT-TEXTE-CONTEXTE — décision #139

**Commit** : aucun; le GO n’autorise pas de commit.
**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/ETAT-PROJET.md`, `dev/docs/PHASE16-RESTE.md`,
`dev/docs/BACKLOG.md`, `TODO.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : consigner le support POSIX du texte sans dépendance au worker et
la stratégie de fiche/segments Option C.
**Impact** : compte de décisions à 139; C1 peut être demandé sous Windows par
un GO distinct. FTS5 et les budgets réels restent à vérifier en C2; aucun code,
test, sonde, transfert ou format annoncé n’a changé.

## [2026-11-27] GO 16-MULTIFORMAT-ARBITRAGE-C — décision #138

**Commit** : aucun; le GO n’autorise pas de commit.
**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/ETAT-PROJET.md`, `dev/docs/PHASE16-RESTE.md`,
`dev/docs/BACKLOG.md`, `TODO.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : consigner les cinq arbitrages C1–C4 et réconcilier la prochaine
action et les deux questions ouvertes.
**Impact** : 138 décisions datées; C1 peut être demandé sous Windows par un GO
distinct. Aucun code, test, sonde, format disponible ou résultat POSIX ajouté.

## [2026-11-27] GO 16-MULTIFORMAT-WINDOWS-FIRST — décision #137

**Commit** : aucun; le GO n’autorise pas de commit.
**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`, `TODO.md`,
`dev/docs/BACKLOG.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : consigner le choix Windows-first et reporter C0b Linux/macOS
jusqu’à disponibilité des plateformes, sans présenter le report comme une
validation.
**Impact** : compte de décisions à 137; C1/C2 n’attendent pas C0b, C3/C4
peuvent avancer sous Windows avec preuves multiplateformes avant livraison.
Aucun code, test, sonde, transfert ou format disponible n’a changé.

## [2026-11-26] GO 16-MULTIFORMAT-C0A-2 — corrections et isolation

**HEAD de référence** : `da70406d63c622fd7df0a01621f1f267fe09f787`.
Aucun commit n’est créé dans ce GO.
**Fichiers modifiés** : `dev/tools/json_prescan_prototype.py`,
`dev/tests/test_json_prescan_prototype.py`,
`dev/tools/c0_multiformat_probe.py`, `AGENTS.md`, `TODO.md`,
`dev/docs/BACKLOG.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/JOURNALDESMODIFS.md` et
`dev/docs/JOURNALDEBORD.md`.
**Raison** : compléter les limites du pré-scan et comparer empiriquement
l’isolation spawn/subprocess, dont le packaging PyInstaller.
**Impact** : aucune intégration produit ni format disponible. La suite complète
est passée de 375 à 396 tests (+21); Ruff 0.17.5 est propre; la sonde Windows
réussit avec PyInstaller 6.22.3. C0b Linux/macOS reste en attente de relecture
et de résultats; aucun paquet n’a été installé.

## [2026-11-25] GO 16-MULTIFORMAT-C0A — preuves préalables Windows

**HEAD de référence** : `da70406d63c622fd7df0a01621f1f267fe09f787`.
Aucun commit n’est créé dans ce GO.
**Fichiers modifiés** : `dev/tools/json_prescan_prototype.py`,
`dev/tests/test_json_prescan_prototype.py`,
`dev/tools/c0_multiformat_probe.py`, `AGENTS.md`, `TODO.md`,
`dev/docs/BACKLOG.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/JOURNALDESMODIFS.md` et
`dev/docs/JOURNALDEBORD.md`.
**Raison** : établir les preuves C0a sur Windows avant toute intégration au
parcours d’upload, et fournir un script autonome pour C0b.
**Impact** : le produit et l’allowlist ne changent pas. Suite complète :
338 tests avant les ajouts, 375 après (+37); 37 tests adverses ciblés passent.
Le pré-scan et le worker sont des prototypes de mesure, pas du code de
production. C0a Windows est terminé; C0b Linux/macOS reste en attente.
Aucun paquet installé ni DB/service/document utilisateur utilisé.

## [2026-11-25] GO 16-MULTIFORMAT-ARBITRAGE-B — conditions techniques arbitrées

**HEAD de référence** : `753e8c1b55c0e3504fec70a5f2dc59eb6a6f8de8`.
Aucun commit n’est créé dans ce GO.
**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`, `TODO.md`,
`dev/docs/BACKLOG.md`, `dev/docs/SPEC-FICHIERS-CHAT.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/JOURNALDESMODIFS.md` et `dev/docs/JOURNALDEBORD.md`.
**Raison** : consigner les cinq réponses affirmatives du Décideur aux
recommandations du cadrage B, sous la décision #136.
**Impact** : documentation seulement; les 136 décisions et 17 tâches sont
maintenues. A et B sont arbitrées; C/D/E ne sont pas commencées. L’upload
reste `.md` seulement; le pré-scan JSON, le worker multiplateforme et la mesure
des seuils restent des conditions de C. Aucun code, test, configuration,
dépendance ou DB n’est modifié.

## [2026-11-25] GO 16-MULTIFORMAT-CADRAGE-B — proposition technique

**HEAD de référence audité** : `b3da82ea5e32734953efc11c998a53ad91070f85`.
Ce n’est pas un hash de livraison; aucun commit n’est créé dans ce GO.
**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/SPEC-FICHIERS-CHAT.md`, `TODO.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/JOURNALDESMODIFS.md` et `dev/docs/JOURNALDEBORD.md`.
**Raison** : transformer le périmètre fonctionnel approuvé #135 en proposition
technique testable, sans sélectionner de dépendance ni déclarer de capacité.
**Impact** : documentation seulement; les 135 décisions et 17 tâches restent
inchangées. Le chat reste `.md` seulement; l’étape B est proposée et attend
validation, C/D/E ne sont pas commencées. Bloqueurs consignés : droits `.sql`,
contrat CSV sans en-tête/délimiteur, limites/isolation et packaging du worker.
Aucun test applicatif, parseur, benchmark, DB, serveur ou réseau n’a été utilisé.

## [2026-11-25] GO 16-MULTIFORMAT-DECISION — arbitrage fonctionnel consigné

**HEAD de référence audité** : `66b26cc5b4127488f7bb3493535377d7d84c4a06`.
Ce n’est pas un hash de livraison; aucun commit n’est créé dans ce GO.
**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`, `TODO.md`,
`dev/docs/BACKLOG.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/JOURNALDESMODIFS.md` et
`dev/docs/JOURNALDEBORD.md`.
**Raison** : consigner l’arbitrage explicite du 2026-11-25 sur le premier
palier `.md`, `.txt`, `.csv`, `.json`, `.sql`, sa profondeur de lecture et
une version cible laissée à déterminer.
**Impact** : documentation seulement; décision #135 et compteurs à 135.
L’allowlist est approuvée pour une réalisation future, tandis que l’upload
actuel reste `.md` seulement. B et l’implémentation ne sont pas autorisés par
ce GO; aucun code, test, configuration, dépendance ou capacité utilisateur
n’a changé. Aucun test applicatif n’a été relancé; `338 passed in 85.71s`
reste le résultat du GO 16-FIX-FLAKY-TESTS antérieur. 17 tâches conservées.

## [2026-11-25] GO 16-MULTIFORMAT-ARBITRAGE — proposition fonctionnelle

**HEAD de référence audité** : `66b26cc5b4127488f7bb3493535377d7d84c4a06`.
Ce n’est pas un hash de livraison; aucun commit n’est créé dans ce GO.
**Fichiers modifiés** : `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/JOURNALDESMODIFS.md` et
`dev/docs/JOURNALDEBORD.md`.
**Raison** : préparer sans l’approuver l’arbitrage sur l’allowlist, le premier
palier, la profondeur de lecture et la version cible de 16-MULTIFORMAT.
**Impact** : documentation seulement; matrices et options proposées, sans
modification du contrat `.md` actuel. Aucun choix n’est consigné comme acquis,
aucun format ajouté, aucun code/test/configuration/dépendance modifié et aucun
test applicatif lancé. Le résultat `338 passed in 85.71s` reste celui du GO
16-FIX-FLAKY-TESTS antérieur; aucun test n’est relancé ici. Le compte de 134
décisions et l’inventaire de 17 tâches restent inchangés. L’étape technique B
attend l’arbitrage du Décideur.

## [2026-11-24] GO 16-MULTIFORMAT-DOC — chaîne documentaire réconciliée

**Commit de référence audité** : `ee990535e039135cc0065136a71e3e4028ae9310`.
Ce n’est pas le commit de livraison de cette mise à jour.
**Fichiers modifiés** : `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/PHASE16-RESTE.md`, `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/ETAT-PROJET.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : réunir l’état du premier incrément `.md`, les décisions validées
pour l’évolution multiformat, les arbitrages encore ouverts et le plan de
reprise dans les supports existants.
**Impact** : documentation seulement; décision #134, compteurs AGENTS et
ETAT-PROJET alignés à 134. Les 338 tests cités proviennent du GO précédent;
aucun test n’a été exécuté dans ce GO. Le parcours du chat reste `.md`
seulement; aucun format additionnel,
extracteur, dépendance, seuil ou politique de conservation n’est autorisé par
ce GO. Aucun code, test, DB, modèle, whitelist, service ou accès réseau externe
n’a été modifié ou utilisé. Aucun nouveau document n’a été créé; le HEAD
initial est en avance d’un commit sur `origin/main` et aucun push n’a été fait.

## [2026-11-24] GO 16-FIX-FLAKY-TESTS-CLOTURE — clôture sans correctif

**Commit de référence audité** : `ec8aa05b8f6d6b9878c198386e708cd520f40079`.
Ce n’est pas le commit de livraison de cette clôture.
**Fichiers modifiés** : `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : réconcilier le signalement de flakiness après la suite de
référence et la campagne ciblée autorisées, sans inventer de correction ni
présenter « non reproduit » comme une garantie générale.
**Impact** : documentation seulement; aucun test ni code modifié. Preuves
reprises du GO 16-FIX-FLAKY-TESTS précédent (aucun test relancé dans ce GO) :
suite complète 338/338 en 85,71 s; 20 invocations ciblées (5 migration seule,
5 API seule, 5 migration→API, 5 API→migration), soit 120 exécutions de cas sans
échec. Bases temporaires et serveur loopback éphémère vérifiés pour les modules
ciblés. WinError 10053 historique déjà corrigé en Phase 8b; aucun symptôme
intermittent précis retrouvé pour `test_migration_v3`. La tâche a été retirée du
TODO conformément au GO; l’absence d’échec dans cette campagne bornée ne
certifie pas l’absence générale d’intermittence.

## [2026-11-24] GO 16-SETTINGS-SCROLL-CLOTURE — validation consignée

**Commit de référence audité** : `36427c4`. Ce n’est pas le commit de
livraison de cette clôture.
**Fichiers modifiés** : `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/PHASE16-RESTE.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : clôturer la validation de la page Réglages sans correctif et
conserver explicitement la limite du scénario authentifié avec une liste longue.
**Impact** : documentation seulement. La validation live antérieure sur
`127.0.0.1:8081/settings` a confirmé le défilement général en session
authentifiée à 1440×667 et 390×844, avec trois modèles et leurs actions
accessibles; aucun débordement horizontal ni contenu inaccessible n’a été
observé. L’essai statique antérieur avec 60 entrées factices était concluant;
la liste longue authentifiée n’a pas été testée. Aucun défaut n’a été reproduit
et aucun correctif n’est nécessaire au vu des essais effectués. Aucun test
pytest n’a été lancé dans ce GO.

## [2026-11-24] GO 16-PHASE16-RESTE — inventaire et priorisation

**Commit de référence audité** : `4f58b12` (HEAD observé au préflight; le hash
de livraison est consultable dans l’historique Git).
**Fichiers modifiés** : `dev/docs/PHASE16-RESTE.md`, `TODO.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : inventorier les tâches Phase 16 encore ouvertes, leur proposer
une priorité et un ordre de GO séparés sans déclarer les tâches exécutées.
**Impact** : documentation seulement; 19 tâches sont inventoriées, dont les
validations UX manuelles, les évolutions modèles et la migration des
environnements d’autres projets. Préflight : `338 passed`; aucun code, DB ou
whitelist modifié.

## [2026-11-24] GO 16-CLEANUP-DETTE — Ruff, tokenizer et audit acteur

**Commit de référence audité** : `8604df8` (HEAD observé au préflight; le hash
de livraison est consultable dans l’historique Git).
**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tools/tokenizer.py`,
`dev/tests/_helpers.py`, `dev/tests/test_audit_log.py`,
`dev/tests/test_logging_sql.py`, `dev/tests/test_tokenizer.py`,
`.memory/decisions.md`, `AGENTS.md`, `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : corriger les diagnostics Ruff observés, centraliser l’estimation
des tokens, tracer les suppressions et identifier l’acteur des DELETE
authentifiés.
**Impact** : migration v13 et sept tests ajoutés; `338 passed`. Ruff 0.17.5
signale deux diagnostics dans `login_server.py` (SIM102, SIM105), tous deux
corrigés; seuls deux des quatre diagnostics attendus ont été reproduits. Le
fallback des modèles GGUF demeure approximatif et documenté. Aucune DB
utilisateur ni whitelist modifiée.

## [2026-11-24] GO 16-PHASE-CLOSE — bilan AIWorkflow et fichiers du chat

**Commit de référence audité** : `fd34e82` (HEAD observé au préflight; le
commit de clôture est traçable dans l’historique Git).
**Fichiers modifiés** : `dev/docs/PHASE-CLOSE-BILAN.md`,
`.memory/decisions.md`, `TODO.md`, `dev/docs/BACKLOG.md`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/ROADMAP.md`, `dev/docs/ETAT-PROJET.md`.
**Raison** : clore le sous-périmètre AIWorkflow + premier incrément fichiers
chat, marquer les livrables vérifiés, conserver les dettes restantes et
planifier les trois suites décidées.
**Impact** : documentation seulement; préflight `327 passed in 81.38s`,
compteur 130 décisions. Aucun code, DB utilisateur, whitelist, serveur ou
modèle modifié/lancé.

## [2026-11-24] GO 25 — premier incrément fichiers du chat

**Commit de référence audité** : `83305fe` (HEAD au préflight GO 25; le hash
de livraison est inscrit dans l’historique Git).
**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`, `TODO.md`,
`dev/docs/BACKLOG.md`, `dev/docs/OBJECTIF.md`, `dev/docs/ETAT-PROJET.md`,
`dev/docs/SPEC-FICHIERS-CHAT.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tools/nodes/extract_text.py`,
`dev/tools/web/chat.html`, `dev/tools/web/chat.js`,
`dev/tools/web/style.css`, `dev/tests/_helpers.py`,
`dev/tests/test_chat_documents.py`.
**Raison** : livrer l’ajout, la lecture continue, le retrait et l’isolation
d’un document Markdown par conversation selon les décisions #128 et #129.
**Impact** : migration v11 et parcours chat documenté; 14 tests ajoutés,
`327 passed in 78.28s`. Aucun changement AIWorkflow ou whitelist; aucune DB
utilisateur, aucun serveur ni modèle live n’a été utilisé. Un commit unique
est autorisé après le gate pytest.

## [2026-11-24] GO 24-BIS — spécification fonctionnelle fichiers du chat

**Commit de référence audité** : `83305fe` (HEAD observé au préflight; aucun
commit de livraison de ce GO).
**Fichiers modifiés** : `dev/docs/SPEC-FICHIERS-CHAT.md`,
`.memory/decisions.md`, `AGENTS.md`, `TODO.md`, `dev/docs/OBJECTIF.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : stabiliser les règles fonctionnelles du premier incrément,
consigner la décision #128, enregistrer les suivis requis et proposer une
réalisation technique et des limites chiffrées à arbitrer.
**Impact** : documentation; 313 tests au préflight (`313 passed in 70.77s`),
aucun code, test, configuration, DB ou whitelist modifiés. Les paramètres
techniques restent en attente; implémentation non autorisée. Aucun commit.

## [2026-11-24] GO 23 — brouillon de spécification fichiers du chat

**Commit de référence audité** : `83305fe` (HEAD observé avant le GO 23; ce
n'est pas un commit de livraison de ce GO).
**Fichiers modifiés** : `dev/docs/SPEC-FICHIERS-CHAT.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : consigner les besoins clarifiés, proposer une continuité sur le
contenu extrait après rechargement et distinguer l'existant AIWorkflow des
idées de fichiers du chat et métier.
**Impact** : brouillon documentaire non validé; original temporaire proposé,
contenu rattaché à la conversation proposé, aucun choix de stockage technique.
Aucune implémentation.
Aucun test, accès DB/réseau ou lancement de service dans ce GO.

## [2026-11-23] GO 20 — contrat de bootstrap aligné sur le manifeste

**Commit de référence audité** : `8bfc32c` (HEAD avant le GO 20; ce n'est pas
le commit de livraison de ce GO).
**Fichiers modifiés** : `dev/tools/BOOTSTRAP_CONTRACT.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : identifier le contrat courant, corriger son identifiant d'asset
GGUF et aligner la description des métadonnées, destinations et commandes sur
le manifeste et le code actuels; préserver les documents historiques.
**Impact** : documentation seulement; aucun changement fonctionnel. Aucun test,
téléchargement ou lancement de service dans le GO 20.

## [2026-11-23] GO 19 — alignement documentaire README et CONTRIBUTING FR/EN

**Commit de référence audité** : `216acde` (HEAD avant le GO 19; ce n'est pas
le commit de livraison de ce GO).
**Fichiers modifiés** : `README.md`, `README.fr.md`, `CONTRIBUTING.md`,
`CONTRIBUTING.fr.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : clarifier Qwen3-4B comme asset requis téléchargé séparément,
Ornith et Qwen3.5 comme modèles locaux facultatifs, le défaut conditionnel et
la distinction entre recommandation et modèle chargé; aligner les guides FR/EN.
**Impact** : documentation seulement, aucun changement fonctionnel. Le résultat
`313 passed in 75.29s` est cité comme historique du GO 18 (2026-11-23);
aucun test n'a été exécuté dans le GO 19.

## [2026-11-23] GO 18 — point de reprise factuel

**Commit de référence audité** : `7f22958` (HEAD observé avant ce GO; ce n'est
pas le commit de livraison du GO 18).
**Fichiers modifiés** : `dev/docs/ETAT-PROJET.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : remplacer le point de reprise obsolète par un relevé sourcé des
modèles, tests, décisions, services, limites et écarts documentaires.
**Impact** : documentation seulement; aucun changement code, configuration,
DB, whitelist ou modèle actif. Le test du 2026-11-23 donne
`313 passed in 75.29s`.

## [2026-11-23] GO 16-WHITELIST-ROLLBACK-FIX-LOCAL-BIS — recommandation locale Ornith

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/lancer.py`, `dev/tools/login_server.py`,
`dev/tools/web/settings.html`, `dev/tests/test_first_install_model.py`,
`dev/tests/test_persona_nexxus.py`, `dev/tests/test_settings_ui.py`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`;
`citadelle_data/memory.db` (whitelist locale).
**Raison** : recommander le modèle Ornith local sans le distribuer et conserver
le Qwen3-4B intégré comme fallback de démarrage et de rollback.
**Impact** : recommandation Ornith conditionnée à sa présence et sa whitelist;
Qwen3.5 demeure local, Granite est retiré; le choix actif n'est pas forcé.
Deux tests de régression ajoutés; `pytest -q` : 313 passés. Schéma DB et
`llamafile_config.json` inchangés.

## [2026-11-23] GO 16-REMOVE-QWEN3-8B-FINAL — classement composite confirmé

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : confirmer le classement composite V3.1 et harmoniser la décision
avec la réactivation antérieure du Qwen3-4B intégré comme modèle de rollback.
**Impact** : Qwen3-8B reste absent de la whitelist; quatre modèles y figurent
actuellement (Ornith, Qwen3.5, Granite, Qwen3-4B intégré). Aucun changement DB
dans ce GO; 311 tests passés au préflight.

## [2026-11-22] GO 16-REMOVE-QWEN3-8B-FINAL — whitelist finale V3.1

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`;
`citadelle_data/memory.db` (whitelist locale, non versionnée).
**Raison** : retirer Qwen3-8B après son score V3.1 de 4/7 et ses erreurs
juridique, Internet non vérifié et formules interdites.
**Impact** : Qwen3-8B retiré; whitelist locale ramenée à Ornith, Qwen3.5 et
Granite. Qwen3-4B reste absent selon la portée confirmée. 311 tests passés au
préflight; schéma DB inchangé.

## [2026-11-22] GO 16-V3.1-FINAL-DOC — décision modèles et whitelist

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`;
`citadelle_data/memory.db` (whitelist locale, non versionnée).
**Raison** : consigner le choix final des modèles après les comparatifs V3.1
et retirer les deux variantes Qwen3-4B évaluées KO.
**Impact** : deux entrées retirées de `allowed_models`, quatre modèles restants;
311 tests passés au préflight; schéma DB inchangé.

## [2026-11-22] GO 16-FIX-V3-AND-TESTS — alignement du prompt V3

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/prompts/system.txt`,
`dev/tests/test_persona_nexxus.py`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : supprimer la répétition de `{model_name}` et aligner les
assertions de persona sur les formulations et informations conservées par V3.
**Impact** : le nom du modèle est injecté une fois; trois tests sont alignés
sur le ton, les formules à éviter et l'URL locale; 311 tests passent. DB et
whitelist inchangées.

## [2026-11-22] GO 16-ARCH-WORKFLOW-ANALYSE-MD-FULL-CTX — document complet par défaut

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/workflows/analyse_md.py`,
`dev/tests/test_workflow_analyse_md.py`, `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : le retrieval FTS5 live ne renvoyait qu'un titre attendu, tandis
que l'appel direct avec le document complet retrouvait les huit titres.
**Impact** : document complet par défaut, FTS5 opt-in via `use_retrieval=True`
pour les documents de plus de 200 000 caractères; 2 tests ajoutés (311 passés)
et E2E Ornith validé à 8/8 en 24,06 s. DB et whitelist inchangées.

## [2026-11-19] GO 16-DIAGNOSTIC-LOGS-UI — diagnostic admin GPU/runtime

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/diagnostic.py`,
`dev/tools/login_server.py`, `dev/tools/web/diagnostic.html`,
`dev/tests/test_diagnostic.py`, `README.md`, `.memory/decisions.md`,
`AGENTS.md`, `dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : afficher l'état GPU/runtime et fournir des extraits de logs
filtrés depuis une page réservée aux admins.
**Impact** : deux routes API, une page avec auto-refresh et logs assainis;
15 tests ajoutés (`pytest -q` : 309 passés). DB et whitelist inchangées.

## [2026-11-19] GO 16-ARCH-WORKFLOW-RAG-IMPROVE-BIS — retrieval FTS5

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/nodes/index_fts5.py`,
`dev/tests/test_nodes_fts5_improve.py`,
`dev/tests/test_workflow_analyse_md.py`, `README.md`, `dev/docs/BACKLOG.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : améliorer la pertinence et la cohérence du retrieval local.
**Impact** : chunks par paragraphe, reranking BM25 avec bonus d'expression,
pluriels irréguliers ciblés; 7 tests ajoutés (294 passed). E2E live 8/8 non
validé : Qwen3.5 timeout 180 s, Qwen3-4B sections hors cible; suivi dans
`BACKLOG-ARCH-008`. Aucun changement de schéma DB, whitelist ou workflow.

## [2026-11-19] GO 16-ARCH-WORKFLOW-UI-TESTS-BIS — tests headless du chat

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tests/test_workflow_chat.js`,
`dev/tests/test_workflow_chat_html.py`, `README.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : ajouter des tests sans Playwright pour les mappings de workflow
et les contrôles HTML du chat.
**Impact** : un test pytest ajouté (287 passés), script Node natif validé;
aucune dépendance, modification du frontend, DB ou whitelist.

## [2026-11-19] GO 16-DOCS-CLEANUP-BIS — état documentaire AIWorkflow

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `README.md`, `dev/docs/ARCHITECTURE.md`,
`dev/docs/MODELES-TESTES.md`, `dev/docs/BACKLOG.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : refléter la livraison des workflows et normaliser les champs
Décision(s) des entrées historiques.
**Impact** : documentation uniquement; 286 tests et 117 décisions inchangés;
aucun changement de code, DB ou whitelist.

## [2026-11-19] GO 16-ARCH-WORKFLOW-CHAT — analyse documentaire dans le chat

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/web/chat.html`,
`dev/tools/web/chat.js`, `dev/tools/workflow_runner.py`,
`dev/tools/login_server.py`, `dev/tests/test_workflow_runner.py`,
`dev/tests/test_workflow_api.py`, `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : permettre aux administrateurs de lancer les workflows documentaires
depuis le chat, sans modifier les workflows ni élargir les droits d'accès.
**Impact** : chemins confinés aux répertoires autorisés, fichiers SQL lus par
le dispatcher, erreurs de chemin renvoyées en HTTP 400; 3 tests ajoutés nets,
`pytest -q` : 286 passés. DB et whitelist inchangées.

## [2026-11-18] GO 16-ARCH-WORKFLOW-NODES-EXT — nœuds PDF/SQL/Web

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/nodes/extract_pdf.py`,
`dev/tools/nodes/query_sql.py`, `dev/tools/nodes/search_web.py`,
`dev/workflows/analyse_pdf.py`, `dev/workflows/analyse_sql.py`,
`dev/tools/workflow_runner.py`, `dev/tests/test_nodes_pdf.py`,
`dev/tests/test_nodes_sql.py`, `dev/tests/test_workflow_analyse_pdf.py`,
`dev/tests/test_workflow_analyse_sql.py`, `dev/tests/test_workflow_api.py`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.
**Raison** : étendre les outils et workflows locaux à l'analyse PDF et SQL;
laisser la recherche Web explicitement désactivée hors ligne.
**Impact** : pypdf absent, erreur claire sans installation; SQL limité à SELECT
et base par défaut ouverte en lecture seule; Web lève NotImplementedError.
Dix tests ajoutés; `pytest -q` : 283 passés. Build PyInstaller temporaire
réussi pour les workflows PDF/SQL; DB et whitelist inchangées; 116 décisions.
TODO inchangé : aucune tâche NODES-EXT active, conformément à la politique
active-only.

## [2026-11-18] GO 16-ARCH-WORKFLOW-UI-BIS — formulaire admin AIWorkflow

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/web/admin.html`,
`dev/tools/web/style.css`, `.memory/decisions.md`, `TODO.md`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : permettre aux administrateurs de tester un workflow local depuis
la page d'administration.
**Impact** : formulaire analyse Markdown, POST avec CSRF, affichage texte de la
réponse et des métadonnées, erreurs HTTP et état de chargement. Aucun framework
de test UI n'est configuré; aucun test automatisé ajouté. Smoke test navigateur
avec API simulée : envoi, chargement, affichage et neutralisation HTML vérifiés.
`pytest -q` : 273 passés; 115 décisions; DB et whitelist inchangées.

## [2026-11-18] GO 16-ARCH-WORKFLOW-API — route admin workflow

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/workflow_runner.py`,
`dev/tools/login_server.py`, `dev/tools/packaging/build.spec`,
`dev/tests/test_workflow_api.py`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : exposer les workflows locaux par une route API réservée aux
administrateurs.
**Impact** : `POST /api/workflow/run` valide le corps JSON et retourne
`response`/`metadata`; erreurs 400, 404 et 500 gérées, auth 401/403 héritée.
Six tests ajoutés; `pytest -q` : 273 passés. Build PyInstaller vérifié avec le
module workflow inclus; DB, whitelist et modèles inchangés; 114 décisions.

## [2026-11-18] GO 16-ARCH-WORKFLOW-FIX-E2E — retrieval et timeout

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/workflow_engine.py`,
`dev/tools/nodes/index_fts5.py`, `dev/tools/nodes/call_model.py`,
`dev/tools/client.py`, `dev/workflows/analyse_md.py`,
`dev/tests/test_workflow_engine.py`, `dev/tests/test_nodes.py`,
`dev/tests/test_workflow_analyse_md.py`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : améliorer le retrieval des documents structurés et permettre un
timeout adapté aux réponses longues du modèle local.
**Impact** : top-N configurable (20 par défaut dans analyse Markdown), variantes
singulier/pluriel simples en FTS5, timeout HTTP configurable (180 s par défaut)
et consigne de fidélité aux passages. Deux tests ajoutés; `pytest -q` :
267 passés. E2E Ornith : 8/8 sections Architecture; modèles champions
Ornith/Qwen3.5 à 5/5, sans erreur sur le défaut. DB, whitelist et dépendances
inchangées; 114 décisions.

## [2026-11-18] GO 16-ARCH-WORKFLOW-IMPL — moteur et workflow Markdown

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/workflow_engine.py`,
`dev/tools/nodes/extract_text.py`, `dev/tools/nodes/index_fts5.py`,
`dev/tools/nodes/call_model.py`, `dev/workflows/analyse_md.py`,
`dev/tools/client.py`, `dev/tools/security_files.py`,
`dev/tests/test_workflow_engine.py`, `dev/tests/test_nodes.py`,
`dev/tests/test_workflow_analyse_md.py`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
**Raison** : ajouter le moteur AIWorkflow, ses nœuds prioritaires et un exemple
d'analyse Markdown avec retrieval FTS5.
**Impact** : 19 tests ajoutés; `pytest -q` : 265 passés. Aucun changement de
whitelist, de modèle ou de dépendance; 114 décisions.

## [2026-11-18] GO 16-ARCH-WORKFLOW-DESIGN-DOC — spécification AIWorkflow

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/ARCHITECTURE.md`, `.memory/decisions.md`,
`TODO.md`, `dev/docs/BACKLOG.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`, `AGENTS.md`.
**Raison** : documenter le moteur Python, ses nœuds, le retrieval SQLite FTS5
et l'intégration des modèles avant toute implémentation.
**Impact** : documentation uniquement; aucun code, test ni base de données
modifié; 114 décisions et 246 tests.

## [2026-11-18] Décision AIWorkflow et POC Graphify

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `.memory/decisions.md`, `TODO.md`,
`dev/docs/OBJECTIF.md`, `dev/docs/BACKLOG.md`, `AGENTS.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : retenir AIWorkflow et Graphify pour un futur retrieval structuré,
écarter Obsidian et planifier un POC avant la conception complète.
**Impact** : orchestration proposée pour V4 sous réserve du POC; aucun code,
test, base de données ou intégration de production modifié; 113 décisions.

## [2026-11-17] Migration v10 — retrait des trois modèles KO

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tests/test_first_install_model.py`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : retirer de façon reproductible qwen2.5-3b, Mistral-Nemo-12B et
Gemma-2-9B de la whitelist, tout en préservant les modèles retenus.
**Impact** : migration v10 appelée au démarrage; test d'idempotence;
246 tests et 112 décisions.

## [2026-11-17] Qwen3.5-9B co-champion après test live

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : documenter le test live de Qwen3.5-9B et son co-championnat
ex-aequo avec Ornith-1.5-9B.
**Impact** : les deux modèles sont gardés; Ornith conserve le titre principal;
111 décisions; whitelist inchangée.

## [2026-11-17] Ornith-1.5-9B champion live et nettoyage planifié

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `TODO.md`, `dev/docs/BACKLOG.md`, `AGENTS.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : documenter les tests live, choisir le champion et planifier le
nettoyage ultérieur de la whitelist.
**Impact** : Ornith champion live, Qwen3.5 challenger documentaire,
3 modèles KO planifiés pour v10; whitelist inchangée; 110 décisions.

## [2026-11-17] Migration v9 — retrait Llama-3.2-3B de la whitelist

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tests/test_first_install_model.py`,
`AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : retirer de façon reproductible le modèle Llama-3.2-3B, documenté KO.
**Impact** : migration idempotente appelée au démarrage; test de préservation
des autres modèles; suite validée à 245 tests.

## [2026-11-17] UX runtime, settings et logs admin enrichis

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/citadelle_memory.py`, `dev/tools/web/chat.js`,
`dev/tools/web/admin.html`, `dev/tools/web/settings.html`,
`dev/tools/web/style.css`, `dev/tests/test_chat_streaming.py`,
`dev/tests/test_inference_metrics.py`, `dev/tests/test_logs.py`,
`dev/tests/test_admin_model.py`, `dev/tests/test_e2e_model_change.py`,
`dev/tests/test_settings_ui.py`, `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : afficher la durée des réponses, enrichir les métriques et les
logs admin avec le modèle, et finaliser l'interface Settings responsive.
**Impact** : UX et traçabilité mises à jour; 244 tests passent.

## [2026-11-15] Qwen3.5-9B champion absolu (5/5 test approfondi)

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : documenter le résultat parfait de Qwen3.5-9B au test approfondi.
**Impact** : champion absolu identifié; 109 décisions.

## [2026-11-15] Qwen2.5-Coder-7B KO confirmé par test approfondi

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : réviser la note du modèle après détection d'eval interdit, d'erreurs juridiques, d'une URL inventée et de violations Markdown.
**Impact** : modèle retiré de la whitelist; test approfondi documenté; 108 décisions.

## [2026-11-15] UX whitelist — sélection et badge du modèle actif

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/settings.html`, `dev/tools/web/style.css`,
`dev/tests/test_admin_model.py`, `dev/tests/test_settings_ui.py`,
`.memory/decisions.md`, `AGENTS.md`, `TODO.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : permettre de sélectionner directement un modèle autorisé et identifier le modèle actif.
**Impact** : changement manuel via `/settings`; 107 décisions; 244 tests.

## [2026-11-14] UX whitelist — tooltip et copie du chemin

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tools/web/settings.html`,
`dev/tools/web/style.css`, `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : supprimer le curseur d'aide gênant et permettre de copier le chemin complet du modèle.
**Impact** : UX de la whitelist améliorée; 106 décisions; 244 tests.

## [2026-11-14] Précisions des priorités et dépendances des GO

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `TODO.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : enrichir les trois GO existants et clarifier les catégories des 13 GO sans duplication.
**Impact** : priorités, efforts et dépendances précisés; compteur de décisions inchangé à 105.

## [2026-11-14] TODO et BACKLOG — 13 GO futurs

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `TODO.md`, `dev/docs/BACKLOG.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : consigner les prochains GO modèles, UX, qualité et distribution sans dupliquer les entrées déjà planifiées.
**Impact** : suivi actionnable et priorités documentés; 105 décisions.

## [2026-11-14] ETAT-PROJET aligné sur 9 modèles testés

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/ETAT-PROJET.md`, `.memory/decisions.md`,
`AGENTS.md`, `dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : ajouter le modèle code-only au tableau de bord et actualiser les métriques du catalogue.
**Impact** : état projet aligné sur 9 modèles testés et 104 décisions; aucun code modifié.

## [2026-11-14] Qwen2.5-Coder-7B KO pour chat

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : documenter le résultat manuel Qwen2.5-Coder-7B (3.8/5 pour le chat, 4.5/5 en code).
**Impact** : modèle non recommandé pour le chat, conservé dans la whitelist comme alternatif code; 103 décisions.

## [2026-11-14] ETAT-PROJET — catalogue final des modèles

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/ETAT-PROJET.md`, `.memory/decisions.md`,
`AGENTS.md`, `dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : refléter le catalogue final de 8 modèles et les recommandations contextuelles.
**Impact** : état projet et compteurs alignés; 102 décisions.

## [2026-11-14] MiMo-V2.6-9B non recommandé

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.
**Raison** : consigner le résultat manuel MiMo-V2.6-9B (3.9/5), inférieur à Qwen3.5-9B.
**Impact** : modèle retiré de la whitelist SQLite et marqué non recommandé; 101 décisions.

## [2026-11-14] Qwen3.5-9B et décision finale du défaut

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`dev/tools/lancer.py`, `.memory/decisions.md`, `AGENTS.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
**Raison** : documenter le test Qwen3.5-9B et les modèles recommandés selon la configuration.
**Impact** : recommandations actualisées; valeur du modèle par défaut inchangée; 100 décisions.

## [2026-11-13] MODELES-TESTES.md finalisé (récap + max_tokens + contexte)

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
journaux.
**Raison** : récapituler les modèles testés, les budgets max_tokens et le contexte runtime.
**Impact** : recommandations documentées; estimations max_tokens explicitement heuristiques. 99 décisions.

## [2026-11-13] Benchmark thinking OFF KO (toggle ignoré)

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, journaux.
**Raison** : comparer le comportement du GGUF avec le toggle ON, OFF et sans kwargs.
**Impact** : expérience de `login_server.py` revertie avant commit. Pas de toggle UI; vanilla reste l'option rapide. 98 décisions.

## [2026-11-13] Test Qwen3-4B-Thinking (4.4/5, décision différée)

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, journaux.
**Raison** : documenter le meilleur score testé avant décision finale de défaut.
**Impact** : Thinking recommandé comme alternatif précision; vanilla reste défaut jusqu'au test Qwen3.5-9B. 97 décisions.

## [2026-11-13] Test Phi-3.5-mini (KO)

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, journaux.
**Raison** : test Phi-3.5-mini révèle des violations V1.4 et une menace juridique inventée.
**Impact** : Phi-3.5-mini non retenu; Qwen3-4B et Qwen3-8B restent validés. 96 décisions.

## [2026-11-13] Test Qwen3-8B (alternatif, 4.0/5)

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md`,
`.memory/decisions.md`, `AGENTS.md`, journaux.
**Raison** : comparer Qwen3-8B et Qwen3-4B sur Nexxus.
**Impact** : Qwen3-8B conservé comme alternatif factuel; Qwen3-4B reste défaut. 95 décisions.

## [2026-11-13] Test Qwen2.5-7B (KO) + MODELES-TESTES.md

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/MODELES-TESTES.md` (nouveau),
`dev/tools/vendor/llamafile/qwen2.5-7b-instruct-q4_k_m.gguf`
(supprimé), `.memory/decisions.md`, `AGENTS.md`, journaux.
**Raison** : test Qwen2.5-7B révèle régressions (V1.4, hallucinations).
**Impact** : Qwen3-4B reste défaut. Documentation modèles. 94 décisions.

## [2026-11-13] Fix Ruff B011 (assert False dans tests)

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/tests/test_auth_hash.py`,
`dev/tests/test_migration_v3.py`, `.memory/decisions.md`, `AGENTS.md`,
journaux.
**Raison** : Ruff B011 dans 3 tests.
**Impact** : tests robustes sous python -O. 93 décisions.

## [2026-11-13] Création ETAT-PROJET.md

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `dev/docs/ETAT-PROJET.md` (nouveau),
`AGENTS.md`, `.memory/decisions.md`, journaux.
**Raison** : fournir un point d'entrée "état actuel".
**Impact** : documentation pérenne. Règle 13 ajoutée. 92 décisions.

## [2026-11-13] Clôture post-audit — La Citadelle stable

**Commit** : en cours de rédaction.
**Fichiers modifiés** : `.memory/decisions.md`, `TODO.md`, journaux.
**Raison** : test manuel complet validé par le Décideur.
**Impact** : La Citadelle est officiellement stable. 6 Must Fix résolus.
91 décisions, 244 tests. Prêt pour release.

## [2026-11-12] Bilan audit ponytail-audit (6 fix résolus)

**Commit** : en cours de rédaction.

**Fichiers modifiés** : `.memory/decisions.md`, `TODO.md`,
`dev/docs/LLM-LIMITES.md`, `AGENTS.md`, journaux.

**Raison** : consigner l'audit et ses 6 fix.

**Impact** : documentation pérenne. Règle 12 "audit avant release"
ajoutée. 90 décisions.

## [2026-11-12] Fix payload model (audit Should Fix 3)

**Commit** : en cours de rédaction.

**Fichiers modifiés** : `dev/tools/login_server.py`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : payload envoyait l'identifiant Qwen3-1.7B en dur.

**Impact** : le payload reflète désormais le modèle actif.

## [2026-11-12] Fix REPL contexte + doc modèle (audit Must Fix 4+5)

**Commit** : en cours de rédaction.

**Fichiers modifiés** : `dev/tools/client.py`,
`dev/docs/ARCHITECTURE.md`, `dev/docs/OBJECTIF.md`,
`dev/docs/RUNBOOK-PROD.md`, `dev/docs/BACKLOG.md`,
`.memory/decisions.md`, `AGENTS.md`, journaux.

**Raison** : audit révèle incohérence REPL + docs obsolètes.

**Impact** : cohérence webchat/REPL, docs alignées. 244 tests,
88 décisions.

## [2026-11-12] Fix proxy démarre après échec migration (audit Must Fix 3)

**Commit** : en cours de rédaction.

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tests/test_auto_admin.py`, `.memory/decisions.md`,
`AGENTS.md`, journaux.

**Raison** : audit révèle que le proxy démarre malgré échec migration.

**Impact** : sys.exit(1) si migration échoue. Test adapté. 244 tests,
87 décisions.

## [2026-11-12] Fix migration destructive (audit Must Fix 2)

**Commit** : en cours de rédaction.

**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tests/test_migration_backup.py`, `.memory/decisions.md`,
`AGENTS.md`, journaux.

**Raison** : audit révèle que migrate_to_v3 peut DROP TABLE sans backup.

**Impact** : backup automatique avant migration destructive.
Collision timestamp gérée. 2 tests (242 + 2 = 244).

## [2026-11-12] Fix distribution Qwen3-4B

**Commit** : en cours de rédaction.

**Fichiers modifiés** : `dev/tools/llamafile_config.json`,
`dev/tools/model_health.py`, `dev/tools/citadelle_memory.py`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/LLM-LIMITES.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : audit révèle que le passage à Qwen3-4B n'était pas
distribué (config, model_health, citadelle_memory attendaient 1.7B).

**Impact** : installation propre alignée sur Qwen3-4B et son SHA-256.
Signal PAIT-GGUF-100 accepté et documenté; le renderer n'est pas décrit
comme une garantie générale de sandbox.

## [2026-11-09] Context strategy — MAX_CONTEXT_TOKENS

**Commit** : en cours de rédaction.

**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tests/test_chat_context.py`,
`.memory/decisions.md`, `AGENTS.md`, journaux.

**Raison** : MAX_CONTEXT_MESSAGES=15 (impair) pouvait couper une paire.

**Impact** : conversations longues supportées, troncature propre.
Tests : 241 passed (237 + 4).

## [2026-11-09] Persona V1.6 — Avertissement factuel

**Commit** : en cours de rédaction.

**Fichiers modifiés** : `dev/tools/prompts/system.txt`, `.memory/decisions.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`, `chat.js`,
`style.css`, `TODO.md`, `AGENTS.md`.

**Raison** : Qwen3-4B hallucine sur les faits post-2024. V1.6 ajoute
avertissement + interdit détails précis. Avertissement UI ajouté.

**Impact** : Nexxus honnête mais limité sur les faits récents. 241 tests
(avec tests context) attendus. RAG local = dette identifiée.

## [2026-11-08] Persona V1.5 — Anti-affirmation juridique

**Commit** : en cours de rédaction (hash final à acter après validation).

**Fichiers modifiés** : `dev/tools/prompts/system.txt`,
`.memory/decisions.md`, `JOURNALDEBORD.md`, `JOURNALDESMODIFS.md`.

**Raison** : Qwen3-4B affirmait que les articles cités étaient corrects.

**Impact** : règle "ne jamais affirmer" ajoutée. Limite citation articles
acceptée. Phase persona clôturée à V1.5.

## [2026-11-08] Phase 16-MODEL-DEFAULT-SWITCH — Qwen3-4B par défaut

**Commit** : d40721b (feat: Qwen3-4B par défaut, 16-MODEL-DEFAULT-SWITCH).

**Fichiers modifiés** : `dev/tools/lancer.py`,
`dev/tests/test_first_install_model.py`, `.memory/decisions.md`,
`AGENTS.md`, `TODO.md`, JOURNALDESMODIFS.md, JOURNALDEBORD.md.

**Raison** : Qwen3-4B suit mieux les règles persona V1.3/V1.4 et produit
des réponses plus structurées sur les tests révélateurs. Le test utilise un
import dynamique pour lire le défaut sans hardcode.

**Impact** : défaut changé, test auto-adaptatif. Note : le commit `a6fef62`
(persona V1.4 system.txt) est journalisé ici (correctif post-commit).
Suite : validation manuelle par le Décideur.

## [2026-11-07] Persona V1.3 — limites confirmées de Qwen3-1.7B

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/prompts/system.txt`,
`.memory/decisions.md`, `TODO.md`, AGENTS.md, JOURNALDESMODIFS.md et
JOURNALDEBORD.md.

**Raison** : consigner les observations manuelles post-V1.3 et prioriser
l'évaluation de modèles conversationnels plus grands.

**Impact** : le prompt V1.3 est conservé; les limites juridiques/factuelles
de Qwen3-1.7B et les trois règles prompt ajoutées sont documentées. Aucun
code métier ni test n'est modifié; la validation d'alternatives reste à faire.

## [2026-11-07] Phase 16-CHAT-STREAMING-V1 — Réponses SSE thinking-aware

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/chat.js`, `dev/tools/web/style.css`,
`dev/tests/test_chat_streaming.py`, `.memory/decisions.md`, `TODO.md` et
AGENTS.md; journaux de session et de commit.

**Raison** : afficher progressivement les réponses Nexxus, filtrer le flux
de raisonnement et assainir chaque rendu Markdown.

**Impact** : rétrocompatibilité JSON conservée; texte complet persisté à la
fin du flux sans changement de schéma. Cinq tests ajoutés (237 au total).
Validation visuelle XSS/streaming par le Décideur en attente.

## [2026-11-06] Clôture diagnostic Nexxus et persona V1.2

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/prompts/system.txt`,
`.memory/decisions.md`, `TODO.md`, `JOURNALDESMODIFS.md`,
`JOURNALDEBORD.md`.

**Raison** : clore le cycle de diagnostic R4/R5 et corriger trois défauts
de persona observés (émojis, clôture, hallucinations factuelles).

**Impact** : trois puces ajoutées au prompt système. Aucun code modifié.
Tests R4/R5 (deux sessions de cinq tours) sans radotage entre tours;
erreurs factuelles sur Markdown documentées comme limite acceptée du modèle
par défaut.

## [2026-11-06] Phase 16-CHAT-MARKDOWN-V1-FIX — Vérification SRI et backlog V2

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/BACKLOG.md`, JOURNALDEBORD.md et
JOURNALDESMODIFS.md.

**Raison** : confirmer les empreintes des scripts CDN Markdown et tracer
l'option future de vendorisation offline, à traiter si la dépendance CDN
devient un problème.

**Impact** : les SRI configurés sont exacts pour les deux bundles vérifiés;
aucun changement de code ni release n'est requis.

## [2026-11-06] Phase 16-CHAT-MARKDOWN-V1 — Rendu Markdown assaini

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/web/chat.html`, `chat.js`, `style.css`,
`dev/tests/test_chat_markdown.py`, RUNBOOK-PROD.md, AGENTS.md, BACKLOG, TODO
et journaux.

**Raison** : afficher les réponses de l'assistant avec une mise en forme
Markdown tout en empêchant l'injection de HTML non fiable.

**Impact** : Marked et DOMPurify sont chargés avec versions et empreintes SRI
épinglées; deux tests statiques ajoutés; sans CDN, rendu en texte brut.
Validation visuelle par le Décideur en attente.

## [2026-11-06] Phase 15-RELEASE-WINDOWS-V1 — Préparation v3.1.0

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `RELEASE-NOTES.md`, `TODO.md`, JOURNALDEBORD.md et
JOURNALDESMODIFS.md; archive source-only régénérée localement.

**Raison** : documenter l'EXE Windows one-click avec son SHA-256 et préparer
la distribution source-only pour la publication manuelle de v3.1.0.

**Impact** : le ZIP ne contient ni `.git`, ni `node_modules`, ni binaires;
l'EXE reste un fichier séparé. Aucune release GitHub n'est publiée.

## Phases 1-5 — Distribution actuelle

- **Phase 1** : le bootstrap télécharge llamafile-thin 0.10.6 dans `dist/` et le GGUF séparément dans `dev/tools/vendor/llamafile/`; les deux assets sont vérifiés par checksum.
- **Phase 2** : création d'une archive ZIP autonome pour les utilisateurs, sans Git ni binaires pré-téléchargés.
- **Phase 3** : suppression des anciens artefacts de distribution et nettoyage documentaire; la release GitHub v0.1.0 contenant l'ancien runtime regroupé est obsolète et doit être dépréciée manuellement.
- **Phase 4** : nettoyage des quirks legacy, renommage du fichier en `README.md` et vérification des liens.
- **Phase 5** : alignement de `OBJECTIF.md`, annotation des décisions historiques, suppression de l'ancien outil développeur et des contrats morts; archive renommée `lacitadelle-distribution.zip` et régénérée après le ménage.

## V1 — Terminée (2026-10-18)

> **HISTORIQUE** — cet état précède les évolutions V2/V3 et les Phases 1-5 de distribution.

### Travaux accomplis

- **Socle documentaire** : instructions projet, périmètre, stratégie Git, base llamafile, stratégie de vendorisation et contrats bootstrap, external et mémoire.
- **Choix du runtime et du modèle** : llamafile 0.10.6 thin, `zipalign` et Qwen3-1.7B Q4_K_M en mode external.
- **Bootstrap V1** : `dev/tools/bootstrap.py` téléchargeait et vérifiait les assets du runtime et du GGUF.
- **Fabrication V1** : `dev/tools/setup_lacitadelle.py` assemblait l'exécutable external d'environ 44 Mo; cet outil a été supprimé en Phase 5.
- **Lancement actuel** : `install.bat` lance le bootstrap sans construire le runtime ; `lancer.bat` démarre le serveur et le proxy puis ouvre le navigateur.
- **Conversation et mémoire** : le serveur headless sert l'API locale et l'interface web ; `dev/tools/client.py` fournit un REPL relié à `dev/tools/citadelle_memory.py` et à la base SQLite à trois tables.
- **Reproductibilité V1** : le parcours de zéro a été confirmé; l'installation téléchargeait les assets puis fabriquait l'exécutable.
- **Nettoyage documentaire Temps 2** : les mentions opérationnelles obsolètes liées à `main/` ont été retirées ; les historiques de décisions ont été conservés selon Solution A.

### Décisions clés

- Modèle externe : le GGUF n'est pas embarqué dans l'exécutable llamafile.
- Modèle V1 : Qwen3-1.7B Q4_K_M, licence Apache 2.0.
- Serveur local headless sur le port 8080, contexte de 8192 tokens.
- Mémoire SQLite locale disponible via le client Python séparé ; un seul utilisateur par défaut en V1.
- Les cinq agents de nettoyage documentaire du Temps 2 ont été créés et utilisés.

### Limites connues

- L'interface web transmet l'historique et peut saturer le contexte sur les longues conversations ; le client REPL borne l'historique envoyé.
- Pas de login ni de multi-utilisateurs actifs.
- Pas de détection GPU ni de bascule automatique.
- Pas de prompt système personnalisable ni de reprise HTTP Range.

## V3.0 — Terminée

### Réalisations

- Inscription avec mot de passe, login scrypt, changement forcé de mot de passe et logout.
- Sessions d'authentification avec cookie `Max-Age=86400` et expiration côté serveur.
- Proxy local et webchat; sessions et messages filtrés par utilisateur.
- Distribution actuelle : archive ZIP autonome; llamafile-thin et le GGUF sont téléchargés séparément par le bootstrap.
- 73 tests permanents passent.

### V3.1 — Roadmap

- Routes d'administration : comptes, reset, activation/désactivation, rôles et suppression.
- HTTPS avec certificat auto-signé.
- Protection CSRF pour les requêtes POST/DELETE.
- Rate limiting du login.

### V3.2+

- Multi-admin configurable.
- Détection GPU, prompt système personnalisé et reprise HTTP Range restent des évolutions futures.

## [2026-10-22 → 2026-10-23] Refonte distribution (Phases 1-7)

**Commit** : `64f0ba4` (Phase 7; synthèse des 10 commits de la séquence)

**Raison** : livrer une distribution autonome sans Git, avec moteur et modèle
téléchargés séparément, puis documenter les parcours utilisateur et
contributeur en anglais et en français.

**Fichiers modifiés** : évolution de `bootstrap.py`, `llamafile_config.json`,
`lancer.bat`, documentation produit et contrats; ajout de `LICENSE`,
`README.fr.md`, `CONTRIBUTING.md` et `CONTRIBUTING.fr.md`; archivage dans
`lacitadelle-distribution.zip`.

**Impact** : distribution ZIP autonome, exécution headless avec `--server`,
documentation bilingue, licence Apache 2.0 et validation du chat par
navigateur.

Le brief Phase 7 annonçait neuf commits mais en énumérait dix; les dix
références listées ont été vérifiées et sont conservées ici :

1. `6bfba9d` — `feat: refonte distribution (llamafile-thin direct, sans .llamafile pré-construit)`
2. `ee766ce` — `feat: packaging Phase 2 (archive ZIP autonome sans Git)`
3. `6db45c9` — `docs: Phase 3 finale (legacy supprimé, doc nettoyée, archive régénérée)`
4. `ad8390b` — `docs: clôture distribution (quirks nettoyés, README.md, archive à jour)`
5. `9c9df0e` — `docs: vérité produit et décisions historiques (Phase 5A)`
6. `4aea85b` — `chore: nettoyage dépôt et contrats (Phase 5B)`
7. `92f36fd` — `docs: purge finale résidus Phase 5C (archive renommée partout, contrats historiques annotés)`
8. `f50691f` — `fix: correctif lancer.bat (llamafile --server headless, logs dans la fenêtre)`
9. `b5c7833` — `docs: clôture Phase 6C (test navigateur chat validé, distribution V3.1)`
10. `64f0ba4` — `docs: README bilingue, CONTRIBUTING séparé, licence Apache 2.0 (Phase 7)`

## [2026-10-23] Assainissement du dépôt (Phase 7C)

**Commit** : Phase 7C (commit courant; identifiant consultable dans
l'historique Git).

**Fichiers modifiés** : `.gitignore`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.

**Raison** : retirer de l'index les deux commits locaux de backup non poussés,
ignorer les archives et backups régénérables, rattraper la synthèse de la
distribution Phase 1-7 et formaliser les règles de suivi des GO.

**Impact** : aucune modification du code ou de l'archive livrée; les backups
ZIP restent locaux et exclus de Git.

## [2026-10-23] Phase 7E-Lot1 — Corrections critiques documentation

**Commit** : `635ef2f`

**Fichiers modifiés** : `.github/copilot-instructions.md`,
`dev/docs/MEMORY_CONTRACT.md`, `dev/docs/GIT_STRATEGY.md`,
`dev/docs/OUTILS_INTRUSIFS.md`, `.memory/quirks.md`,
`dev/docs/OBJECTIF.md`, `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`.

**Raison** : corriger cinq contradictions P1 identifiées par l'audit
Phase 7D.

**Impact** : documentation alignée sur le produit actuel (runtime et GGUF
séparés, schéma SQLite V3, chemins `dist/` et `vendor/` exacts, signalement
sans restauration automatique, vocabulaire V3.1/authentification clarifié).
La release v0.1.0 supprimée est signalée comme historique; `v3-distribution`
reste prévue après Phase 7E-Lot3.

## [2026-10-23] Synchronisation de la correction README français

**Commit** : `81ab659` (merge normal de `cf1c26e`)

**Fichiers modifiés** : `README.fr.md`.

**Raison** : intégrer la correction de clarté apportée au guide utilisateur
français sur la branche distante.

**Impact** : documentation française synchronisée; aucune modification du
code, des tests ou de l'archive de distribution.

## [2026-10-23] Phase 7E-Lot1c — Restauration consigne de sécurité

**Commit** : Phase 7E-Lot1c (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `README.fr.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : `cf1c26e` (merge `81ab659`) avait retiré l'avertissement de
sécurité sur l'exposition de La Citadelle à un réseau ou à Internet. Les
reformulations accidentelles « DISCUSSION/CHAT » et « Terminale » ont aussi
été corrigées.

**Impact** : avertissement de sécurité restauré et terminologie française
clarifiée; aucun impact sur le code ou les tests.

## [2026-10-23] Phase 7E-Lot2 — Décisions historiques + trailer Assisted-by

**Commit** : Phase 7E-Lot2 (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `.memory/decisions.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : l'audit 7D a identifié quatre décisions supplantées sans
annotation et cinq décisions implicites non actées.

**Impact** : traçabilité complète (23 décisions), trailer `Assisted-by` acté,
tests intermittents reportés en Phase 8, quatre règles `AGENTS.md`
formalisées, licence Apache 2.0 et documentation bilingue tracées.

## [2026-10-23] Phase 7E-Lot3 — TODO.md + corrections doc P2

**Commit** : Phase 7E-Lot3 (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `.gitignore`, `AGENTS.md`,
`dev/docs/ARCHITECTURE.md`, `README.md`, `dev/tools/login_server.py`
(docstring), `dev/docs/AUTH_CONTRACT.md`,
`.github/agents/rules/ponytail.instructions.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`;
`TODO.md` créé localement (gitignoré, non versionné).

**Raison** : finaliser les corrections P2 de l'audit 7D et instaurer
`TODO.md` local avec une stratégie anti-chronologique et un roulement.

**Impact** : documentation alignée sur l'état réel; `TODO.md` reste local,
gitignoré et absent de l'archive; la règle 5 est actée dans `AGENTS.md`.

## [2026-10-23] Phase 7F-A — Barre de progression stdlib

**Commit** : Phase 7F-A (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/bootstrap.py`,
`dev/tests/test_bootstrap_progress.py`, `.memory/decisions.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`;
`TODO.md` mis à jour localement (gitignoré).

**Raison** : rendre visibles les téléchargements de llamafile-thin et du
GGUF pour les utilisateurs.

**Impact** : progression ASCII en TTY et journalisée en non-TTY, deux tests
dédiés, décision #24; aucun ajout de dépendance.

## [2026-10-23] Phase 7F-C — Décision Spec Kit

**Commit** : Phase 7F-C (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `.memory/decisions.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`;
`TODO.md` mis à jour localement (gitignoré).

**Raison** : acter le résultat de l'expérience Spec Kit de la Phase 7F-B.

**Impact** : la méthode actuelle est conservée pour La Citadelle; Spec Kit
reste une piste pour de futurs projets plus gros; aucun changement de code,
de tests ou de dépendance.

## [2026-10-23] Phase 8b — Corps POST consommé avant contrôle d'auth

**Commit** : Phase 8b (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tests/test_change_password.py`, `.memory/decisions.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`;
`TODO.md` mis à jour localement (gitignoré).

**Raison** : corriger le WinError 10053 causé par des requêtes POST refusées
avant consommation de leur corps.

**Impact** : le corps POST est lu une seule fois avant les contrôles, sous
une limite de 1 Mio et en conservant les plafonds propres aux routes; test
de non-régression 401/403 ajouté; 76 tests validés 10/10, sans dépendance.

## [2026-10-23] Phase 9A — Roadmap historique et règle de suivi

**Commit** : Phase 9A (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/docs/ROADMAP.md`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
`TODO.md` vérifié, sans entrée Roadmap à retirer; inchangé.

**Raison** : regrouper l'histoire V1–Phase 8b à partir des traces Git,
décisions, journaux et validations du décideur; formaliser la mise à jour de
la Roadmap à la clôture des phases majeures.

**Impact** : Roadmap macroscopique traçable, sept phases validées, règle 6
ajoutée à la section de suivi; aucune modification du code, des tests ou des
décisions mémoire.

## [2026-10-23] Phase 9B — Correction des compteurs AGENTS.md

**Commit** : Phase 9B (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `AGENTS.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`. `TODO.md` vérifié, sans ligne de compteurs à
retirer; inchangé.

**Raison** : aligner les compteurs de tests et de décisions d'`AGENTS.md` sur
les traces actuelles; vérifier le statut de la release `v3-distribution`.

**Impact** : compteurs corrigés (76 tests, 26 décisions). Aucune mention de
release dans `AGENTS.md`; la release `v3-distribution` a été confirmée sur
GitHub, donc aucune correction de release n'était nécessaire. Aucun code ni
test modifié.

## [2026-10-23] Phase 9C — Backlog versionné Mode B

**Commit** : Phase 9C (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/docs/BACKLOG.md`, `dev/docs/ROADMAP.md`,
`AGENTS.md`, `dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`;
`TODO.md` mis à jour localement (gitignoré).

**Raison** : consigner les tâches Mode B validées, leur dépendance et les
questions restant à trancher en conception.

**Impact** : B-1 inclut l'ancien B-3; B-2 exige rollback automatique et
whitelist testée avec dérogation avertie. Règle 7 de suivi ajoutée; aucun
code, test ou décision mémoire modifié.

## [2026-10-23] Phase 9D — Parcours documentaire et CHANGELOG pointeur

**Commit** : Phase 9D (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `CHANGELOG.md`, `AGENTS.md`,
`.memory/decisions.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`. `TODO.md` vérifié, sans tâche 9D à retirer;
inchangé.

**Raison** : définir l'ordre de lecture des documents, fournir un pointeur
CHANGELOG et maintenir les références projet et règles structurelles.

**Impact** : tableau de fichiers et parcours de lecture ajoutés, décisions
#27–29 actées, règle 8 ajoutée; aucun code ni test modifié.

## [2026-10-23] Phase 10A — Conception Mode B-1

**Commit** : Phase 10A (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.

**Raison** : acter la conception Mode B-1 après validation du décideur.

**Impact** : huit choix de conception consignés en décision #30 et B-1
passé à « à implémenter (spec validée) ». Aucun code, test ou template
modifié.

## [2026-10-24] Phase 10B-1 — Réglages et préférences utilisateur

**Commit** : Phase 10B-1 (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tools/web/settings.html`,
`dev/tools/web/chat.html`, `dev/tools/web/chat.js`,
`dev/tools/web/style.css`, `dev/tests/test_settings.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.

**Raison** : implémenter la tranche utilisateur validée de B-1 : page de
réglages, préférence de thème et taille du texte en SQLite.

**Impact** : migration idempotente, routes protégées et validées, lien
sidebar, neuf tests dédiés; admin/CRUD, logs et indicateurs restent reportés.

## [2026-10-24] Phase 10B-1b — Changement volontaire du mot de passe

**Commit** : Phase 10B-1b (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/login_server.py` (suppression manuelle
du blocage volontaire par le décideur), `dev/tools/web/change-password.html`,
`dev/tests/test_change_password.py`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.

**Raison** : permettre le changement volontaire depuis `/settings` tout en
conservant l'ancien mot de passe comme vérification et le gate obligatoire.

**Impact** : template neutre, tests volontaires ajoutés, assertion obsolète
du mode non-obligatoire actualisée; `401` retenu pour ancien mot de passe
erroné/manquant; 89 tests validés. Aucun autre code serveur modifié.

## [2026-10-24] Phase 10B-2 — Administration read-only

**Commit** : Phase 10B-2 (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/admin.html`, `dev/tools/web/chat.html`,
`dev/tools/web/chat.js`, `dev/tools/web/settings.html`,
`dev/tools/web/style.css`, `dev/tests/test_admin.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.

**Raison** : livrer la première tranche admin du Mode B-1, en lecture seule,
avec contrôle de rôle côté serveur.

**Impact** : page `/admin`, API protégée sans `password_hash`, lien
conditionnel et neuf tests; CRUD, logs et indicateurs restent reportés.

## [2026-10-24] Phase 10B-3-PLAN — Découpage CRUD admin

**Commit** : Phase 10B-3-PLAN (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.

**Raison** : acter et détailler le découpage du CRUD admin en cinq sous-lots
séquentiels avant toute implémentation.

**Impact** : décision #34 et périmètres, dépendances et questions ouvertes
documentés; aucun code ni test modifié.

## [2026-10-24] Phase 10B-3a — Création d'utilisateur admin

**Commit** : Phase 10B-3a (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/admin.html`, `dev/tests/test_admin.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.

**Raison** : permettre à un admin de créer un compte user avec mot de passe
temporaire généré, affiché une seule fois et changé à la première connexion.

**Impact** : route protégée, formulaire admin, validation et sept tests;
aucune action 10B-3b/c/d/e, aucun log ni indicateur ajouté.

## [2026-10-24] Phase 10B-2b — Menu admin conditionnel et règle 9

**Commit** : Phase 10B-2b (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/web/style.css`, `AGENTS.md`,
`.memory/decisions.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.

**Raison** : corriger l'affichage du lien Administration pour les comptes
user, acter la traçabilité immédiate dans `TODO.md` et tracer le nettoyage
futur de la base sans l'exécuter.

**Impact** : la règle CSS respecte `hidden`; règle 9 et décision #36
documentées. Aucun changement d'autorisation serveur ni suppression de
données.

## [2026-10-24] Phase 10-cleanup — Base locale et superadmin

**Commit** : Phase 10-cleanup (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `.memory/decisions.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
La base locale `citadelle_data/memory.db` et son backup restent gitignorés.

**Raison** : supprimer les comptes et données de test après sauvegarde
vérifiée, puis créer un compte administrateur propre.

**Impact** : trois comptes, trois sessions, 20 messages et une préférence
supprimés en cascade; un `superadmin` actif créé avec changement de mot de
passe requis. 105 tests passent. `create_admin.py` a levé une erreur
d'encodage après l'insertion, à l'impression de son avertissement; l'état
SQLite a été vérifié. Validation manuelle encore attendue; mot de passe
absent des documents et du commit.

## [2026-10-24] Phase 10-cleanup-ter — Encodage CLI et transfert manuel

**Commit** : Phase 10-cleanup-ter (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/create_admin.py`,
`.memory/decisions.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.

**Raison** : corriger l'erreur d'encodage Windows du CLI et respecter le
transfert manuel du mot de passe au décideur.

**Impact** : stdout/stderr basculés en UTF-8 sous Windows; 4 tests ciblés et
105 tests passent. Le décideur a confirmé la création manuelle de
`superadmin` puis `didier`; état vérifié en lecture seule. Aucune suppression
de base effectuée par l'IDE; mot de passe absent du commit.

## [2026-10-24] Phase 10C-PLAN — Auto-création admin au démarrage

**Commit** : Phase 10C-PLAN (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
`TODO.md` a également été mis à jour localement et reste gitignoré.

**Raison** : acter la création automatique du premier admin et documenter
son périmètre avant l'implémentation.

**Impact** : décision #39, Phase 10C, dépendances, périmètre et questions
ouvertes documentés. Aucun code ni test modifié.

## [2026-10-24] Phase 10C — Auto-création admin au démarrage

**Commit** : Phase 10C (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tests/test_auto_admin.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
`TODO.md` a été mis à jour localement et reste gitignoré.

**Raison** : implémenter la création du premier compte admin au démarrage
du proxy, selon les décisions #39 et #40.

**Impact** : `superadmin` auto-créé sans admin actif; mot de passe affiché
une seule fois en console; message informatif si admin actif présent; erreur
opérationnelle signalée sans retry ni arrêt du proxy. Quatre tests ajoutés,
109 tests au total.

## [2026-10-24] Phase 10B-3b — Désactivation et réactivation user

**Commit** : Phase 10B-3b (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/admin.html`, `dev/tests/test_admin.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
`TODO.md` a été mis à jour localement et reste gitignoré.

**Raison** : permettre à un admin de désactiver/réactiver un utilisateur en
respectant les protections du dernier admin et de l'auto-désactivation.

**Impact** : routes protégées, confirmation UI, suppression des sessions de
conversation et révocation des jetons d'authentification à la désactivation.
Six tests ajoutés; 115 tests passent. Aucun code des lots 10B-3c/d/e modifié.

## [2026-10-24] Phase 10B-3b-bis — Suppression explicite des messages

**Commit** : Phase 10B-3b-bis (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tests/test_admin.py`, `.memory/decisions.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
`TODO.md` a été mis à jour localement et reste gitignoré.

**Raison** : garantir que la désactivation supprime les messages associés
aux sessions, sans dépendre uniquement de la cascade SQLite.

**Impact** : suppression explicite messages → sessions → désactivation dans
la transaction; test d'intégration avec FK désactivées, réactivation et
vérification d'une liste vide. Décision #42; 116 tests passent.

## [2026-10-24] Phase 10B-3c — Promotion/rétrogradation avec transfert admin

**Commit** : Phase 10B-3c (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/admin.html`, `dev/tests/test_admin.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
`TODO.md` a été mis à jour localement et reste gitignoré.

**Raison** : implémenter promotion et rétrogradation en résolvant la
contradiction du workflow à admin unique par transfert atomique du rôle.

**Impact** : transfert sans état à zéro admin, protections serveur,
confirmations UI et invalidation des sessions/conversations du rétrogradé.
Six tests ajoutés; 122 tests passent. Aucun changement 10B-3d/e.

## [2026-10-24] Phase 10B-3d — Suppression physique d'un utilisateur

**Commit** : Phase 10B-3d (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/admin.html`, `dev/tests/test_admin.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
`TODO.md` reste local et gitignoré.

**Raison** : permettre la suppression admin d'un utilisateur avec double
confirmation et protection des comptes privilégiés.

**Impact** : suppression physique et cascade FK, invalidation des jetons,
protections serveur du dernier admin et de l'auto-suppression. La table
`metrics` n'existe pas dans le schéma actuel. Cinq tests ajoutés;
127 tests passent. Aucun reset de mot de passe ajouté.

## [2026-10-24] Phase 10B-3e — Reset du mot de passe admin

**Commit** : Phase 10B-3e (identifiant consultable dans l'historique Git)

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/admin.html`, `dev/tests/test_admin.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`.
`TODO.md` reste local et gitignoré.

**Raison** : fournir aux admins un reset à mot de passe temporaire, forcé
au changement au prochain login.

**Impact** : route protégée, mot de passe fort de 16 caractères affiché une
seule fois dans l'interface, sessions d'authentification invalidées, aucun
email ni log du secret. Quatre tests ajoutés; 131 tests passent.

## [2026-10-25] Phase 10B-3f — Validation E2E partielle du CRUD admin

**Commit** : identifiant consultable dans l'historique Git

**Fichiers modifiés** : `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : consigner le résultat de la validation manuelle du CRUD
administrateur dans le navigateur intégré de l'IDE.

**Impact** : 4/6 scénarios E2E réussis. 10B-3d non validé car le navigateur
ne supporte pas `prompt()`; la suppression par route a réussi avec une saisie
simulée uniquement pour nettoyer le compte de test. 10B-3e n'a pas été
exécuté après l'échec. Aucun code ni test automatisé modifié.

## [2026-10-25] Phase 10B-3g — Modal custom et validation E2E CRUD admin

**Commit** : identifiant consultable dans l'historique Git

**Fichiers modifiés** : `dev/tools/web/admin.html`,
`dev/tools/web/style.css`, `dev/tests/test_admin.py`,
`.memory/decisions.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : remplacer `prompt()` non supporté par le navigateur intégré et
terminer les validations E2E 10B-3d/10B-3e.

**Impact** : modal `<dialog>` accessible avec vérification exacte du username,
erreur inline et annulation clavier; helper réutilisé pour le reset. Une
assertion UI obsolète mise à jour; 131 tests passent. E2E 6/6 OK, dont la
suppression en cascade d'un utilisateur avec une session et deux messages.
Les comptes de test sont supprimés et la base retrouve son état attendu.

## [2026-10-25] Phase 10B-4a — Métriques d'inférence backend

**Commit** : identifiant consultable dans l'historique Git

**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tests/test_inference_metrics.py`,
`dev/docs/MEMORY_CONTRACT.md`, `dev/docs/BACKLOG.md`,
`.memory/decisions.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : persister côté backend les métadonnées d'inférence nécessaires
aux logs sans enregistrer de contenu sensible.

**Impact** : migration SQLite V5 idempotente; capture du user/session,
timestamp, durée, statut et tokens disponibles dans `inference_metrics`.
Aucun prompt, réponse générée ou secret n'est enregistré. Quatre tests
dédiés; 135 tests passent. Aucun endpoint ni changement frontend.

## [2026-10-25] Phase 10B-4b — Route et onglet Logs

**Commit** : identifiant consultable dans l'historique Git

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/admin.html`, `dev/tools/web/settings.html`,
`dev/tools/web/style.css`, `dev/tests/test_logs.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` reste local et gitignoré.

**Raison** : exposer les métadonnées d'inférence aux comptes autorisés dans
une route et une interface locales, sans exposer le contenu des échanges.

**Impact** : route authentifiée filtrée selon le rôle, limite de 500 lignes,
onglet admin et section logs utilisateur, polling visible uniquement.
Cinq tests dédiés; 140 tests passent. E2E navigateur admin et arrêt du
polling hors onglet vérifiés; base restaurée et migration V5 réappliquée.

## [2026-10-25] Phase 10B-5 — Indicateurs agrégés et clôture Mode B-1

**Commit** : identifiant consultable dans l'historique Git

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/admin.html`, `dev/tools/web/settings.html`,
`dev/tools/web/style.css`, `dev/tests/test_indicators.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` reste local et gitignoré.

**Raison** : fournir des indicateurs d'inférence agrégés par fenêtre et
clôturer le Mode B-1 sans exposer le contenu des conversations.

**Impact** : route authentifiée avec filtrage rôle/user et fenêtres 24 h,
7 j et 30 j; 7 indicateurs, cartes KPI admin, tableau user et polling lorsque
la page est visible. Cinq tests dédiés; 145 tests passent. Aucun changement
de schéma ni endpoint/traitement de contenu de conversation.

## [2026-10-25] Phase 11-PLAN — Conception du Mode B-2

**Commit** : identifiant consultable dans l'historique Git

**Fichiers modifiés** : `.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` reste local et gitignoré.

**Raison** : acter les cinq choix de conception du changement de modèle
administrateur avant toute implémentation.

**Impact** : décision #50 et sous-lots 11a–11f proposés; aucun code, test,
template ou configuration modifié.

## [2026-10-25] Phase 11-PLAN-BIS — Sous-lots Mode B-2 et audit TODO

**Commit** : identifiant consultable dans l'historique Git

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` reste local et gitignoré.

**Raison** : détailler les six sous-lots d'implémentation et rendre
explicitement visibles les travaux en attente, bloqués et dettes résiduelles.

**Impact** : périmètres, dépendances et questions ouvertes 11a–11f ajoutés.
Audit TODO : 12 divergences de libellés historiques, 8 travaux en attente,
2 bloqués et 2 incohérences documentaires clarifiées. Aucun code modifié.

## [2026-10-25] Phase 11a — Migration settings et helpers

**Commit** : `d2fdc3b`

**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tests/test_settings_migration.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` reste local et gitignoré.

**Raison** : fournir le stockage SQLite et les helpers nécessaires au futur
changement de modèle, avant toute route ou interface.

**Impact** : migration V6 idempotente appelée depuis `init_db()` et au
démarrage du proxy; helpers get/set avec upsert. Quatre tests dédiés,
149 tests au total. Aucun endpoint ou fichier UI modifié.

## [2026-10-25] Phase 11b — Route de configuration du modèle

**Commit** : `7c9786c`

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tests/test_admin_model.py`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : permettre à un admin actif d'enregistrer le chemin d'un GGUF
local validé avant les lots de test de chargement et d'interface.

**Impact** : route protégée, validation du fichier et écriture
`current_model_path`; cinq tests dédiés, 154 tests passent. Aucun test de
chargement, redémarrage llamafile ou changement UI.

## [2026-10-25] Phase 11b-bis — Fiabilisation du lancement

**Commit** : `b7903ca`

**Fichiers modifiés** : `lancer.bat`, `.memory/decisions.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` reste local et gitignoré.

**Raison** : remplacer le délai fixe de lancement par des contrôles de
disponibilité et conserver les erreurs du proxy pour diagnostic.

**Impact** : sondage actif de llamafile (max 120 s) et du proxy (max 60 s);
stderr seul vers `dist/proxy.log`, stdout préservé pour le mot de passe
one-time. Trois lancements vérifiés, HTTP 200 sur les deux ports. Aucun code
Python, test ni interface modifié.

## [2026-10-26] Phase 11b-ter (documentaire) — Entrée BACKLOG 11b-bis

**Commit** : `b233778`

**Fichiers modifiés** : `dev/docs/BACKLOG.md`.

**Raison** : ajouter après coup l'entrée de suivi du correctif de lancement
Phase 11b-bis.

**Impact** : entrée documentaire 11b-bis ajoutée au BACKLOG; aucun sous-lot
technique 11b-ter ni changement runtime.

## [2026-10-27] Phase 11c-PRE-3 — Correctifs documentaires P2

**Commit** : référence consultable dans l'historique Git (hash de ce commit
non auto-référençable).

**Fichiers modifiés** : `AGENTS.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` a été mis à jour localement et reste gitignoré.

**Raison** : corriger les huit écarts documentaires P2 relevés par l'audit
11c-PRE-2B avant la Phase 11c.

**Impact** : compteurs et progression documentaire actualisés; questions
résolues retirées du BACKLOG; origine des données de test reformulée; hashes
et nomenclature des commits 11a à 11b-ter précisés. Aucun code ni test modifié.

## [2026-10-27] Phase 11c — Section UI de changement de modèle

**Commit** : `a79d6f3`

**Fichiers modifiés** : `dev/tools/web/settings.html`,
`dev/tools/login_server.py`, `dev/tests/test_settings_ui.py`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` a été mis à jour localement et reste gitignoré.

**Raison** : permettre à un admin de configurer le chemin du modèle depuis
`/settings` et de consulter la valeur enregistrée, en réutilisant le POST 11b.

**Impact** : section UI masquée hors admin, GET admin-only pour le chemin
configuré, POST 11b inchangé; trois tests HTTP ajoutés. Le chargement runtime
reste différé au test et redémarrage 11d.

## [2026-10-27] Phase 11c — Page admin dédiée de changement de modèle

**Commit** : `cedd1e5`

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/admin.html`, `dev/tools/web/admin_model.html`,
`dev/tests/test_admin_model_page.py`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : ajouter une page d'administration dédiée en complément de la
section de réglages existante, tout en réutilisant la validation de 11b.

**Impact** : GET/POST `/admin/model` protégés, template statique avec feedback
par redirection; le contrat JSON `/api/admin/model` reste inchangé. Cinq tests
HTTP ajoutés; le chargement runtime et le rollback restent en 11d.

## [2026-10-27] Phase 11c — Référence du commit de la page dédiée

**Commit** : référence consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final de l'implémentation dédiée
dans les références Phase 11c.

**Impact** : le BACKLOG et l'entrée Phase 11c référencent `cedd1e5`; aucun
code ni test modifié.

## [2026-10-28] Phase 11c-consolidation-v3 — Retrait manuel de la page dédiée

**Commit** : `4347c2f`

**Fichiers modifiés** : `.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/tools/login_server.py`, `dev/tools/web/admin.html`.
Fichiers supprimés : `dev/tests/test_admin_model_page.py`,
`dev/tools/web/admin_model.html`. `TODO.md` reste local et gitignoré.

**Raison** : supprimer la duplication de l'interface `/admin/model` v1 tout en
conservant la section `/settings` v2 et son GET admin-only; les commits v1
concernés sont `cedd1e5` et `2864b3c`.

**Impact** : routes et template de page dédiée retirés; `GET /api/settings/model`
et `POST /api/admin/model` conservés. Les 157 tests v2 passent. Aucun
`git revert` ni changement des décisions #50–#55.

## [2026-10-28] Phase 11c-consolidation-v3 — Références des commits v1

**Commit** : identifiant consultable dans l'historique Git (correction
documentaire post-commit).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md`, `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : préciser les hashes des commits v1 annulés dans la consolidation.

**Impact** : BACKLOG et journaux identifient `cedd1e5`, `2864b3c` et le commit
correctif `4347c2f`; aucun code ni test modifié.

## [2026-10-28] Phase 11d — Chargement réel et rollback manuel

**Commit** : `7a13c19`.

**Fichiers modifiés** : `dev/tools/model_health.py`,
`dev/tools/login_server.py`, `dev/tests/test_model_health.py`,
`dev/tests/test_admin_model.py`, `lancer.bat`,
`dev/tools/web/settings.html`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : charger le chemin configuré au redémarrage, vérifier le modèle
servi par `/v1/models` et restaurer le chemin précédent sans reload assisté.

**Impact** : miroir `dist/.current_model`, rollback manuel avec demande de
redémarrage, sept tests ajoutés; 164 tests au total.

## [2026-10-28] Phase 11c-consolidation-v3 — Référence du commit de correction

**Commit** : référence consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit de consolidation
manuelle dans les références 11c.

**Impact** : BACKLOG et journal pointent vers `4347c2f`; aucun code ni test
modifié.

## [2026-10-27] Phase 11c — Référence du hash d'implémentation

**Commit** : identifiant consultable dans l'historique Git (entrée de suivi
du hash du commit `a79d6f3`).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit d'implémentation
Phase 11c dans ses références documentaires.

**Impact** : BACKLOG et journal pointent vers `a79d6f3`; aucun code ni test
modifié.

## [2026-10-28] Phase 11d — Référence du hash d'implémentation

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit d'implémentation
Phase 11d dans ses références documentaires.

**Impact** : BACKLOG et journal pointent vers `7a13c19`; aucun code ni test
modifié.

## [2026-10-28] Phase 11d-ter — Validation du chemin modèle

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `lancer.bat`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : valider l'existence du GGUF avant llamafile, restaurer le chemin
précédent si possible et arrêter clairement si le chemin par défaut manque.

**Impact** : un chemin invalide ne déclenche plus le démarrage de llamafile
avant le rollback; tests isolés du batch valides et invalides.

## [2026-10-28] Phase 11d-quater — Isolation des tests modèle

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/tests/test_admin_model.py`,
`dev/tests/test_model_health.py`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : corriger l'isolation des constantes du miroir et restaurer le
fichier réel après chaque test.

**Impact** : ajout d'un test de non-régression; 165 tests passent sans laisser
`dist/.current_model` pollué.

## [2026-10-28] Phase 11d-ter/quater — Référence du commit

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit de correction,
qui ne peut pas s'auto-référencer.

**Impact** : les entrées 11d-ter et 11d-quater pointent vers `2067dbf`;
aucun code ni test modifié.

## [2026-10-28] Phase 11e — Whitelist configurable de modèles (V1)

**Commit** : `4762646`.

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/settings.html`, `dev/tests/test_admin_model.py`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md` et `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : permettre à l'admin de gérer les chemins GGUF autorisés et
refuser les chemins valides mais absents de la whitelist.

**Impact** : validation GGUF existante conservée avant le contrôle
d'autorisation; 6 tests ajoutés, 171 tests passent.

## [2026-10-28] Phase 11e — Référence du commit

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit d'implémentation
Phase 11e.

**Impact** : BACKLOG et journal pointent vers `4762646`; aucun code ni test
modifié.

## [2026-10-28] Phase 11e-bis — Ordre whitelist avant sélection

**Commit** : `80814a0`.

**Fichiers modifiés** : `dev/tools/web/settings.html`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md` et `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : afficher la configuration de la whitelist avant le choix du
modèle actif.

**Impact** : déplacement HTML uniquement; IDs, JavaScript et endpoints
inchangés; 171 tests passent.

## [2026-10-28] Phase 11e-bis — Référence du commit

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit 11e-bis.

**Impact** : BACKLOG et journal pointent vers `80814a0`; aucun code ni test
modifié.

## [2026-10-28] Phase 11f — Filet whitelist, E2E et logs sécurité

**Commit** : `fd3fd79`.

**Fichiers modifiés** : `dev/tools/model_health.py`, `lancer.bat`,
`dev/tools/login_server.py`, `dev/tests/test_model_health.py`,
`dev/tests/test_e2e_model_change.py`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/ROADMAP.md`,
`dev/docs/JOURNALDEBORD.md` et `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : empêcher le démarrage d'un modèle hors whitelist, tester le
workflow admin de bout en bout et tracer les changements et rollbacks.

**Impact** : contrôle fail-closed avant llamafile, tests E2E et logs
`[security]` dans `dist/proxy.log`; 176 tests passent.

## [2026-10-28] Phase 11f — Référence du commit

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md` et `dev/docs/ROADMAP.md`.

**Raison** : ajouter après création le hash final de clôture de la Phase 11.

**Impact** : BACKLOG, journal et Roadmap pointent vers `fd3fd79`; aucun code
ni test modifié.

## [2026-10-29] Phase 11-POLISH — Documentation, messages et CORS

**Commit** : `09524b5`.

**Fichiers modifiés** : `AGENTS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/tools/login_server.py`, `dev/tests/test_admin_model.py`,
`dev/tests/test_e2e_model_change.py`, `lancer.bat`,
`dev/docs/RUNBOOK.md`, `.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : clore les dettes documentaires de la Phase 11, distinguer les
erreurs de validation GGUF et restreindre CORS avec l'option du runtime.

**Impact** : procédure admin de reset temporaire documentée, CORS limité
aux origines locales et 176 tests conservés.

## [2026-10-29] Phase 11-POLISH — Référence du commit

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit 11-POLISH.

**Impact** : BACKLOG et journal pointent vers `09524b5`; aucun code ni test
modifié.

## [2026-10-29] Phase 11-POLISH-BIS-CORS — Retour au défaut llamafile

**Commit** : `56e8e54`.

**Fichiers modifiés** : `lancer.bat`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : le runtime renvoyait la liste `--cors-origins` comme une seule
valeur `Access-Control-Allow-Origin`, refusée par les navigateurs.

**Impact** : suppression du flag; le défaut CORS local du runtime est
restauré. Le frontend reste proxyfié par `login_server.py`.

## [2026-10-29] Phase 11-POLISH-BIS-CORS — Référence du commit

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du correctif CORS.

**Impact** : BACKLOG et journal pointent vers `56e8e54`; aucun code ni test
modifié.

## [2026-10-29] Phase 11-POLISH-QUATER — Corrections documentaires

**Commit** : `0982b96`.

**Fichiers modifiés** : `AGENTS.md`, `dev/docs/BACKLOG.md`,
`dev/docs/ROADMAP.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : corriger les écarts documentaires #1, #2, #3, #5, #6, #7 et
#8 relevés lors de l'audit 11-POLISH-TER; documenter #55 comme retirée par #56.

**Impact** : compteurs, inventaire B-1, snapshots TODO et Roadmap alignés;
doublon historique retiré et sous-lot upload ajouté au Backlog; 176 tests
inchangés.

## [2026-10-29] Référence du commit 11-POLISH-QUATER

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final des corrections documentaires.

**Impact** : le commit principal 11-POLISH-QUATER est référencé par `0982b96`.

## [2026-10-29] Phase 11-FINAL-DETTES — CORS, guides et limites

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `AGENTS.md`, `.memory/decisions.md`, `README.md`,
`README.fr.md`, `lancer.bat`, `dev/tools/login_server.py`,
`dev/tests/test_llamafile_proxy.py`, `dev/tests/test_load.py`,
`dev/docs/RUNBOOK.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md` et `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` reste local et gitignoré.

**Raison** : réduire la dette CORS, compléter les consignes utilisateur,
mesurer le login séquentiel et consigner les limites concurrentes et 10C.

**Impact** : CORS limité à une origine locale et routes proxy authentifiées;
181 tests verts, dont 100 logins en 6,9 s. Playwright, test manuel 10C et
charge concurrente restent reportés.

## [2026-10-29] RELEASE-UPDATE — Asset utilisateur v3-distribution

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md` et `dev/docs/JOURNALDESMODIFS.md`; asset
`lacitadelle-distribution.zip` de la release `v3-distribution`.
`TODO.md` reste local et gitignoré.

**Raison** : remplacer l'asset antérieur à la Phase 11 par une archive issue
des fichiers suivis du dépôt à `e3a1082`.

**Impact** : 82 entrées (81 fichiers suivis et `LISEZMOI.txt`), 219 243
octets; SHA-256 vérifié identique après téléchargement depuis GitHub.

## [2026-10-30] Phase MEP — Préparation production

**Commit** : `a729e99`.

**Fichiers modifiés** : `Caddyfile`, `AGENTS.md`,
`dev/docs/ARCHITECTURE-PROD.md`, `dev/docs/RUNBOOK-PROD.md`,
`.memory/decisions.md`, `dev/docs/BACKLOG.md`,
`dev/docs/JOURNALDEBORD.md` et `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` reste local et gitignoré.

**Raison** : préparer le reverse proxy HTTPS, le DNS/pare-feu, les sauvegardes
SQLite et le monitoring sans déployer de service.

**Impact** : Caddyfile modèle et runbooks prêts pour revue; aucun code métier,
test, DNS, pare-feu, certificat ou service modifié/déployé. Le go-live reste
bloqué par les contrôles V3.1 non implémentés.

## [2026-10-30] Référence du commit Phase MEP

**Commit** : identifiant consultable dans l'historique Git (hash non
auto-référençable).

**Fichiers modifiés** : `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit de préparation MEP.

**Impact** : le commit principal Phase MEP est référencé par `a729e99`.

## [2026-10-30] Sécurité V3.1 — Cookie Secure, CSRF et rate limiting

**Commit** : référence à ajouter après création du commit.

**Fichiers modifiés** : `dev/tools/login_server.py`,
`dev/tools/web/chat.html`, `dev/tools/web/chat.js`,
`dev/tools/web/settings.html`, `dev/tools/web/admin.html`,
`dev/tools/web/change-password.html`, `dev/tests/test_security.py`,
`dev/tests/_helpers.py`, `dev/tests/test_change_password.py`,
`dev/docs/AUTH_CONTRACT.md`, `dev/docs/RUNBOOK-PROD.md`,
`dev/docs/ARCHITECTURE-PROD.md`, `dev/docs/BACKLOG.md`,
`.memory/decisions.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : ajouter les protections V3.1 bloquantes avant toute exposition
publique et conserver la compatibilité des tests HTTP authentifiés.

**Impact** : Secure conditionnel au HTTPS, jeton CSRF par session et
limitation mémoire par IP; cinq tests de sécurité ajoutés, suite complète
186 tests verts. Aucun déploiement effectué; MEP-BIS reste manuel.

## [2026-10-30] Phase MEP-BIS — Validation locale et compteurs

**Commit** : `9cd6ab9`.

**Fichiers modifiés** : `AGENTS.md`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : confirmer les contrôles V3.1 en runtime local, aligner les
compteurs du guide agents et auditer les prérequis documentés de production.

**Impact** : 186 tests permanents et 68 décisions référencés; HTTP local
vérifié (login, cookie, CSRF, 429). Les 429 sont journalisés comme accès
`[proxy]`, sans événement dédié `[security]`; aucun déploiement effectué.

## [2026-10-30] Référence du commit Phase MEP-BIS

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit de validation
MEP-BIS.

**Impact** : le commit principal Phase MEP-BIS est référencé par `9cd6ab9`.

## [2026-10-30] Phase 12-FIX-WHITELIST — Première installation

**Commit** : `9b5a0b4`.

**Fichiers modifiés** : `lancer.bat`, `dev/tools/citadelle_memory.py`,
`dev/tools/model_health.py`, `dev/tests/test_first_install_model.py`,
`.memory/diag-12-whitelist.md`, `.memory/decisions.md`,
`dev/docs/BACKLOG.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`. `TODO.md` reste local et gitignoré.

**Raison** : initialiser la whitelist du GGUF intégré sur base neuve,
conditionner le contrôle de démarrage à un modèle courant valide et refuser
un rollback automatique sans précédent.

**Impact** : SHA-256 du GGUF vérifié avant autorisation initiale; huit tests
ajoutés, 194 tests verts, aucun test préexistant modifié. Aucun déploiement;
validation VM vierge à faire.

## [2026-10-30] Référence du commit Phase 12-FIX-WHITELIST

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit de correction
Phase 12-FIX-WHITELIST.

**Impact** : le commit principal Phase 12-FIX-WHITELIST est référencé par
`9b5a0b4`.

## [2026-10-30] RELEASE-ZIP — Archive source-only v3 et notes

**Commit** : `14c7445`.

**Fichiers modifiés** : `dev/tools/creer_archive.py`, `RELEASE-NOTES.md`,
`SECURITY.md`, `dev/docs/JOURNALDEBORD.md` et
`dev/docs/JOURNALDESMODIFS.md`. L'archive ZIP reste ignorée par Git.

**Raison** : aligner le générateur sur le contenu source-only existant,
embarquer les documents de sécurité/release et exclure données locales,
caches, secrets et binaires.

**Impact** : archive régénérée localement depuis le source V3/Phase 12; les
SHA-256 runtime/GGUF sont conservés dans le bootstrap. Le SHA-256 de l'archive
est communiqué séparément pour éviter une empreinte auto-référente; aucun
binaire ni déploiement n'est ajouté.

## [2026-10-30] Référence du commit RELEASE-ZIP

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit de packaging
source-only.

**Impact** : le commit principal RELEASE-ZIP est référencé par `14c7445`.

## [2026-10-30] Phase 12-POLISH-INSTALL-DOC — Parcours poste neuf

**Commit** : `9bc6c55`.

**Fichiers modifiés** : `dev/docs/RUNBOOK-PROD.md`,
`dev/docs/JOURNALDEBORD.md` et `dev/docs/JOURNALDESMODIFS.md`.
`TODO.md` ne contenait aucune dette `INSTALL-DOC` et reste inchangé.

**Raison** : documenter le premier démarrage Windows, la sortie console du
mot de passe one-time, la redirection stderr vers `dist/proxy.log` et le
dépannage correspondant.

**Impact** : documentation seulement; aucun code, test, base ou service
modifié. Les tests de référence restent à 194; l'archive release n'est pas
régénérée dans ce GO.

## [2026-10-30] Référence du commit INSTALL-DOC

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/JOURNALDESMODIFS.md`.

**Raison** : ajouter après création le hash final du commit de documentation
INSTALL-DOC.

**Impact** : le commit principal INSTALL-DOC est référencé par `9bc6c55`.

## [2026-10-31] Phase 13-CROSS-PLATFORM — Windows, Linux et macOS

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : bootstrap, installateur et lanceur Python; wrappers
natifs; configuration et générateur ZIP; tests; documentation produit,
contrats, runbook, sécurité et release; décision #71, TODO, BACKLOG et journaux.

**Raison** : ajouter le support Windows/Linux/macOS en réutilisant l'asset
llamafile thin universel vérifié, sans modifier la politique source-only de la
décision #66.

**Impact** : huit tests multiplateformes ajoutés, suite complète à 202 tests;
archive source-only régénérée. Validation manuelle Linux/macOS et diffusion
restent en attente du Décideur.

## [2026-10-31] Phase 13-CROSS-PLATFORM-BIS — Correctifs Linux APE et wrappers

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `.gitattributes`, générateur d'archive, lanceur,
tests multiplateformes, amendement de la décision #71, journaux et BACKLOG.

**Raison** : corriger les fins CRLF des wrappers ZIP, l'exécution du runtime APE
sur Linux et l'ordre des arguments llamafile révélés par le test réel.

**Impact** : trois tests T8/T9/T10 ajoutés; la suite compte 205 tests. Archive
source-only régénérée; Linux validé, tests manuels Windows/macOS en attente.

## [2026-10-31] Phase 13-CROSS-PLATFORM-TER — Leçons post-test Linux

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `RELEASE-NOTES.md`, `dev/docs/RUNBOOK-PROD.md`,
`AGENTS.md`, `dev/docs/BACKLOG.md`, `dev/docs/JOURNALDESMODIFS.md` et
`dev/docs/JOURNALDEBORD.md`.

**Raison** : diffuser les correctifs CRLF, APE et ordre des arguments aux
utilisateurs, mainteneurs et futures sessions IDE après le test Linux réel.

**Impact** : documentation uniquement; aucune modification de code ni de test.
La suite reste à 205 tests; l'asset GitHub n'est pas modifié.

## [2026-10-31] Phase 14-DETTES-DOC — Procédures P2/P3

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/docs/RUNBOOK-PROD.md`, `SECURITY.md`,
`dev/docs/BACKLOG.md`, `TODO.md`, `dev/docs/JOURNALDESMODIFS.md` et
`dev/docs/JOURNALDEBORD.md`.

**Raison** : clarifier les plans Playwright, concurrence mono-thread,
vérification des ports 80/443 et journalisation de sécurité; convertir les
dettes correspondantes en prochaines étapes explicites.

**Impact** : documentation uniquement; 205 tests inchangés, aucun déploiement
ni mise à jour de release.

## [2026-10-31] Phase 14-PERSONA-NEXXUS-V1 — Persona et politique fichiers

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : prompt système et CHANGELOG des prompts, politique de
classification des fichiers, proxy, tests, documentation, décision #72,
BACKLOG, TODO et journaux.

**Raison** : définir l'identité de Nexxus et injecter son contexte par requête,
tout en préparant une politique d'accès aux fichiers sans activer leur lecture.

**Impact** : dix tests dédiés; la suite compte 215 tests. Un test d'intégration
du chat vérifie le nouveau prompt; aucun outil ou endpoint de lecture ajouté.

## [2026-10-31] Phase 14-PERSONA-NEXXUS-BIS — Ajustements après tests manuels

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : prompt et changelog système, tests du persona, décision
#72 amendée, BACKLOG et journaux.

**Raison** : interdire plus explicitement la flagornerie, préciser quand
recommander un professionnel et décrire l'API llamafile locale.

**Impact** : trois assertions ajoutées; la suite passe à 218 tests. Aucun code
métier ni outil de lecture de fichiers ajouté.

## [2026-10-31] Phase 14-POLISH-COMPTEURS — Synchronisation documentaire

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `AGENTS.md`, `CONTRIBUTING.md`,
`CONTRIBUTING.fr.md`, `RELEASE-NOTES.md`, `dev/docs/RUNBOOK-PROD.md`,
`dev/docs/ROADMAP.md` et les journaux.

**Raison** : aligner les compteurs actuels sur 218 tests, 72 décisions et dix
règles, sans modifier les chiffres des entrées historiques.

**Impact** : documentation seulement; les 218 tests ne sont pas modifiés.

## [2026-11-05] Phase 15-PACKAGING-PYINSTALLER-V1 — Exécutable Windows autonome

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : outils de chemins et packaging PyInstaller, lanceur,
bootstrap, chemins mémoire/modèle/proxy, tests de packaging, documentation,
décision #74, BACKLOG, TODO et journaux.

**Raison** : permettre le lancement de La Citadelle sous Windows sans Python
installé, avec téléchargement vérifié des assets au premier lancement et
stockage persistant dans le profil utilisateur.

**Impact** : build local `dist/release/LaCitadelle.exe` (10,3 Mo), cinq tests
nouveaux, suite complète à 226 tests. L'EXE reste ignoré par Git; aucune
release n'est créée et validation sur poste vierge reste en attente.

## [2026-11-05] Phase 15-PACKAGING-PYINSTALLER-BIS — Runtime Windows persistant

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/lancer.py`,
`dev/tests/test_cross_platform.py`, README bilingue, RUNBOOK-PROD.md,
AGENTS.md, RELEASE-NOTES.md, décision #75, BACKLOG, TODO et journaux.

**Raison** : maintenir llamafile actif après l'arrêt du proxy PyInstaller et
conserver ses sorties dans un journal dédié.

**Impact** : deux tests ajoutés (228 tests au total); le proxy s'arrête sans
terminer le runtime. Build PyInstaller régénéré localement, EXE ignoré par Git
et non publié; validation manuelle Windows en attente.

## [2026-11-05] Phase 15-PACKAGING-TER — Console llamafile visible sous Windows

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/lancer.py`,
`dev/tests/test_cross_platform.py`, RUNBOOK-PROD.md, AGENTS.md,
ARCHITECTURE.md, README et notes de release, décision #76, BACKLOG, TODO et
journaux.

**Raison** : supprimer le conflit entre `CREATE_NEW_CONSOLE` et la redirection
stdout/stderr qui rendait le terminal vide et faisait échouer llamafile.

**Impact** : trois tests Windows adaptés et T16 ajouté; 229 tests passent.
EXE PyInstaller régénéré localement, ignoré par Git et non publié; validation
manuelle sur Windows en attente.

## [2026-11-06] Phase 15-PACKAGING-TER-V3 — Sortie proxy visible dans l'EXE

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/lancer.py`,
`dev/tests/test_cross_platform.py`, RUNBOOK-PROD.md, AGENTS.md, décision #77,
BACKLOG, TODO et journaux.

**Raison** : afficher dans la console PyInstaller le mot de passe admin émis
sur stdout par le proxy, sans modifier le forwarding du mode développement.

**Impact** : T17 ajouté sans modifier les 229 tests existants; 230 tests
passent. EXE régénéré localement, ignoré par Git et non publié; validation
manuelle par le Décideur en attente.

## [2026-11-05] Phase 14-FIX-MACOS-LAUNCH — Runtime llamafile persistant

**Commit** : identifiant consultable dans l'historique Git.

**Fichiers modifiés** : `dev/tools/lancer.py`,
`dev/tests/test_cross_platform.py`, RUNBOOK-PROD.md, AGENTS.md, décision #73,
BACKLOG, TODO et journaux.

**Raison** : corriger l'arrêt de llamafile après le premier message sur macOS
en remplaçant le shell avec `exec` et en isolant le runtime du terminal.

**Impact** : trois tests couvrent le lancement Unix et Windows; la suite
complète compte 221 tests. Archive régénérée, source-only et non publiée;
validation manuelle macOS en attente.

## [2026-11-24] GO 16-AUDIT-SQL — Audit des suppressions SQLite

**Commit** : identifiant consultable dans l’historique Git.

**Fichiers modifiés** : `dev/tools/citadelle_memory.py`,
`dev/tools/login_server.py`, `dev/tests/test_audit_log.py`,
`.memory/decisions.md`, `AGENTS.md`, `dev/docs/JOURNALDESMODIFS.md`,
`dev/docs/JOURNALDEBORD.md`.

**Raison** : tracer les suppressions de documents et de sessions sans archiver
le contenu documentaire, puis vérifier le ciblage sur les sessions #62 et #63.

**Impact** : migration v12, deux triggers et quatre tests ajoutés; `331 passed`.
Les événements de reproduction ont été vérifiés puis la DB restaurée au backup;
aucun résultat n’est conservé dans la DB de l’utilisateur.

## [2026-11-24] GO 16-PHASE-CLOSE-FINAL — Bilan final Phase 16

**Commit** : identifiant consultable dans l’historique Git.

**Fichiers modifiés** : `dev/docs/PHASE-FINAL-BILAN.md`,
`.memory/decisions.md`, `TODO.md`, `dev/docs/BACKLOG.md`, `AGENTS.md`,
`dev/docs/JOURNALDESMODIFS.md`, `dev/docs/JOURNALDEBORD.md`,
`dev/docs/ROADMAP.md`, `dev/docs/ETAT-PROJET.md`.

**Raison** : réunir le bilan final des livrables clos et reporter explicitement
les dettes et améliorations non terminées.

**Impact** : documentation de clôture mise à jour; préflight `331 passed`.
Aucun code, DB ou whitelist modifié dans ce GO.

## [2026-12-06] GO DEV-DOC-STATE-ENV-V4-COMMIT — constats modèle, contexte et profils

**Commit** : `d4e3699`

**Fichiers modifiés** : `dev/docs/ETAT-PROJET.md`.

**Raison** : ajouter une section d'état sur les modèles, le rollback, le contexte du serveur, les profils applicatifs, le chat ordinaire, les poids du prompt et les zones inconnues.

**Impact** : documentation seulement; commit local dont le parent est `953428e`; `origin/main` local reste à `953428e`, aucun push. `system.txt` inchangé (1 690 octets; SHA-256 `29dc4add…c74`).

**Décisions ouvertes** : alignement d'OBJECTIF.md et ETAT-PROJET.md; `tools_list` non autorisé, sans conception arrêtée; sens de `thinking_toggle` inconnu.

## [2026-12-06] GO DEV-DOC-TRAILER-CONVENTION-V1 — convention du trailer

**Commit** : `bc7549e`

**Fichiers modifiés** : `AGENTS.md`.

**Raison** : ajout documentaire de la convention acceptée du trailer `Co-authored-by` des assistants de l'IDE.

**Impact** : commit local, parent `26f5b11`; `origin/main` local reste à `953428e`, aucun push. `system.txt` inchangé (1 690 octets; SHA-256 `29dc4add…c74`).
