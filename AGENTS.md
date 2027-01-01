# La Citadelle — Instructions agents

## Identité du projet

Application locale pour public non-technique : runtime llamafile-thin et GGUF
téléchargés séparément, proxy Python et webchat. La distribution utilisateur
est une archive ZIP autonome, sans Git. Le projet s'appuie sur
mozilla-ai/llamafile.

## État actuel

V3.1 fonctionnelle localement. La distribution source-only prend en charge
Windows, Linux et macOS via `install.py`/`lancer.py` et les wrappers natifs.
Un build PyInstaller Windows autonome est disponible; il télécharge runtime et
GGUF au premier lancement et conserve les données sous `%APPDATA%\LaCitadelle\`.
La suite contient 596 cas de test collectés; `.memory/decisions.md` comporte
149 décisions.
V3.0/V3.1 désignent les versions du périmètre d'authentification.

<!-- Décisions comptées le 2026-12-01; 596 cas vérifiés par pytest
--collect-only le 2026-12-28. Suite complète du 2026-12-28 : succès et échecs préexistants, identiques aux domaines déjà en échec avant C3/C4. Le résultat des vérifications ciblées est consigné dans JOURNALDESMODIFs.md. -->

## Références projet

| Fichier                                                                           | Rôle                                                 |
| --------------------------------------------------------------------------------- | ---------------------------------------------------- |
| [README.md](./README.md) / [README.fr.md](./README.fr.md)                         | Guide du produit pour l'utilisateur                  |
| [CONTRIBUTING.md](./CONTRIBUTING.md) / [CONTRIBUTING.fr.md](./CONTRIBUTING.fr.md) | Guide de contribution                                |
| [LICENSE](./LICENSE)                                                              | Licence du projet                                    |
| [CHANGELOG.md](./CHANGELOG.md)                                                    | Pointeur vers les documents d'historique             |
| [AGENTS.md](./AGENTS.md)                                                          | Instructions et règles agents                        |
| [ARCHITECTURE.md](./dev/docs/ARCHITECTURE.md)                                     | Architecture et flux                                 |
| [CARTE-DEPOT.md](./dev/docs/CARTE-DEPOT.md)                                       | Carte concise des domaines, points d’entrée et tests |
| [RUNBOOK.md](./dev/docs/RUNBOOK.md)                                               | Procédures d'exploitation manuelles                  |
| [OBJECTIF.md](./dev/docs/OBJECTIF.md)                                             | Objectifs et périmètre produit                       |
| [ROADMAP.md](./dev/docs/ROADMAP.md)                                               | Histoire du projet par phase                         |
| [BACKLOG.md](./dev/docs/BACKLOG.md)                                               | Tâches futures validées                              |
| [JOURNALDEBORD.md](./dev/docs/JOURNALDEBORD.md)                                   | Chronologie des sessions                             |
| [JOURNALDESMODIFS.md](./dev/docs/JOURNALDESMODIFS.md)                             | Synthèse par commit                                  |
| [.memory/decisions.md](./.memory/decisions.md)                                    | Décisions actées                                     |
| [.memory/instructions.md](./.memory/instructions.md)                              | Rappel et pointeurs agents                           |
| [.memory/preferences.md](./.memory/preferences.md)                                | Préférences du décideur                              |
| [.memory/quirks.md](./.memory/quirks.md)                                          | Particularités et pièges                             |
| [.memory/security.md](./.memory/security.md)                                      | Règles de sécurité                                   |
| [TODO.md](./TODO.md)                                                              | Liste partagée des actions actives                   |

## Ordre de lecture pour un contributeur ou un agent

Pour comprendre le projet et savoir quoi faire, lire dans cet ordre :

1. **README.md / README.fr.md** : comprendre le produit pour l'utilisateur final.
2. **CONTRIBUTING.md / CONTRIBUTING.fr.md** : comprendre comment contribuer.
3. **AGENTS.md** : comprendre les règles de collaboration (10 règles structurelles).
4. **dev/docs/ROADMAP.md** : comprendre l'histoire du projet par phase (V1 → Phase 15).
5. **dev/docs/BACKLOG.md** : comprendre les tâches futures validées (B-1, B-2).
6. **.memory/decisions.md** : comprendre les décisions actées (149 décisions datées).
7. **dev/docs/JOURNALDEBORD.md / dev/docs/JOURNALDESMODIFS.md** : consulter la chronologie des sessions et la synthèse par commit.
8. **TODO.md** : consulter la liste partagée des actions encore à mener.
9. **CHANGELOG.md** : suivre ses pointeurs vers les documents d'historique.

Après cette lecture, un contributeur ou un agent connaît le produit, les règles,
l'histoire, les décisions et les tâches futures validées.

## Règles agents

Les règles complètes sont dans `.github/agents/rules/*.instructions.md` (format
Cursor, lu nativement par Cursor). VS Code + Copilot ne les lit PAS
directement : cette section est le résumé opérationnel pour Copilot.
En cas de changement d'une règle, mettre à jour les deux.

- **karpathy-guidelines.instructions.md** : hypothèses explicites avant de coder,
  simplicité (pas d'abstraction spéculative), changements
  chirurgicaux (ne toucher que ce qui est nécessaire), critères
  vérifiables.
- **ponytail.instructions.md** : YAGNI, réutiliser l'existant (stdlib >
  dépendance installée > code nouveau), diff minimal, cause racine
  des bugs (grep les callers).
- **review-simplify-verif.instructions.md** : cycle obligatoire
  Review → Simplify → Verif pour toute nouvelle fonctionnalité.
  Interdit : coder → supposer → passer à autre chose. Statut final
  explicite : OK / BLOQUÉ / PARTIEL.

### Cross-platform — Pièges à ne pas réintroduire

- **Wrappers Unix en LF** : les fichiers `.sh` et `.command` doivent rester en
  LF. `.gitattributes` impose leurs fins de ligne et `creer_archive.py`
  normalise les fichiers ZIP. Ne pas retirer ces protections.
- **Llamafile = APE** : sur Linux/macOS, lancer le runtime via `sh -c` avec
  les arguments construits par `shlex.join`, jamais par un `Popen` direct.
  Voir `dev/tools/lancer.py`, fonction `start_llamafile`.
- **macOS/Linux : lancement llamafile** : toujours utiliser
  `sh -c "exec llamafile ..."` avec `start_new_session=True`. Ne jamais
  retirer l'`exec` ni l'isolation de session; voir la section macOS du
  RUNBOOK-PROD.md.
- **Windows + PyInstaller : terminal llamafile** : conserver
  `CREATE_NEW_CONSOLE` sans rediriger stdout/stderr; llamafile écrit dans sa
  propre console. Ne pas le tuer dans le `finally`; il reste actif après
  l'arrêt du proxy.
- **Mot de passe admin sous PyInstaller** : lancer le proxy avec `stdout=None`
  pour afficher son mot de passe initial dans la console de l'EXE; conserver
  `stdout=PIPE` et le thread de forwarding en mode développement.
- **Markdown du chat : XSS** : parser les réponses avec Marked puis toujours
  les assainir avec DOMPurify et une liste autorisée de balises/attributs avant
  leur insertion. Ne jamais injecter directement le HTML produit par Marked.
- **Ordre des arguments** : `-m <GGUF>` doit toujours précéder `--server`.
- **Validation réelle** : les mocks OS des tests ne remplacent pas une
  validation manuelle sur chaque OS avant release. Les tests T8 (LF), T9
  (`sh -c`) et T10 (appel direct Windows) sont dans
  `dev/tests/test_cross_platform.py`.
- Le test T16 vérifie `CREATE_NEW_CONSOLE` sans redirection Windows; T17
  vérifie l'affichage du proxy en mode EXE. Les tests de rendu Markdown sont
  dans `dev/tests/test_chat_markdown.py`.

### Persona Nexxus et sécurité des fichiers

- Le persona est défini dans `dev/tools/prompts/system.txt` et injecté avec
  les données de contexte par `login_server.py`.
- La politique de classification est dans `dev/tools/security_files.py` :
  public, sensible et critique. Aucun outil de lecture de fichiers n'est
  activé; ne pas en ajouter sans GO explicite.
- Ne pas modifier le prompt ou la politique de fichiers sans GO explicite.

### Packaging one-click

- En mode PyInstaller one-file, localiser les ressources avec
  `paths.get_bundle_dir()` (`sys._MEIPASS`); ne pas utiliser le dossier de
  `sys.executable` pour les fichiers inclus dans le bundle.
- Les données persistantes et les téléchargements gelés vont dans
  `paths.get_data_dir()` / `paths.get_assets_dir()`. Préserver les chemins
  actuels en mode développement.
- Ne jamais nettoyer `dist/` au complet pendant un build; le runtime de
  développement et d'autres artefacts peuvent s'y trouver. Écrire uniquement
  l'EXE attendu dans `dist/release/` et les temporaires dans un dossier dédié.
- L'EXE relance le proxy avec son mode interne; lui passer `login_server.py`
  comme argument Python ne fonctionne pas quand le binaire est gelé.

## Règles non-négociables

1. Toute décision structurante va dans `.memory/decisions.md`, datée, avec Contexte / Décision / Conséquences.
2. Règle de périmètre v1 : toute proposition d'ajout (tool calling, GUI, gestionnaire de téléchargement, agent PC) doit être reportée dans `dev/docs/OBJECTIF.md` section 6 avec version cible. Élargir le périmètre exige une nouvelle entrée dans `decisions.md` validée par le décideur.
3. Aucune décision technique structurante (langage, packaging, dépendance à llamafile) tant que `OBJECTIF.md` contient un `TODO:` non résolu.
4. `AGENTS.md` est la source de vérité des instructions agents. `.github/copilot-instructions.md` et `.memory/instructions.md` ne font que pointer vers lui et rappeler les règles vitales.
5. Intégrité de `.memory/` et `.github/copilot-instructions.md` : aucun
   outil externe (skill, extension, agent de normalisation) ne peut modifier
   un fichier de `.memory/` ou `.github/copilot-instructions.md` sans
   instruction explicite du décideur. L'agent lui-même ne peut pas ajouter,
   modifier ou supprimer une entrée de `.memory/decisions.md` sans instruction
   explicite du décideur dans la conversation courante. Le format de
   `decisions.md` est normatif : chaque entrée commence par
   `## [AAAA-MM-JJ] Titre` et contient les champs Contexte / Décision(s) /
   Conséquences. Après chaque session, l'agent doit vérifier : (a) le nombre
   d'entrées datées, (b) la présence des trois champs dans chaque entrée,
   (c) l'absence d'entrées parasites non datées, (d) l'absence de blocs
   injectés par des outils externes dans `copilot-instructions.md`. En cas
   d'écart, signaler sans corriger — le décideur tranche. Les outils Ponytail
   et hacklm-memory (et tout outil similaire) sont explicitement interdits
   d'action sur `.memory/` et `.github/copilot-instructions.md`. Voir
   `dev/docs/OUTILS_INTRUSIFS.md` pour la liste à jour.
6. Vérification post-session des fichiers sensibles : à la fin de chaque
   session, l'agent doit exécuter `git status --short` et confirmer que les
   SEULS fichiers modifiés sont ceux attendus dans la tâche courante. Toute
   modification non attendue (notamment sur `.memory/`,
   `.github/copilot-instructions.md`, `.github/agents/rules/`,
   `AGENTS.md`) doit être signalée immédiatement au décideur, sans correction
   automatique. Vérifier aussi l'absence de réinjection hacklm-memory dans
   `.github/copilot-instructions.md` et si l'artefact gitignored
   `dev/tests/system-commandline-sentinel-files/` réapparaît après un push ;
   voir `dev/docs/OUTILS_INTRUSIFS.md` pour sa suppression manuelle.
7. Interdiction de réécrire l'historique Git : aucun `git commit
--amend`, `git rebase`, `git push --force` ou `git push
--force-with-lease` ne peut être exécuté sans autorisation explicite
   du décideur dans la conversation courante. Si un commit doit être
   corrigé, créer un NOUVEAU commit par-dessus (ex. "fix: correction
   X"), pas un amend. Si un fichier a été oublié dans un commit
   précédent, créer un NOUVEAU commit, pas un amend. Toute violation
   de cette règle doit être signalée immédiatement au décideur.

**Trailer de co-création (convention acceptée par le propriétaire)** :

- Les assistants de l'IDE ajoutent automatiquement un trailer `Co-authored-by` aux commits qu'ils créent. Le propriétaire utilise plusieurs outils (Copilot, Cursor, Antigravity, VS Code) et accepte cette trace.
- Ne pas retirer ce trailer, ne pas réécrire l'historique pour le supprimer, et ne pas le signaler comme écart.
- Constat du 2026-12-06 : sur les commits `d4e3699` et `26f5b11`, Git interprète le trailer comme valide (`git interpret-trailers --parse`).
- Le trailer ne remplace ni l'entrée de journal ni la validation du propriétaire.

### Règle 18 — Tests associés aux fichiers modifiés

À chaque modification d'un fichier couvert par un test automatisé, mettre à
jour le ou les tests associés dans le même GO afin qu'ils reflètent le contrat
résultant, puis exécuter les tests ciblés. Si le changement introduit un
comportement non couvert, créer le test associé dans le même GO. Une
modification limitée à la documentation ou aux commentaires sans effet
comportemental ne nécessite pas de test. Si le périmètre du GO empêche la mise
à jour ou l'exécution d'un test nécessaire, le signaler et demander un GO
distinct; ne pas présenter la vérification comme faite.

## Workflow attendu

Début de session : lire `AGENTS.md`, `.memory/decisions.md`, `.memory/instructions.md`.
Fin de session : ajouter une ligne dans `dev/docs/JOURNALDEBORD.md` (date + fait + prochaine étape).

## Suivi et traçabilité

Ce projet applique dix règles structurelles pour garantir la traçabilité.
Elles s'appliquent à tous les GO (décideur, IDE, agents IA).

### Règle 1 — TODO de session obligatoire

Toute réponse associée à un GO commence par une TODO explicite et se termine
par la même TODO avec les cases cochées :

```text
TODO Phase X :

- [ ] Tâche 1 : ...
- [ ] Tâche 2 : ...
- [ ] Tâche 3 : ...
```

Les tâches non terminées sont explicitement listées en fin de GO.

### Règle 2 — JOURNALDESMODIFS.md maintenu à chaque commit structurant

Tout commit qui touche du code, de la configuration, de la documentation ou
des dépendances doit avoir une entrée dans `dev/docs/JOURNALDESMODIFS.md`
dans le même commit, sauf l'exception GO doc-only ci-dessous :

```text
[YYYY-MM-DD] <Titre court>
Commit : <hash court>

Fichiers modifiés : liste
Raison : pourquoi
Impact : code / distribution / tests
```

En dehors de l'exception GO doc-only ci-dessous, un commit structurant sans
entrée dans `JOURNALDESMODIFS.md` n'est pas terminé.
`JOURNALDEBORD.md` reste la chronologie des sessions (une ligne par session,
datée). `JOURNALDESMODIFS.md` est la synthèse par commit (une entrée par
commit structurant).

**Exception — GO doc-only** :

Un GO explicitement limité à la documentation peut omettre l'entrée de commit
dans `JOURNALDESMODIFS.md` s'il ne modifie que la politique, `TODO.md`,
`AGENTS.md`, `dev/docs/RUNBOOK-PROD.md`, `RELEASE-NOTES.md` ou `SECURITY.md`,
sans toucher au code métier (`login_server.py`, `citadelle_memory.py`,
`model_health.py`, `bootstrap.py`, `install.bat`, `lancer.bat`) ni aux tests.

- Le GO autorise explicitement cette exception.
- Le message de commit indique la nature doc-only du changement.
- La traçabilité du commit reste vérifiable avec `git log` et `git show`.

Cette exception concerne l'entrée par commit dans
`JOURNALDESMODIFS.md`; elle ne modifie pas le suivi des sessions dans
`JOURNALDEBORD.md`.

### Règle 3 — .gitignore proactif

Tout artefact généré (archives, backups, logs, caches, binaires) doit être
gitignoré dès sa première génération, jamais après avoir été commité par
erreur. `.gitignore` doit couvrir :

```text
dist/, backup/, *.zip, *.gguf,
*.log, __pycache__/, .pytest_cache/,
citadelle_data/, dev/tools/vendor/
```

### Règle 4 — Aucune modification hors GO

Aucune modification (fichier, commit, suppression, renommage) ne doit se
produire en dehors d'un GO validé. Si un besoin émerge en cours de route :
STOP, rédiger un GO complémentaire, puis l'exécuter.

Corollaires :

- Pas de `git commit --amend`, `git rebase` ni force-push.
- Pas de suppression de fichier suivi sans `git rm`.
- Pas de création de fichier dans un dossier non couvert par `.gitignore`
  sans vérifier les règles d'exclusion.

### Règle 5 — TODO.md maintenu à chaque GO

`TODO.md` (racine) est versionné et partagé. Il contient uniquement les
actions encore à mener; à chaque fin de GO, retirer les tâches terminées et
mettre à jour les actions actives. Les règles détaillées sont définies à la
Règle 10.

### Règle 6 — ROADMAP.md maintenue à chaque phase majeure

Mettre à jour `dev/docs/ROADMAP.md` à la clôture d'une phase majeure pour
consigner son objectif, son livrable et les commits et décisions associés.
Ne pas créer une entrée par GO; les phases majeures restent celles validées
dans la Roadmap.

### Règle 7 — BACKLOG.md maintenu (versionné)

`dev/docs/BACKLOG.md` est le plan de route daté des tâches validées,
versionné et public sur GitHub. Chaque tâche décrit son statut, sa date de
décision, ses dépendances, son périmètre, ses questions ouvertes et son
moment de traitement (à décider).

À chaque nouvelle tâche validée, ajouter une entrée datée dans `BACKLOG.md`.
À chaque clôture, mettre son statut à jour. Ne pas créer une entrée par GO.

Relation avec `TODO.md` :

- `BACKLOG.md` : plan versionné et daté, public, tâches validées uniquement.
- `TODO.md` : source partagée des actions actives uniquement.

Ne pas dupliquer dans `BACKLOG.md` le détail des décisions de
`.memory/decisions.md`.

### Règle 8 — CHANGELOG.md maintenu (pointeur)

`CHANGELOG.md` (racine) est un pointeur maintenu vers les documents
d'historique réels : `JOURNALDEBORD.md`, `JOURNALDESMODIFS.md`, `ROADMAP.md`,
`BACKLOG.md` et `.memory/decisions.md`.

Il ne duplique pas le contenu des journaux. En cas de déplacement ou de
renommage d'un de ces fichiers, mettre à jour `CHANGELOG.md` dans le même
commit.

### Règle 9 — Traçabilité immédiate dans TODO.md

Toute nouvelle décision, architecture ou proposition actée pendant une
conversation ou un GO doit être intégrée à `TODO.md` immédiatement, sans
attendre la fin du GO.

Cela évite la perte de contexte entre deux sessions et garantit que les
décisions sont tracées au moment où elles sont prises.

Une décision actée mais non planifiée doit apparaître dans la section
« En attente de validation Décideur » de `TODO.md`.

### Règle 10 — TODO.md vivant

`TODO.md` est la source de vérité des dettes actives. Il est versionné et
partagé.

- Seules les actions non terminées y figurent.
- Aucune tâche cochée `[x]` ne reste dans le fichier.
- La trace des tâches terminées est conservée dans
  `JOURNALDESMODIFS.md` et `JOURNALDEBORD.md`.
- Chaque entrée a un propriétaire : `Décideur`, `IDE` ou `à planifier`.

## Périmètre et non-objectifs

- V3.0 : pas de routes d'administration web.
- V3.1 : routes admin, HTTPS, CSRF et rate limiting.
- V3.2 : multi-admin.
- Pas de tool calling, d'agent PC ni de modification du code C++ de llamafile.

## Mémoire projet (.memory/)

Le dossier `.memory/` contient la mémoire longue des agents, complémentaire à `AGENTS.md`. Chaque contenu vit à un seul endroit; ne pas dupliquer les règles déjà définies ici ou dans `.github/copilot-instructions.md`.

| Fichier                   | Contenu                          | À lire quand                    |
| ------------------------- | -------------------------------- | ------------------------------- |
| `.memory/decisions.md`    | Décisions actées (149)           | Avant toute action structurante |
| `.memory/instructions.md` | Rappel et pointeurs              | En début de session             |
| `.memory/preferences.md`  | Préférences du décideur          | Avant de proposer une solution  |
| `.memory/quirks.md`       | Pièges et particularités         | Avant de coder                  |
| `.memory/security.md`     | Règles de sécurité               | Avant tout code de sécurité     |
| `.memory/cleanup.log`     | Artefact d'outil, ignoré par Git | Ne pas versionner               |

Avant d'ajouter une règle dans `.memory/`, vérifier qu'elle n'existe pas déjà dans `AGENTS.md` ou `.github/copilot-instructions.md`; si elle existe, ajouter un pointeur plutôt que la recopier.

**Pattern documentaire** : garder courts les fichiers fréquemment lus et les faire pointer vers les détails. Si un contrat dépasse environ 400 lignes, le scinder au cas par cas en `<NOM>.md` (principal, pointeur et résumé) et `<NOM>_V<version>.md` (détails par version). Voir aussi `.memory/preferences.md`.

## Règles de rédaction des GO (Phase 16)

1. Les commits incluent JOURNALDESMODIFS.md et JOURNALDEBORD.md selon la
   Règle 2 ci-dessus.
2. TODO.md ne garde que les tâches actives; retirer les tâches terminées,
   sans les cocher (Règle 10).
3. Les décisions ne doivent pas affirmer plus que les preuves observées.
4. Mettre à jour les compteurs d'AGENTS.md quand le nombre de tests ou de
   décisions change.
5. Si un prérequis T0 échoue, arrêter avant de modifier le code.
6. **Pas de `Write` destructeur sur fichier existant** : ne jamais utiliser
   `Write(<fichier>)` sur un fichier existant de plus de 50 lignes. Utiliser
   `Update` avec contexte précis ou `Add-Content`. `Write` écrase tout le
   contenu.
7. **Pas de `git checkout/restore` auto** : `git checkout HEAD -- <fichier>`
   et `git restore` sont destructifs. Interdits sans autorisation explicite
   du Décideur.
8. **Un GO = une tâche = une preuve** : chaque GO doit contenir une seule
   tâche atomique et demander une seule preuve. Les GO complexes doivent être
   découpés en mini-GO séquentiels.
9. **Pas d'invention de tâches** : l'IDE ne doit jamais inventer un GO ou
   enchaîner plusieurs GO dans la même réponse. Si un GO est ambigu, demander
   confirmation.
10. **Pas d'enchaînement entre GO** : l'IDE s'arrête après chaque GO et
    attend le suivant. Aucune action ne doit être prise hors du périmètre
    d'un GO validé.
11. **Attention limite de tokens** : si un GO risque de produire plus de
    20 000 tokens de sortie (nombreux fichiers, longs diffs), le découper.
    La limite observée est 32 000 tokens.
12. **Audit avant release** : lancer `ponytail-audit` avant chaque
    release majeure. Consigner les fix identifiés. Ne pas livrer une release
    si l'audit révèle un Must Fix non résolu.
13. **État du projet à jour** : `dev/docs/ETAT-PROJET.md` doit être
    mis à jour à chaque release majeure ou changement significatif.
