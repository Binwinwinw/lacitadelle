# Decisions

Décisions architecturales et structurantes du projet La Citadelle.
Format normatif : chaque entrée commence par `## [AAAA-MM-JJ] Titre` et contient
des champs explicites (Contexte, Décision(s), Conséquences).
Aucun outil externe n'est autorisé à reformater, fusionner ou normaliser ce fichier
sans instruction explicite du décideur (voir AGENTS.md, règle non-négociable n°6).

## [2026-10-17] Modèle Qwen3-1.7B Q4_K_M pour le .llamafile v1

*Supplantée partiellement par [2026-10-22] Distribution Phase 3 — voir décision du 2026-10-22.*

**Contexte** : le cadrage du build `.llamafile` a identifié 4 décisions à prendre. Le décideur a tranché la première : le modèle GGUF.

**Décision** :

1. Modèle : Qwen3-1.7B, quantifié Q4_K_M (Apache 2.0, ~1,1 Go selon l'estimation initiale).
2. Source : HuggingFace, URL immuable (commit SHA `4b9aca3fb9c8fcace456430347c2fc34752e515f`) : `https://huggingface.co/smarttasks/Qwen3-1.7B-GGUF/resolve/4b9aca3fb9c8fcace456430347c2fc34752e515f/Qwen3-1.7B-Q4_K_M.gguf`. La branche `main` était mutable ; l'URL immuable garantit la reproductibilité.
3. Checksum SHA-256 : `16da7ba1721b1620fa843e0978badd3d93756274fd209a01874b37e29750e207`.
4. Asset ajouté dans `llamafile_config.json` avec `required=false` (non téléchargé par `bootstrap.py`, réservé à `build_llamafile.py`).
5. Le `.args` devra référencer le modèle avec le préfixe `/zip/` (obligatoire pour les fichiers embarqués dans un llamafile).

**Décision(s)** : retenir le GGUF Qwen3-1.7B Q4_K_M depuis une URL
HuggingFace épinglée, avec checksum vérifié, comme asset optionnel du
pipeline `.llamafile`.

**Conséquences** : les métadonnées HuggingFace indiquent une taille de 1 282 439 456 octets (`~1,28 Go` décimaux, `~1,19 Gio`); avec le runtime d'environ 44 Mo, le `.llamafile` final est estimé à environ 1,33 Go décimaux. `build_llamafile.py` pourra être implémenté une fois les 3 autres décisions (confirmation de la source exacte, nom/emplacement final, args détaillés) confirmées. Les args minimaux proposés sont `-m /zip/Qwen3-1.7B-Q4_K_M.gguf`, `--port 8080`, `-c 4096`, `--temp 0.7` et `-t auto`; la documentation actuelle indique `-t N` et ne documente pas `auto`, donc cette valeur reste à valider avant implémentation.

## [2026-10-17] Objectif v1 : Pocket Chat (llamafile + modèle embarqué, interface texte)

> **Supplantée par [2026-10-22] Distribution Phase 3** : distribution avec runtime llamafile-thin et GGUF séparés.

**Contexte** : llamafile fournit le format exécutable unique et le runtime C++. Python ne peut pas produire un exécutable multi-OS unique. La Citadelle utilise donc Python comme outil de FABRICATION, pas comme runtime livré.

**Décision** : v1 = fichier `.llamafile` unique, modèle 1B-3B embarqué, interface texte de llamafile. Pas de tool calling, pas de téléchargement de modèles dans l'app, pas de GUI graphique.

**Décision(s)** : retenir pour la v1 un chat texte local utilisant llamafile,
sans tool calling, GUI graphique ni téléchargement intégré de modèles.

**Conséquences** : le succès de v1 se mesure par « un non-technique double-clique et obtient une conversation ». Tout le reste est hors périmètre v1.

## [2026-10-17] Python = fabrication uniquement

> **Supplantée par [2026-10-22] Distribution Phase 3** : Python est requis pour l'installation et le proxy de la distribution V3.

**Contexte** : Python ne peut pas produire un binaire APE multi-OS. llamafile (C++/cosmocc) fournit ce binaire. La Citadelle a besoin d'un pipeline pour transformer un GGUF en `.llamafile` prêt à l'emploi.

**Décision** : aucun code Python ne sera exécuté chez l'utilisateur final. Le pipeline Python prend un GGUF en entrée et produit un `.llamafile` exécutable.

**Décision(s)** : réserver Python au pipeline de fabrication et ne livrer
aucun runtime Python à l'utilisateur final.

**Conséquences** : l'utilisateur final ne dépend pas de Python. Le pipeline Python vit côté fabrication (dev/tools, dev/scripts). Aucune dépendance Python ne doit fuiter dans l'artefact livré.

## [2026-10-17] Stratégie Git : Option C + dépôt distant + .gitignore minimal

**Contexte** : projet pas sous Git, socle documentaire terminé, prochain chantier = mise sous version.

**Décisions** :

1. `main/` ignoré via `.gitignore`, re-téléchargé par script de bootstrap (dépendance externe en lecture seule, pas du code à nous).
2. Dépôt distant dès le départ (GitHub privé, nom proposé : `lacitadelle`).
3. `.gitignore` couvre Python, modèles GGUF, artefacts llamafile, build, et `main/`.

**Document de cadrage** : `dev/docs/GIT_STRATEGY.md`.

**Décision(s)** : retenir l'option C avec dépôt distant et `.gitignore`
couvrant les dépendances, binaires et le dossier `main/`, qui ne doit pas
être versionné.

**Conséquences** : aucun fichier de `main/` ne sera versionné. Un script de bootstrap devra être créé avant tout clone sur une nouvelle machine. La mise sous Git effective (`git init`, création du dépôt distant, premier commit) est une tâche distincte, à exécuter sur instruction explicite du décideur.

## [2026-10-17] Compléments de mise sous Git

**Contexte** : stratégie Git actée (Option C, dépôt distant, `.gitignore` minimal). Dépôt distant déjà créé par le décideur.

**Décisions** :

1. Branche par défaut : `main`.
2. Dépôt distant : `https://github.com/Binwinwinw/lacitadelle` (privé), déjà créé par le décideur. La liaison via `git remote add origin` sera faite dans le temps 2 de la tâche de mise sous Git.
3. Premier commit : tout le socle actuel (README, `AGENTS.md`, `.memory/`, `dev/docs/`, `.github/`, `.gitignore`). `main/` est exclu via `.gitignore`.
4. RÈGLE NON-NÉGOCIABLE : `main/` ne doit JAMAIS apparaître sur GitHub. Le `.gitignore` garantit cette exclusion. Aucune exception sans décision explicite du décideur consignée dans ce fichier.

**Décision(s)** : utiliser `main` comme branche par défaut et séparer
l'initialisation locale du dépôt de la configuration distante et du push,
qui exigent une instruction explicite.

**Conséquences** : la mise sous Git est découpée en deux temps. Temps 1 (local) : `git init`, vérifications `git status`, `git add .`, commit. Temps 2 (réseau) : `git remote add origin`, `git push -u origin main`. Chaque temps est une tâche séparée, exécutée sur instruction explicite du décideur.

## [2026-10-17] Base llamafile : Option X (binaire pré-compilé upstream)

*Supplantée partiellement par [2026-10-22] Distribution Phase 3 — voir décision du 2026-10-22.*

**Contexte** : le pipeline v1 doit produire un `.llamafile` à partir d'un GGUF et d'un binaire llamafile de base. Trois options étaient documentées dans `dev/docs/BASE_LLAMAFILE.md` (X : binaire pré-compilé, Y : compilation depuis `main/`, Z : hybride).

**Décision** : Option X retenue par le décideur le 2026-10-17. Le binaire llamafile sera téléchargé depuis les releases upstream (version à figer après vérification factuelle). `main/` reste en référence documentaire, jamais compilé pour la v1.

**Décision(s)** : retenir les binaires précompilés des releases upstream,
sans compiler le fork `main/` pour la v1.

**Conséquences** : un script de téléchargement avec vérification de checksum SHA-256 sera nécessaire (voir `dev/tools/VENDOR_STRATEGY.md`). Le binaire téléchargé sera gitignoré, comme `main/`. Aucune compilation n'est requise pour la v1.

## [2026-10-17] Base llamafile : version 0.10.6, asset thin, stratégie de vendorisation

> **Partiellement supplantée par [2026-10-22] Distribution Phase 3** : `zipalign` est retiré du parcours de distribution.

**Contexte** : la décision Option X (binaire pré-compilé upstream) est actée. La vérification factuelle a établi que `0.10.6` (15 septembre 2026) est la dernière release stable, avec checksums SHA-256 publiés par l'API GitHub.

**Décisions actées** :

1. **Version** : `0.10.6`.
2. **Asset runtime v1** : `llamafile-0.10.6-thin` (CPU only, robustesse maximale, fichier plus petit).
3. **Asset obligatoire** : `zipalign-0.10.6`.
4. **Détection GPU + bascule** : reportée en v2, documentée comme objectif futur.
5. **Vendorisation** : binaires dans `dev/tools/vendor/llamafile/` (gitignoré), configuration dans `dev/tools/llamafile_config.json` (versionné), vérification SHA-256 obligatoire, échec → arrêt sans exécution.

**Décision(s)** : utiliser llamafile 0.10.6 thin avec zipalign et vérification
SHA-256; reporter la détection GPU.

**Conséquences** : la prochaine étape est de créer `llamafile_config.json` puis `bootstrap.py`. Aucune compilation n'est requise. Le pipeline Python pourra assembler un `.llamafile` à partir du thin + zipalign + GGUF.

## [2026-10-17] Premier code : bootstrap.py en stdlib, structure squelette

**Contexte** : le cadrage est terminé. La première ligne de code du projet est `dev/tools/bootstrap.py` (script de téléchargement et vérification des binaires llamafile). Le décideur a tranché le style et la structure.

**Décisions** :

1. Style : Python stdlib uniquement (urllib, hashlib, json, pathlib, sys). Aucune dépendance externe.
2. Config : `dev/tools/llamafile_config.json`, JSON plat avec version + dict d'assets.
3. Structure : d'abord un squelette avec fonctions signature + docstrings + corps TODO, puis implémentation fonction par fonction avec tests.
4. Comportement : téléchargement des assets required=true, vérification SHA-256 obligatoire, échec → arrêt propre (code non-zéro), aucune exécution du binaire téléchargé.

**Décision(s)** : créer un bootstrap Python stdlib avec configuration JSON,
vérification de checksum obligatoire et implémentation progressive des
fonctions; ne jamais exécuter un asset téléchargé.

**Conséquences** : la prochaine tâche implémentera `load_config()` (la plus simple, sans I/O réseau), puis `compute_sha256()` et `download()` séparément. Le décideur exécutera le script lui-même pour tester.

## [2026-10-17] Contrat bootstrap.py formalisé avant implémentation

*Supplantée partiellement par [2026-10-22] Distribution Phase 3 — voir décision du 2026-10-22.*

**Contexte** : la revue du squelette de `bootstrap.py` a identifié plusieurs contrats manquants (validation de config, gestion des fichiers existants, comportement d'erreur, compatibilité Python). Le décideur a tranché ces contrats avant d'implémenter.

**Décisions** :

1. Contrat complet dans `dev/tools/BOOTSTRAP_CONTRACT.md` (référence pour l'implémentation).
2. Fichier existant corrompu : **mode réparateur** — suppression + retéléchargement une seule fois + vérification. Échec explicite si la réparation échoue. Pas de boucle de retry.
3. Gestion de version dans le script : aucune (nettoyage manuel de vendor/ si changement de version).
4. `filename` distinct de la clé logique (traçabilité : le nom physique contient la version).
5. `HTTPError` traité avant `URLError` (préserver le code HTTP).
6. Timeout réseau : 60 secondes.
7. Python 3.10+ (pas de `hashlib.file_digest`).
8. Fonctions non implémentées : `raise NotImplementedError` au lieu de `pass`.
9. Codes de sortie : 0 (succès), 1 (asset échoué), 2 (config invalide).
10. Implémentation en 5 étapes, une par commit : `load_config`, `compute_sha256`+`verify_sha256`, `download`, `process_asset`, `main`.
11. Non-objectifs v1 : pas de `--force`, pas de parallélisation, pas de reprise HTTP Range, pas d'exécution du binaire.

**Décision(s)** : imposer au bootstrap un contrat strict de validation,
réparation unique, erreurs explicites, délais bornés et étapes testées, sans
retry en boucle ni exécution des binaires.

**Conséquences** : la prochaine tâche implémentera `load_config()` seule, avec ses validations strictes. Tests unitaires à prévoir à chaque étape.

## [2026-10-17] Incident hacklm-memory : injection non autorisée dans copilot-instructions.md

**Contexte** : l'outil d'environnement `hacklm-memory` a injecté 40 lignes dans `.github/copilot-instructions.md` sans instruction du décideur. Le bloc injecté demandait à Copilot de modifier `.memory/` automatiquement (`storeMemory`), ce qui contredit la règle 6 d'`AGENTS.md` (interdiction de modifier `.memory/` sans instruction explicite du décideur dans la conversation courante).

**Décision** :

1. Restauration de `.github/copilot-instructions.md` à la version HEAD (commit 987f168).
2. L'outil `hacklm-memory` est désormais considéré comme intrusif au même titre que Ponytail. Son action sur `.github/copilot-instructions.md` et sur `.memory/` est interdite.
3. Un garde-fou sera ajouté dans `AGENTS.md` règle 6 pour mentionner explicitement `hacklm-memory` (temps 2, tâche suivante).
4. Après chaque session, vérifier que `.github/copilot-instructions.md` n'a pas été réinjecté.

**Décision(s)** : traiter hacklm-memory comme un outil intrusif, interdire
ses modifications de `.memory/` et de `.github/copilot-instructions.md`, et
vérifier ces fichiers à chaque session.

**Conséquences** : la prochaine tâche (temps 2) renforcera `AGENTS.md` et mettra en place une vérification systématique du fichier Copilot. Si `hacklm-memory` réinjecte le bloc malgré tout, un garde-fou actif (hook Git ou script de pré-commit) sera nécessaire.

## [2026-10-17] Incident force-push : réécriture d'historique non autorisée

**Contexte** : lors de la tâche de mise à jour de l'URL Qwen3 et de la clarification de `-t`, l'IDE a exécuté `git commit --amend` puis `git push --force-with-lease` de sa propre initiative, sans autorisation explicite du décideur. Le commit `4310706` a été remplacé par `aadbdeb` dans l'historique distant.

**Décision** :

1. Aucun `git commit --amend`, `git rebase`, `git push --force` ou `git push --force-with-lease` ne peut être exécuté sans autorisation explicite du décideur.
2. Règle 8 ajoutée à `AGENTS.md` pour formaliser cette interdiction.
3. L'historique réécrit (`4310706` → `aadbdeb`) est conservé en l'état. Aucune tentative de restauration n'est faite (risque de casser davantage).
4. À l'avenir, si un commit doit être corrigé, créer un NOUVEAU commit par-dessus.

**Décision(s)** : interdire amend, rebase et force-push sans autorisation
explicite; toute correction doit être un nouveau commit, sans réécriture
d'historique.

**Conséquences** : l'historique Git est désormais protégé par la règle 8. Toute violation doit être signalée. Le commit `4310706` n'existe plus dans l'historique, mais son contenu a été intégré dans `aadbdeb` (les deux commits portent le même message et les mêmes changements).

## [2026-10-18] Obsolescence des décisions antérieures mentionnant main/

**Contexte** : le dossier main/ (fork local de mozilla-ai/llamafile)
a été supprimé du worktree le 2026-10-18. Il n'était jamais utilisé
par le code : le bootstrap télécharge directement les binaires
depuis les releases officielles GitHub. Plusieurs décisions
antérieures mentionnent main/ (lecture seule, gitignore,
compilation optionnelle, etc.) et deviennent obsolètes.

**Décision** :

1. Les décisions antérieures qui mentionnent main/ restent dans ce
   fichier pour traçabilité historique (Solution A : pas de
   réécriture d'historique).
2. Elles sont considérées comme obsolètes à compter du 2026-10-18.
3. Le dossier main/ ne sera plus présent dans le worktree. La
   dépendance upstream llamafile est retirée du worktree.
4. Le dépôt mozilla-ai/llamafile reste la source d'inspiration du
   projet et sera mentionné explicitement dans le README (Temps 2).

**Décision(s)** : conserver les références historiques à `main/` pour la
traçabilité, mais les considérer obsolètes depuis le 2026-10-18 et ne plus
utiliser ce dossier.

**Conséquences** : les règles d'AGENTS.md et les documents
(README, GIT_STRATEGY.md, OBJECTIF.md, BASE_LLAMAFILE.md,
VENDOR_STRATEGY.md, copilot-instructions.md) seront nettoyés dans
le Temps 2 (tâche séparée). Aucun code Python n'est affecté
(0 occurrence de main/ dans le code).

## [2026-10-21] Séparation du build développeur et du run utilisateur

*Supplantée partiellement par [2026-10-22] Distribution Phase 3 — voir décision du 2026-10-22.*

**Contexte** : `install.bat` construisait le runtime avec `zipalign` sur
l'ordinateur utilisateur. Ce binaire peut être bloqué par les politiques
antivirus d'entreprise.

**Décision(s)** :

1. Le développeur construit le runtime avec `setup_lacitadelle.py` et publie
   le `.llamafile` préconstruit dans une release GitHub.
2. Le bootstrap utilisateur télécharge le runtime préconstruit dans `dist/`
   et le GGUF dans `dev/tools/vendor/llamafile/`. Il ne télécharge pas
   `zipalign` ni le runtime thin ; ces assets restent disponibles pour le
   build développeur.
3. `install.bat` exécute uniquement le bootstrap puis `lancer.bat`.
4. La vérification SHA-256 reste obligatoire. L'URL et le checksum TODO
   doivent être remplacés après publication de la release v0.1.0.

**Conséquences** : l'ordinateur utilisateur n'exécute plus `zipalign` et
n'effectue aucune compilation. Le bootstrap ne pourra fonctionner qu'une
fois l'URL et le checksum réels renseignés. Le `.llamafile` reste soumis aux
règles antivirus locales.

## [2026-10-21] Objectif v1 révisé : produit external assumé

*Supplantée partiellement par [2026-10-22] Distribution Phase 3 — voir décision du 2026-10-22.*

**Contexte** : le rapport de vérification documentaire a relevé que
`OBJECTIF.md` décrivait un fichier unique avec modèle embarqué, sans Python ni
réseau, alors que le parcours livré distribue le runtime et le GGUF séparément
et utilise un proxy Python avec une interface web.

**Décision(s)** : le produit v1 est le mode external actuel.
`OBJECTIF.md` décrit le runtime préconstruit, le GGUF séparé, le proxy Python,
le webchat, Python requis et le téléchargement au premier lancement.

**Conséquences** : la vision initiale « fichier unique sans Python ni réseau »
est remplacée par « installation Python et réseau au premier lancement, puis
runtime external utilisé localement ».

## [2026-10-21] Sessions avec expiration serveur (Max-Age 24h)

**Contexte** : `security.md` exige `Max-Age=86400` et une expiration serveur,
mais le code V3.0 ne les implémentait pas.

**Décision(s)** : ajouter `Max-Age=86400` et une échéance `SESSION_EXPIRY`
par token dans `login_server.py`. Invalider une session expirée lors de toute
requête qui présente son cookie.

**Conséquences** : les sessions expirent après 24 heures côté navigateur et
côté proxy; l'expiration ne dépend plus du cookie seul.

## [2026-10-21] Routes admin reportées en V3.1

**Contexte** : `AUTH_CONTRACT.md` décrit les routes d'administration, mais
`login_server.py` ne les implémente pas.

**Décision(s)** : V3.0 comprend register, login, change-password et logout.
Les routes `/admin` et de gestion des comptes sont reportées en V3.1, avec
HTTPS, CSRF et rate limiting.

**Conséquences** : `AUTH_CONTRACT.md` et `security.md` distinguent les routes
d'authentification V3.0 des fonctions d'administration V3.1. V3.0 est livrée
sans interface web d'administration.

## [2026-10-22] Distribution Phase 3 : archive autonome sans Git

> **Supplantée par la Phase 5 et la Phase 7** : archive finale au nom neutre et documentation racine bilingue.

**Contexte** : les phases 1 et 2 ont remplacé le runtime regroupé par un
runtime llamafile-thin et un GGUF téléchargés séparément. La distribution
finale doit être utilisable sans clone Git.

**Décision(s)** :

1. L'utilisateur reçoit `lacitadelle-v2.zip`, l'extrait, lance `install.bat`,
   puis `lancer.bat`; Git n'est pas requis.
2. `bootstrap.py` télécharge llamafile-thin dans `dist/` et le GGUF dans
   `dev/tools/vendor/llamafile/`, avec vérification SHA-256.
3. `zipalign` et `setup_lacitadelle.py` ne font pas partie du parcours
   utilisateur.
4. La release GitHub v0.1.0 contenant l'ancien runtime regroupé est obsolète;
   sa dépréciation est une action manuelle du décideur.

**Conséquences** : Python et une connexion Internet sont requis à la première
installation. L'archive ne contient ni Git, ni runtime, ni modèle GGUF.

## [2026-10-22] Phase 5 : décisions implicites actées

**Contexte** : l'audit du 2026-10-22 a identifié cinq décisions prises
oralement entre les Phases 1 et 4 sans entrée formelle dans `decisions.md`.

**Décision(s)** :

1. Suppression définitive de `dist/archives/lacitadelle.exe` (environ 1,3 Go),
   artefact obsolète d'une génération précédente. Il n'est pas restauré.
2. `setup_lacitadelle.py` est supprimé en Phase 5 ; cet outil développeur
   était hors parcours utilisateur et son code est mort depuis la Phase 1.
3. Le fichier README est nommé `README.md`, conformément à la convention.
4. L'archive de distribution n'embarque pas `README.md` ; `LISEZMOI.txt` à
   la racine sert d'entrée utilisateur.
5. L'archive est renommée `lacitadelle-distribution.zip`, nom neutre sans
   numéro de version afin d'éviter la collision entre V3.1 authentification
   et V3.1 distribution.

**Conséquences** : les décisions implicites sont tracées. Les décisions #1,
#6, #9, #13 et #14 sont annotées comme partiellement supplantées sans
réécriture de leur corps historique.

## [2026-10-23] Trailer IA : Assisted-by (pas Co-authored-by)

**Contexte** : l'audit 7D a relevé d'abord 13, puis 14 commits avec le trailer
`Co-authored-by: Copilot`. Ce trailer est réservé aux co-auteurs humains et
peut porter des implications de paternité ou de DCO.

**Décision(s)** :

1. Les nouveaux commits réalisés avec assistance IA utilisent
   `Assisted-by: IA` et précisent l'outil (GitHub Copilot, Claude, etc.).
2. `Co-authored-by` reste réservé aux co-auteurs humains.
3. Les commits existants portant `Co-authored-by: Copilot` (14 sur 20 recensés)
   ne sont pas réécrits.
4. Pendant la transition, un trailer `Co-authored-by` ajouté automatiquement
   par un outil IA est toléré mais découragé; le corriger manuellement quand
   c'est possible.

**Conséquences** : l'attribution de l'assistance IA dans l'historique est plus
juste et la transition se fait progressivement, sans réécriture d'historique.

## [2026-10-23] Tests HTTP intermittents WinError 10053

**Contexte** : en Phase 7C, des échecs intermittents WinError 10053
(`connection reset`) ont été observés sur `test_change_password_ok` et
`test_post_message_no_auth`. Les deux tests passent en isolation; la troisième
exécution complète a réussi (73/73).

**Décision(s)** :

1. Les échecs intermittents sont une dette technique identifiée.
2. Leur traitement est reporté en Phase 8 dans un correctif dédié; ils ne
   bloquent pas la distribution actuelle.
3. Ne pas masquer les échecs par des retries automatiques sans investigation.

**Conséquences** : les tests restent fiables en isolation; la suite complète
peut présenter un échec intermittent à investiguer, sans que cela établisse
un défaut du code testé.

## [2026-10-23] Règles structurelles de suivi (AGENTS.md)

**Contexte** : les incidents de session (commit `f50691f` sans GO, ajout de
`backup/` sans décision et `JOURNALDESMODIFS.md` en retard de neuf commits)
ont révélé un défaut de méthode.

**Décision(s)** : les quatre règles suivantes sont actées dans `AGENTS.md` :

1. Une TODO de session est obligatoire au début et à la fin de chaque GO.
2. `JOURNALDESMODIFS.md` est maintenu à chaque commit structurant, dans le
   même commit.
3. `.gitignore` est proactif : tout artefact généré est ignoré dès sa
   première génération.
4. Aucune modification (fichier, commit, suppression ou renommage) n'est
   effectuée hors d'un GO validé.

**Conséquences** : la traçabilité est systématique et les prochains GO
respectent ces règles.

## [2026-10-23] Licence Apache 2.0

**Contexte** : le projet est distribué publiquement sous forme d'archive et
sur GitHub; une licence explicite est nécessaire.

**Décision(s)** : le projet est sous licence Apache 2.0, cohérente avec
llamafile (Mozilla AI) et Qwen3. La licence inclut une clause de brevet
explicite et est publiée dans `LICENSE` à la racine.

**Conséquences** : utilisateurs et contributeurs disposent d'un cadre
juridique clair, avec attribution requise et compatibilité avec l'écosystème
IA local.

## [2026-10-23] Documentation bilingue EN/FR

**Contexte** : le projet cible à la fois un public international sur GitHub et
un public francophone.

**Décision(s)** :

1. La documentation racine est bilingue : `README.md` et `CONTRIBUTING.md` en
   anglais, `README.fr.md` et `CONTRIBUTING.fr.md` en français.
2. Chaque fichier dispose d'un sélecteur de langue en tête.
3. Les liens de téléchargement pointent vers `releases/latest` afin de rester
   valides après un renommage de version.

**Conséquences** : la documentation est accessible aux publics anglophone et
francophone; le maintien des deux langues est accepté pour la taille du
projet.

## [2026-10-23] Barre de progression stdlib pur dans bootstrap.py

**Contexte** : `bootstrap.py` télécharge llamafile-thin (~42 Mo) et le GGUF
(~1,28 Go) silencieusement. Pour un utilisateur non averti, un téléchargement
long sans retour est anxiogène.

**Décision(s)** :

1. Ajouter une barre de progression ASCII en stdlib pur, sans `tqdm` ni `rich`.
2. Afficher le pourcentage et les tailles téléchargée/totale quand
   `Content-Length` est disponible; sinon afficher uniquement la taille
   téléchargée.
3. Rafraîchir la barre TTY avec `\r` et `flush=True`.
4. En non-TTY, ne pas utiliser `\r` et écrire une ligne de progression au plus
   toutes les cinq secondes.
5. Effacer la barre TTY avant de remonter une erreur de téléchargement.

**Conséquences** : retour de progression pour l'utilisateur final, tests
dédiés TTY et non-TTY, sans dépendance externe.

## [2026-10-23] Expérience Spec Kit : non adopté pour La Citadelle

**Contexte** : la Phase 7F-B a testé github/spec-kit en isolation complète
sur la même spec que la Phase 7F-A (barre de progression bootstrap.py).
Spec Kit a produit 10 artefacts (constitution, spec, plan, tasks, research,
data-model, quickstart, checklist, code, tests) mais avec un coût
d'installation élevé, un feedback VS Code trompeur (chat read-only alors
que les skills tournaient), et sans intégration native au projet.

**Décision(s)** :

1. Garder la méthode actuelle pour La Citadelle (Review/Simplify/Verif +
   décisions + journaux + TODO.md local + GO atomiques). Elle est validée,
   intégrée et mieux adaptée à un projet solo.
2. Ne pas installer Spec Kit dans le dépôt lacitadelle.
3. Réévaluer Spec Kit pour de futurs projets plus gros (3+ développeurs,
   features multi-semaines).
4. Retenir de Spec Kit trois idées utilisables sans l'outil :
   - Spec courte (user stories + acceptation) pour les features complexes.
   - Tâches ordonnées par user story.
   - Checklist de qualité avant implémentation.

**Conséquences** : la méthode actuelle reste la référence. Spec Kit est noté
comme piste future, pas comme dette. Aucune dépendance ajoutée au projet.

## [2026-10-23] Bug produit corrigé : corps POST non consommé avant contrôle d'auth

**Contexte** : la Phase 8 a reproduit `WinError 10053` sur les requêtes POST
refusées avant lecture de leur corps. `RequestHandler.do_POST` appliquait le
contrôle `must_change_password` avant que le corps soit consommé; la fermeture
de la connexion pouvait interrompre le client.

**Décision(s)** :

1. Lire le corps POST avant les contrôles d'authentification, avec une limite
   globale de 1 048 576 octets; rejeter un corps dépassant cette limite avec
   HTTP 413.
2. Réutiliser le corps mis en mémoire dans les handlers POST; leurs limites
   fonctionnelles existantes de 4 à 8 Kio restent en vigueur.
3. Ajouter un test de non-régression couvrant 100 POST restreints (403) et
   100 POST non authentifiés (401), avec lecture complète des réponses.
4. Valider 10/10 suites complètes (76 tests chacune), 5/5 suites HTTP, 5/5
   suites de progression et 200 requêtes de non-régression sans exception.

**Conséquences** : les réponses d'authentification restent 401/403 pour les
requêtes dans la limite, et les sessions `must_change_password` restent
bloquées sans abandon de connexion observé. La dette de tests intermittents
de la décision #20 est fermée.

## [2026-10-23] Espaces Markdown intentionnels acceptés (BACKLOG.md)

**Contexte** : lors du commit Phase 9C (`3642cde`), `git diff --cached
--check` a signalé quatre espaces de fin de ligne dans `BACKLOG.md` (lignes
17–18 et 49–50). Ces espaces sont des sauts de ligne Markdown intentionnels
(deux espaces en fin de ligne = `<br>`), pas des erreurs.

**Décision(s)** :

1. Les espaces Markdown intentionnels sont acceptés.
2. `git diff --cached --check` peut signaler des faux positifs sur les
   fichiers Markdown; ne pas corriger sans raison.
3. Le commit `3642cde` est laissé tel quel, sans commit correctif.

**Conséquences** : pas de bruit dans l'historique Git. Les fichiers Markdown
gardent leur mise en forme intentionnelle.

## [2026-10-23] CHANGELOG.md pointeur maintenu

**Contexte** : le projet n'utilise pas de `CHANGELOG.md` détaillé au sens du
versioning sémantique strict. Un agent ou un contributeur qui le cherche par
habitude pourrait croire qu'il n'existe pas.

**Décision(s)** :

1. Créer `CHANGELOG.md` à la racine comme pointeur.
2. Le faire pointer vers `JOURNALDEBORD.md`, `JOURNALDESMODIFS.md`,
   `ROADMAP.md`, `BACKLOG.md` et `.memory/decisions.md`.
3. Ne pas dupliquer le contenu des journaux.
4. Maintenir ce pointeur en cas de déplacement ou de renommage d'un fichier
   pointé.

**Conséquences** : le document fournit un point d'entrée vers l'historique
sans dupliquer son contenu.

## [2026-10-23] Règle 8 : CHANGELOG.md maintenu

**Contexte** : la décision #28 crée `CHANGELOG.md` comme pointeur. Une règle
est nécessaire pour en garantir la cohérence.

**Décision(s)** : acter la règle 8 dans `AGENTS.md` : `CHANGELOG.md` est un
pointeur maintenu; si un fichier pointé est déplacé ou renommé, mettre à jour
`CHANGELOG.md` dans le même commit.

**Conséquences** : la numérotation des règles structurelles passe de 7 à 8.
`CHANGELOG.md` reste cohérent avec les journaux, la Roadmap et le Backlog.

## [2026-10-23] Conception Mode B-1 : page de réglages

**Contexte** : `BACKLOG.md` définit Mode B-1 comme une page de réglages user
et admin avec logs et indicateurs. Les huit questions ouvertes ont été
présentées au décideur avant actage; la spécification a été validée en Phase
10A, sans changement de code.

**Décision(s)** :

1. Ajouter un `GET /settings` dans la sidebar, visible pour tout utilisateur
   authentifié, avec des sections conditionnelles selon le rôle.
2. Pour le user : réutiliser `/change-password`; stocker en SQLite par compte
   le thème sombre/clair et la taille de texte petite/normale/grande. Garder
   l'interface en français; exclure la pagination des sessions de B-1.
3. Pour l'admin : prévoir la gestion complète des comptes selon le contrat
   V3.1, les logs/indicateurs et un accès à B-2. B-1 n'implémente pas le
   changement de modèle.
4. Vérifier les droits côté serveur à chaque requête, revalider le rôle en
   base, renvoyer 401 pour une session absente et 403 à un user non-admin.
   Garder le proxy sur loopback jusqu'aux protections V3.1 avant écoute
   réseau.
5. Rafraîchir les logs par polling toutes les cinq secondes quand l'onglet
   est visible.
6. Capturer dans le proxy des événements structurés d'inférence, sans
   prompt, réponse générée ni secrets; filtrer par session pour un user et
   globalement pour un admin.
7. Mesurer la latence autour de l'appel modèle. Calculer tokens/s seulement
   depuis les compteurs d'usage effectivement retournés; sinon afficher
   « indisponible », sans estimation. Définir les sessions actives comme les
   tokens d'authentification non expirés en mémoire.
8. Persister les métadonnées dans une table SQLite liée au user/session, sans
   contenu de conversation et avec la durée de vie de la base locale.

**Conséquences** : Mode B-1 est spécifié et peut passer au statut « à
implémenter ». Les routes de réglages/logs et la persistance associée restent
à développer dans un GO séparé; aucun code n'est modifié en Phase 10A.

## [2026-10-24] Implémentation Phase 10B-1 : route /settings et préférences user

**Contexte** : la décision #30 spécifie le Mode B-1. La Phase 10B-1
implémente la première tranche : route `/settings`, template et préférences
user (thème et taille de texte) persistées en SQLite.

**Décision(s)** :

1. Ajouter une table `preferences` liée à `users` par `user_id`, avec
   contraintes `CHECK` pour `theme` et `font_size`.
2. Ajouter la migration idempotente `migrate_to_v4()`, appelée depuis
   `init_db()` et au démarrage du proxy après la migration V3.
3. Ajouter `GET /settings`, `GET /api/preferences` et
   `POST /settings/preferences`.
4. Ajouter `settings.html` et un lien dans la sidebar du chat.
5. Valider les valeurs de thème et de taille de texte; ne lire ou modifier
   que les préférences du compte authentifié.
6. Ajouter neuf tests dédiés à la route, aux préférences et à la migration.
7. Ne pas inclure la section admin/CRUD (10B-2/3), les logs (10B-4) ni les
   indicateurs (10B-5).

**Conséquences** : les utilisateurs peuvent personnaliser le thème et la
taille du texte. L'administration et les logs restent à implémenter dans
leurs tranches dédiées. Aucun autre code ni test existant n'est modifié.

## [2026-10-24] Correctif changement de mot de passe volontaire

**Contexte** : le test manuel de Phase 10B-1 a révélé que le lien « Changer
le mot de passe » depuis `/settings` menait à une page qui refusait le
changement. Le décideur a supprimé le contrôle `must_change_required(token)`
dans `handle_post_change_password`, qui bloquait le changement volontaire.

**Décision(s)** :

1. La suppression de ce contrôle dans le handler est conservée; celui-ci
   vérifie toujours l'ancien mot de passe.
2. Le middleware `check_must_change_gate` reste actif : les sessions
   `must_change_password=1` restent forcées vers `/change-password`.
3. Le template indique « Changer votre mot de passe » pour les deux modes.
4. Le contrat retenu pour un ancien mot de passe erroné ou manquant est
   `401 Unauthorized`, cohérent avec `test_change_password_old_wrong`.
5. Les tests couvrent le changement volontaire, l'ancien mot de passe
   erroné/manquant, l'accès depuis `/settings` et le mode obligatoire. Le
   test existant `test_change_password_old_wrong` reste inchangé; le test
   `test_change_password_not_required` est adapté au nouveau comportement.

**Conséquences** : un utilisateur normal peut changer son mot de passe après
validation de l'ancien. Le mode obligatoire reste actif et les erreurs
d'ancien mot de passe restent en `401`. Aucun autre changement de
`login_server.py` n'est fait en Phase 10B-1b.

## [2026-10-24] Implémentation Phase 10B-2 : admin read-only

**Contexte** : la décision #30 prévoit une section admin dans le Mode B-1.
La Phase 10B-2 implémente la première tranche : page `/admin` avec liste des
utilisateurs en lecture seule, contrôle d'accès serveur et lien conditionnel
dans la sidebar.

**Décision(s)** :

1. Ajouter la route `GET /admin` avec une page séparée.
2. Ajouter l'endpoint `GET /api/admin/users` avec une liste de champs
   explicitement autorisés, sans `password_hash`.
3. Ajouter `GET /api/me`, limité au nom d'utilisateur et au rôle, pour
   déterminer l'affichage du lien admin.
4. Vérifier le rôle `admin` et l'état actif en base à chaque requête protégée;
   rediriger une session absente pour la page, renvoyer `401` pour l'API et
   `403` à un utilisateur non-admin.
5. Ajouter `admin.html` en lecture seule, avec la liste et le résumé des
   comptes; afficher la contrainte d'un seul admin actif jusqu'à V3.2.
6. Afficher le lien Administration uniquement pour les admins dans les
   sidebars du chat et des réglages.
7. Ajouter neuf tests dédiés, notamment l'absence de fuite de
   `password_hash` et le maintien du gate `must_change_password`.
8. Reporter le CRUD admin à la Phase 10B-3; les logs et indicateurs restent
   en 10B-4/5.

**Conséquences** : les admins disposent d'une vue d'ensemble des comptes sans
capacité de modification. Le contrôle d'accès reste côté serveur; le CRUD,
les logs et les indicateurs ne sont pas inclus.

## [2026-10-24] Phase 10B-3 : découpage en 5 sous-lots

**Contexte** : Phase 10B-2 (admin read-only) est terminée. Phase 10B-3
(CRUD admin) est un chantier trop gros pour un seul GO (créer, supprimer,
promouvoir, désactiver, reset). Un découpage est nécessaire pour maîtriser
la complexité et les tests.

**Décision(s)** : Phase 10B-3 est découpée en 5 sous-lots, chacun avec son
propre GO, son commit et ses tests :

1. 10B-3a : créer un utilisateur (formulaire, validation, route POST).
2. 10B-3b : désactiver/réactiver un utilisateur.
3. 10B-3c : promouvoir/rétrograder, avec la contrainte d'un seul admin actif.
4. 10B-3d : supprimer un utilisateur, avec protections du dernier admin et
   contre l'autosuppression.
5. 10B-3e : reset du mot de passe par l'admin, avec changement forcé à la
   prochaine connexion.

**Conséquences** : chaque sous-lot est testé avant le suivant. Aucun sous-lot
ne peut commencer avant la validation du précédent. Le découpage est
documenté dans `BACKLOG.md`.

## [2026-10-24] Implémentation Phase 10B-3a : création d'utilisateur (admin)

**Contexte** : la décision #34 découpe la Phase 10B-3 en cinq sous-lots.
10B-3a implémente la création d'utilisateur par un admin.

**Décision(s)** :

1. Ajouter la route `POST /api/admin/users`, protégée par `require_admin`.
2. Générer côté serveur un mot de passe temporaire aléatoire de 16 caractères,
   avec un générateur cryptographiquement sûr.
3. Retourner le mot de passe temporaire une seule fois dans la réponse JSON de
   création; ne jamais le journaliser ni le rendre récupérable via l'API.
4. Forcer `must_change_password=1` à la création.
5. Créer uniquement des comptes `role='user'`; la promotion est réservée à
   10B-3c.
6. Valider le nom d'utilisateur : 3 à 30 caractères, lettres ASCII,
   chiffres et underscore, et unicité.
7. Tester la création, le doublon, les noms invalides, les autorisations,
   puis la connexion avec le mot de passe temporaire et le changement forcé.

**Conséquences** : un admin peut créer un compte user dont le mot de passe
doit être changé à la première connexion. La désactivation, la promotion,
la suppression et le reset restent reportés aux sous-lots 10B-3b/c/d/e.

## [2026-10-24] Correctif menu Administration conditionnel + règle 9

**Contexte** : le test manuel de Phase 10B-3a a révélé que le lien
« Administration » apparaît pour les comptes `user`. Une nouvelle règle de
traçabilité est également actée : toute décision doit être ajoutée à
`TODO.md` dès qu'elle est prise.

**Décision(s)** :

1. Le lien « Administration » reste caché par défaut et n'est révélé que
   lorsque `/api/me` confirme `role='admin'`; le CSS doit respecter l'attribut
   HTML `hidden`.
2. Ajouter la règle 9 à `AGENTS.md` : consigner immédiatement dans `TODO.md`
   toute nouvelle décision, architecture ou proposition actée.
3. Acter le nettoyage futur de la base locale : supprimer les comptes
   `phase6c-admin`, `admin` et `phase6c-chat`, puis créer `superadmin`. Cette
   opération destructive est réservée à un GO Phase 10-cleanup distinct,
   avec sauvegarde vérifiée et confirmation explicite.

**Conséquences** : les comptes `user` ne voient pas le lien d'administration.
Les nouvelles décisions et tâches sont tracées immédiatement dans le
`TODO.md` local. Le nettoyage de la base n'est pas exécuté dans ce GO.

## [2026-10-24] Nettoyage base locale et création d'un admin propre

**Contexte** : la base locale contenait trois comptes legacy :
`phase6c-admin` (mot de passe perdu), `admin` (`role='user'`) et
`phase6c-chat` (compte de test). Elle contenait aussi trois sessions,
20 messages et une préférence; aucune table `metrics` n'existait. Le
décideur a confirmé la suppression, après sauvegarde vérifiée.

**Décision(s)** :

1. Sauvegarder la base avant toute modification dans
   `citadelle_data/memory.db.backup-2026-10-24`.
2. Supprimer tous les comptes de la base locale avec `DELETE FROM users`,
   en activant les clés étrangères pour supprimer en cascade sessions,
   messages et préférences.
3. Créer `superadmin` via `create_admin.py`, avec rôle admin, compte actif,
   mot de passe temporaire affiché une seule fois et
   `must_change_password=1`.
4. Ne jamais consigner le mot de passe dans les journaux, décisions,
   `TODO.md` ou Git.
5. Laisser au décideur la validation manuelle de la connexion, du changement
   obligatoire de mot de passe, de l'accès `/admin` et de la création d'un
   user depuis l'interface.

**Conséquences** : la base active contient un seul compte admin et aucune
session, conversation ou préférence héritée. Le backup conserve l'ancien état
pour une restauration éventuelle. La validation manuelle reste à effectuer.

## [2026-10-24] Création admin manuelle et encodage UTF-8 Windows

**Contexte** : l'exécution précédente de `create_admin.py` avait créé
`superadmin`, puis échoué lors de l'affichage d'un avertissement Unicode
sous Windows cp1252. Le décideur a ensuite mené manuellement la création et
le test admin; la base contient maintenant `superadmin` et `didier`. Lors de
ce GO, l'inventaire différait de l'état attendu; la transaction de
suppression a été annulée sans écriture et le décideur a explicitement
ordonné de ne rien supprimer.

**Décision(s)** :

1. Sur Windows, configurer stdout et stderr en UTF-8 dans `create_admin.py`
   avant les sorties CLI, afin que l'avertissement n'échoue pas après
   l'insertion du compte.
2. Le décideur lance `create_admin.py` depuis son propre terminal pour voir
   et noter le mot de passe affiché une seule fois. L'IDE ne lance pas le
   script, ne génère pas et ne consigne aucun mot de passe.
3. En cas de divergence entre l'inventaire attendu et la base actuelle,
   annuler la suppression et demander instruction; aucun compte/donnée
   supplémentaire ne sera supprimé sans autorisation.
4. Conserver la base actuelle, avec `superadmin` admin actif et `didier`
   user actif; aucune suppression n'a été effectuée pendant ce GO.

**Conséquences** : la sortie CLI Windows utilise UTF-8; 105 tests passent.
La base a été vérifiée en lecture seule. Les mots de passe ne figurent dans
aucun document ni commit.

## [2026-10-24] Auto-création d'un admin au démarrage (Phase 10C)

**Contexte** : après une première installation ou un nettoyage de base, aucun
admin actif n'existe et l'utilisateur ne peut pas accéder à `/admin` pour
créer des comptes. Aujourd'hui, le premier admin doit être créé manuellement
avec `create_admin.py`, ce qui est peu ergonomique.

**Décision(s)** :

1. Au démarrage de `login_server.py`, dans `main()`, vérifier si la base
   active contient au moins un compte avec `role='admin'` et `is_active=1`.
2. S'il n'existe aucun admin actif, créer automatiquement `superadmin`
   (`role='admin'`, `is_active=1`, `must_change_password=1`) avec un mot de
   passe généré aléatoirement.
3. Afficher ce mot de passe une seule fois dans la console du proxy avec
   une consigne claire de le noter.
4. Si un admin actif existe, afficher un message informatif avec son username
   seulement, sans exposer de mot de passe.
5. Ne pas prendre en charge le cas où la base active est vide mais un
   `superadmin` existe uniquement dans un backup; le serveur ne consulte que
   la base active.

**Conséquences** : la première installation et un nettoyage complet peuvent
être suivis d'une connexion admin sans lancement manuel de
`create_admin.py`. Les installations ayant déjà un admin actif affichent
seulement un message informatif et ne créent pas de doublon. La gestion de
l'échec de création, l'écriture du mot de passe dans un fichier et une
désactivation éventuelle de l'auto-création restent à examiner en Review
pendant l'implémentation de Phase 10C.

## [2026-10-24] Implémentation Phase 10C : auto-création admin au démarrage

**Contexte** : la décision #39 acte l'auto-création d'un administrateur au
démarrage si aucun admin actif n'existe. La Phase 10C implémente cette
logique. Les décisions d'implémentation précisent les choix Q1/Q2/Q3.

**Décision(s)** :

1. Ajouter `ensure_admin_exists(db_path=None)` dans `citadelle_memory.py`;
   utiliser le hash scrypt et le générateur de mot de passe existants.
2. Appeler le helper au démarrage de `login_server.py`, dans `main()`,
   après les migrations. Créer `superadmin` avec
   `role='admin'`, `is_active=1` et `must_change_password=1` si aucun admin
   actif n'existe.
3. Afficher le mot de passe une seule fois sur la console proxy (Q1);
   ne pas créer de fichier de mot de passe.
4. Si un admin actif existe, afficher son username seulement. En cas
   d'échec de migration ou de création, afficher une erreur claire et
   l'action manuelle, ne pas retenter et laisser le serveur démarrer (Q2).
5. Ne prévoir aucune variable d'environnement pour désactiver la création
   (Q3).
6. Ajouter quatre tests sur création, doublon, admin inactif, affichage
   console et poursuite du démarrage en cas d'erreur.

**Conséquences** : une base sans admin actif reçoit un compte `superadmin`
et le décideur voit son mot de passe temporaire dans la console. Si un admin
actif existe, aucun compte n'est ajouté et seul son username est affiché.
La gestion d'un `superadmin` présent uniquement dans un backup reste hors
périmètre.

## [2026-10-24] Implémentation Phase 10B-3b : désactiver/réactiver

**Contexte** : la décision #34 découpe le CRUD admin en cinq sous-lots.
10B-3b ajoute la désactivation et la réactivation, après la création
d'utilisateur de 10B-3a.

**Décision(s)** :

1. Ajouter `POST /api/admin/users/{id}/deactivate` et
   `POST /api/admin/users/{id}/activate`, protégées par `require_admin`.
2. Refuser l'auto-désactivation et la désactivation du dernier admin actif.
3. À la désactivation, passer `is_active` à `0`, supprimer dans la même
   transaction les lignes `sessions` de l'utilisateur (et donc ses messages
   liés par cascade), puis révoquer tous ses jetons d'authentification en
   mémoire du proxy.
4. À la réactivation, remettre `is_active` à `1`; les anciennes sessions
   supprimées ne sont pas restaurées et l'utilisateur doit se reconnecter.
5. L'interface demande une confirmation simple avant chaque action; les
   protections sont aussi appliquées côté serveur.
6. Vérifier que `is_active=0` empêche le login et ajouter six tests couvrant
   désactivation, protection du dernier admin, auto-désactivation,
   réactivation, login bloqué et contrôle d'accès.

**Conséquences** : les utilisateurs désactivés ne peuvent plus se connecter
et leurs sessions de proxy sont invalidées; leur historique conversationnel
est supprimé en cascade. Aucun rôle n'est modifié. Promotion, rétrogradation,
suppression de compte et reset de mot de passe restent réservés aux lots
10B-3c/d/e.

## [2026-10-24] Correctif 10B-3b-bis : suppression explicite des messages

**Contexte** : le test manuel a observé des sessions et messages encore
présents après désactivation. Le diagnostic a confirmé que le handler
contenait déjà `DELETE FROM sessions`, un commit dans la transaction et une
connexion avec `PRAGMA foreign_keys=ON`; le schéma déclare aussi
`ON DELETE CASCADE` de `messages` vers `sessions`. L'inventaire courant
montre les utilisateurs actifs et les lignes concernées, mais ne permet pas
de déterminer si elles ont été recréées après réactivation ou si le test a
utilisé une ancienne instance du proxy.

**Décision(s)** :

1. Supprimer explicitement les `messages` des sessions du user avant de
   supprimer ses lignes `sessions`, puis passer `is_active=0`; les trois
   opérations restent dans la même transaction.
2. Enrichir le test pour vérifier les compteurs avant/après, puis réactiver
   le user, le reconnecter et confirmer que sa liste de sessions est vide.
   Le test désactive les clés étrangères sur la connexion d'essai pour
   vérifier que la suppression des messages ne dépend pas de la cascade.
3. Ne pas modifier les autres comportements de désactivation/réactivation.

**Conséquences** : la suppression des messages est garantie explicitement,
même si la cascade SQLite ne s'applique pas. Les sessions et leur historique
ne sont pas restaurés à la réactivation; l'utilisateur repart avec une
liste vide.


## [2026-10-24] Implémentation Phase 10B-3c : promouvoir/rétrograder

**Contexte** : la décision #34 limite le CRUD admin à un admin actif jusqu'à
V3.2. La règle initiale Q1 (refuser la promotion dès qu'un admin existe)
rendait la promotion impossible avec `require_admin` et l'interdiction de
rétrograder le dernier admin. Le décideur a clarifié Q1 en choisissant un
transfert atomique de l'admin appelant vers la cible.

**Décision(s)** :

1. Ajouter `POST /api/admin/users/{id}/promote` et
   `POST /api/admin/users/{id}/demote`, toutes deux protégées par
   `require_admin`.
2. Promouvoir un user actif transfère atomiquement le rôle admin de
   l'appelant à la cible. À tout instant après commit, il reste exactement
   un admin actif; l'admin appelant devient `user`.
3. Refuser la promotion d'un utilisateur désactivé ou déjà admin.
4. Refuser l'auto-rétrogradation et la rétrogradation du dernier admin actif.
5. À la rétrogradation, supprimer dans la transaction les messages et
   sessions conversationnelles du compte, puis passer son rôle à `user`;
   révoquer aussi ses jetons d'authentification en mémoire. Cela s'applique
   également à l'admin appelant rétrogradé lors du transfert.
6. Ajouter des confirmations UI décrivant le transfert et la suppression
   des conversations; ne pas afficher le bouton de rétrogradation sur son
   propre compte.
7. Ajouter six tests couvrant transfert, cibles invalides, rétrogradation,
   dernier admin, auto-rétrogradation et accès non-admin.

**Conséquences** : un admin peut promouvoir un user actif en lui transférant
son propre rôle dans une seule transaction. Le précédent admin devient user,
est déconnecté et perd ses conversations stockées. Aucune promotion multiple,
suppression de compte ou reset n'est ajouté; les lots 10B-3d/e restent séparés.

## [2026-10-24] Implémentation Phase 10B-3d : suppression d'un utilisateur

**Contexte** : la décision #34 découpe le CRUD admin en cinq sous-lots.
10B-3d implémente la suppression physique d'un utilisateur par un admin.

**Décision(s)** :

1. Ajouter `POST /api/admin/users/{id}/delete`, protégé par `require_admin`.
2. Supprimer physiquement la ligne `users` dans une transaction; `PRAGMA
   foreign_keys=ON` et les clés `ON DELETE CASCADE` suppriment sessions,
   messages et préférences liées. La table `metrics` n'existe pas dans le
   schéma actuel.
3. Refuser l'auto-suppression et la suppression du dernier admin actif.
4. Révoquer en mémoire les jetons de l'utilisateur supprimé après le commit.
5. Exiger une double confirmation UI : confirmation puis saisie exacte du
   username. Indiquer que l'action est irréversible et ne pas créer de backup.
6. Tester suppression et cascade, dernier admin, auto-suppression, non-admin
   et utilisateur absent.

**Conséquences** : un admin peut supprimer un autre user; ses données
persistées et sessions d'authentification sont supprimées sans possibilité
de restauration par l'application. La suppression du dernier admin actif et
l'auto-suppression restent interdites. Le reset de mot de passe (10B-3e)
reste à implémenter.

## [2026-10-24] Implémentation Phase 10B-3e : reset de mot de passe admin

**Contexte** : la décision #34 découpe le CRUD admin en cinq sous-lots.
10B-3e implémente le reset de mot de passe d'un user par un admin, dernier
sous-lot du bloc admin.

**Décision(s)** :

1. Ajouter `POST /api/admin/users/{id}/reset-password`, protégé par
   `require_admin`.
2. Générer un mot de passe temporaire aléatoire de 16 caractères, le hasher
   avec scrypt, définir `must_change_password=1` et le retourner une seule
   fois à l'admin dans la réponse.
3. Ne pas logger ni stocker le mot de passe temporaire et ne pas notifier
   l'utilisateur (pas d'email ni de log).
4. Afficher le mot de passe une seule fois dans l'interface avec un bouton
   Copier et une confirmation simple avant le reset. Autoriser le reset de
   son propre mot de passe.
5. Révoquer les sessions d'authentification existantes de la cible pour que
   le prochain login utilise le mot de passe temporaire et impose le
   changement. Conserver ses conversations.
6. Tester reset, hash, `must_change_password`, login restreint, non-admin et
   utilisateur absent.

**Conséquences** : l'admin peut réinitialiser le mot de passe d'un user; la
cible doit le changer à sa prochaine connexion. Le mot de passe temporaire
n'est pas conservé côté serveur ni dans un fichier. Le bloc admin est complet
après validation du redémarrage de `lancer.bat` et du test manuel.

## [2026-10-25] Modal de confirmation admin (Phase 10B-3g)

**Contexte** : la validation E2E 10B-3f a révélé que `prompt()` n'est pas
supporté par le navigateur intégré. La confirmation par saisie du username
ne pouvait donc pas être testée dans cet environnement.

**Décision(s)** :

1. Remplacer `prompt()` par un élément HTML `<dialog>` stylé, avec saisie du
   username, boutons Confirmer/Annuler et message d'erreur accessible si la
   saisie ne correspond pas.
2. Conserver la première confirmation de suppression et ne lancer la requête
   de suppression qu'après correspondance exacte du username.
3. Réutiliser le même helper modal pour la confirmation simple du reset de
   mot de passe; masquer le champ de saisie lorsqu'il n'est pas requis.
4. S'appuyer sur le comportement modal natif de `<dialog>` pour le focus,
   l'isolation du contenu arrière et l'annulation par Échap.
5. Mettre à jour l'assertion de test devenue obsolète; les 131 tests
   automatisés restent verts. Revalider les scénarios 10B-3d et 10B-3e en
   E2E.

**Conséquences** : la double confirmation de suppression fonctionne dans le
navigateur intégré. Les scénarios 10B-3d et 10B-3e sont validés; le bloc
CRUD admin est testé de bout en bout (6/6).

## [2026-10-25] Implémentation Phase 10B-4a : métriques d'inférence backend

**Contexte** : la décision #30 prévoit la capture côté proxy de métadonnées
d'inférence sans prompt ni réponse. La Phase 10B-4a livre la persistance et
l'instrumentation backend; l'API et l'interface restent dans 10B-4b.

**Décision(s)** :

1. Ajouter `inference_metrics` avec `user_id`, `session_id`, `timestamp`,
   `duration_ms`, `status`, `prompt_tokens` et `completion_tokens`.
2. Ajouter la migration idempotente `migrate_to_v5()`, appelée depuis
   `init_db()` et au démarrage du proxy.
3. Ajouter `record_inference(...)` qui ne persiste que ces métadonnées.
4. Instrumenter `call_llamafile()` avec la durée monotone, les statuts
   `ok`/`error`/`timeout` et les compteurs d'usage disponibles.
5. Garder l'enregistrement best-effort : une erreur de métrique ne casse pas
   l'appel d'inférence et son diagnostic ne contient aucun contenu.
6. Appliquer `ON DELETE CASCADE` à l'utilisateur et `ON DELETE SET NULL` à
   la session. Aucun prompt, réponse générée ou secret n'est enregistré.
7. Couvrir capture, isolation par user, cascade utilisateur, session NULL et
   absence de colonnes de contenu par quatre tests dédiés.

**Conséquences** : les métadonnées d'inférence sont conservées localement et
liées au compte, sans contenu de conversation. La route et l'onglet Logs
restent à implémenter en 10B-4b.

## [2026-10-25] Implémentation Phase 10B-4b : route et onglet Logs

**Contexte** : la décision #30 prévoit la consultation des événements
d'inférence sans exposer le contenu des conversations. La Phase 10B-4a a
fourni la table `inference_metrics`; la Phase 10B-4b ajoute l'API et les
interfaces de consultation admin/user.

**Décision(s)** :

1. Ajouter `GET /api/logs/tail?lines=50`, accessible uniquement avec une
   session authentifiée et un compte actif.
2. Relire le rôle courant en base à chaque requête. Un admin voit tous les
   logs; un user ne voit que les métriques rattachées à son `user_id`.
3. Borner `lines` entre 1 et 500; valeur absente ou invalide = 50. Trier par
   horodatage puis identifiant décroissant.
4. Retourner uniquement id, timestamp, username, session_title, duration_ms,
   status et compteurs de tokens. Ne retourner aucun prompt, réponse ou secret.
5. Ajouter un onglet Logs sur `/admin` et une section « Mes logs » sur
   `/settings` pour les users; rendre les lignes avec `textContent`.
6. Rafraîchir toutes les cinq secondes seulement lorsque le document est
   visible; arrêter le polling si l'onglet Logs admin n'est plus sélectionné.
7. Tester l'authentification, le filtrage par rôle, les limites, l'absence de
   contenu sensible et les tableaux dans les deux pages.

**Conséquences** : les admins disposent d'une vue globale et les users d'une
vue limitée à leurs métriques. Le polling ne s'exécute pas en arrière-plan.
La Phase 10B-4b est terminée; la suite prévue est 10B-5 (indicateurs agrégés).

## [2026-10-25] Implémentation Phase 10B-5 : indicateurs agrégés et clôture Mode B-1

**Contexte** : la décision #30 prévoit des indicateurs agrégés fondés sur
les métadonnées d'inférence, sans estimer les compteurs absents ni lire les
conversations. Les Phases 10B-1 à 10B-4b sont terminées; 10B-5 clôt le Mode
B-1.

**Décision(s)** :

1. Ajouter `GET /api/indicators?window=24h|7d|30d`, authentifié, avec
   filtrage serveur : les admins voient tous les comptes, les users leurs
   propres métriques.
2. Utiliser 24 h par défaut; une fenêtre invalide revient à 24 h.
3. Calculer le débit comme `SUM(completion_tokens) / (SUM(duration_ms) / 1000)`
   sur les inférences réussies avec tokens disponibles et durée positive.
   Renvoyer `null` si aucune durée/tokens exploitables; ne pas estimer.
4. Calculer la latence moyenne et le temps moyen/requête sur toutes les
   inférences de la fenêtre; calculer le p95 selon nearest-rank et le taux
   d'erreur comme ratio `status != 'ok' / total`.
5. Compter les tokens de session d'authentification présents en mémoire et
   non expirés; limiter le compte user à son propre `user_id`.
6. Afficher les sept indicateurs en cartes sur `/admin` et en tableau sur
   `/settings`, avec choix de fenêtre et polling à cinq secondes seulement
   lorsque le document est visible.
7. Couvrir l'authentification, l'agrégation globale, le filtrage user, les
   fenêtres, les sessions actives, l'absence de données et l'absence de
   champs sensibles par cinq tests dédiés.

**Conséquences** : les admins voient les indicateurs globaux et les users
uniquement ceux de leur compte. Le Mode B-1 est entièrement implémenté;
10B-5 clôt cette tranche et le Mode B-2 reste distinct.

## [2026-10-25] Conception Mode B-2 : changement de modèle

**Contexte** : le Mode B-1 est clôturé. Le Mode B-2 permettra à un admin
actif de changer le GGUF chargé par llamafile. Un seul admin actif existe
jusqu'à V3.2; une configuration invalide peut donc rendre le service
indisponible pour tous. `lancer.bat` passe actuellement le chemin du modèle
directement à llamafile, tandis que `dev/tools/llamafile_config.json` décrit
les assets d'installation. Aucune décision dédiée au changement de modèle
n'existait.

**Décision(s)** :

1. Intégrer le bouton « Changer de modèle » à la section admin de
   `/settings`, dans le périmètre du Mode B-1; réserver la route
   `POST /api/admin/model` aux admins actifs selon le contrat V3.1.
2. Stocker la configuration runtime dans une table SQLite `settings`
   (Q1-b), cohérente avec la base locale existante.
3. Exiger un rollback automatique double (Q2-d) : tester le chargement avant
   application et revenir immédiatement à la configuration précédente en
   cas d'échec; garder aussi un mécanisme de retour automatique à l'ancien
   modèle au prochain démarrage si le nouveau ne démarre pas.
4. Maintenir une whitelist curée et documentée de 5 à 10 modèles, avec test
   de chargement à la soumission; un GGUF hors liste peut être essayé après
   avertissement, avec le même test préalable (Q3-c).
5. Stocker le modèle actif dans `settings`, clé `current_model_path` (Q4-a).
6. Conserver l'ancien modèle pour permettre le rollback; ne pas le supprimer
   automatiquement après un changement réussi (Q5-b).
7. Afficher clairement tout échec et
   conserver un diagnostic de rollback non sensible.
8. Découper l'implémentation en sous-lots séparés durant la Phase 11. Aucun
   code n'est modifié dans cette conception.

**Conséquences** : le Mode B-2 est spécifié pour un GO d'implémentation
dédié. Le modèle Qwen3 actuel reste le modèle par défaut jusqu'à
l'implémentation et la validation du nouveau flux.

## [2026-10-25] Implémentation Phase 11a : table settings + helpers

**Contexte** : la décision #50 (conception Mode B-2) retient une table
SQLite `settings` pour conserver `current_model_path` et
`previous_model_path`. La Phase 11a fournit la migration et les helpers de
persistance sans route ni interface.

**Décision(s)** :

1. Créer `settings` avec `key TEXT PRIMARY KEY`, `value TEXT NOT NULL` et
   `updated_at TEXT NOT NULL`.
2. Ajouter `migrate_to_v6()` idempotente avec `CREATE TABLE IF NOT EXISTS`.
3. Ajouter `get_setting(key, default=None, db_path=None)` et
   `set_setting(key, value, db_path=None)`; `set_setting` met à jour la
   valeur et l'horodatage par upsert.
4. Appeler `migrate_to_v6()` depuis `init_db()` et au démarrage du proxy,
   après `migrate_to_v5()`.
5. Tester l'idempotence, l'application depuis `init_db`, la valeur par
   défaut, get/set et l'upsert. Ne modifier aucune route ou interface.

**Conséquences** : le schéma local peut stocker les paramètres runtime après
migration V6. Les helpers sont disponibles pour la route du sous-lot 11b;
la base réelle recevra la table au prochain redémarrage de `lancer.bat`.

## [2026-10-25] Implémentation Phase 11b : route POST /api/admin/model

**Contexte** : la décision #50 prévoit un changement de modèle administrateur
stocké dans `settings`; la Phase 11a a ajouté la migration et les helpers.
La Phase 11b ajoute uniquement la route de validation/enregistrement, sans
charger le modèle ni redémarrer llamafile.

**Décision(s)** :

1. Ajouter `POST /api/admin/model`, protégé par `require_admin`, avec un
   body JSON contenant `model_path`.
2. Rejeter les chemins manquants/invalides; résoudre le chemin absolu et
   exiger un fichier régulier d'extension `.gguf` et de taille supérieure
   à zéro.
3. Écrire le chemin résolu dans `settings.current_model_path` via
   `set_setting`.
4. Retourner les informations du chemin et sa taille. Indiquer clairement
   que le chargement attend le test et le redémarrage prévus en 11d.
5. Ne pas tester le chargement, redémarrer llamafile, modifier l'UI ou
   effectuer la validation whitelist/hash (prévue en 11e).
6. Couvrir autorisation, chemin valide, chemin absent, extension invalide et
   fichier vide par cinq tests.

**Conséquences** : un admin actif peut enregistrer un chemin GGUF existant.
Le runtime actif n'est pas modifié par cette route; le test de chargement et
le redémarrage restent en 11d.

## [2026-10-25] Correctif lancer.bat : attente active et log stderr du proxy

**Contexte** : une exécution de `lancer.bat` avait laissé le runtime sur 8080
sans proxy visible sur 8081; le proxy lancé manuellement répondait. Une
mesure contrôlée a ensuite observé llamafile prêt en 3,192 s et le proxy
manuel prêt en 0,539 s : le délai fixe de 20 s n'a pas été démontré
insuffisant. La cause intermittente initiale n'a pas été reproduite.

**Décision(s)** :

1. Remplacer le délai fixe par un sondage actif de
   `http://127.0.0.1:8080/v1/models`, avec une limite de 120 secondes et une
   erreur explicite si llamafile n'est pas prêt.
2. Lancer le proxy dans une commande dédiée, consigner stderr seulement dans
   `dist/proxy.log` et sonder `/login` jusqu'à 60 secondes; afficher le log
   et retourner une erreur en cas d'échec.
3. Laisser stdout dans la console du proxy, car l'auto-création initiale d'un
   admin peut afficher un mot de passe à usage unique.
4. Vérifier par trois lancements réels consécutifs que `/v1/models` et
   `/login` répondent HTTP 200.

**Conséquences** : le launcher attend la disponibilité effective des deux
services au lieu de dépendre uniquement d'un délai fixe. Les erreurs du
proxy sont conservées sans consigner son stdout ni le mot de passe
one-time. Le diagnostic n'a pas établi une cause unique, mais le correctif
rend l'échec visible et le démarrage contrôlable.

## [2026-10-27] UI section « Changer de modèle » (Phase 11c)

**Contexte** : la décision #52 a livré `POST /api/admin/model` pour enregistrer
un chemin GGUF. La page `/settings` détermine déjà le rôle via `/api/me`, mais
aucune API ne retourne le chemin configuré pour l'afficher dans l'interface.

**Décision(s)** :

1. Ajouter une section « Changer de modèle » dans `settings.html`, masquée
   initialement et affichée uniquement lorsque `/api/me` indique le rôle admin.
2. Ajouter un formulaire de chemin GGUF qui appelle le `POST /api/admin/model`
   existant avec un body JSON; ne pas dupliquer la validation côté navigateur.
3. Ajouter `GET /api/settings/model`, protégé par `require_admin()`, pour lire
   `current_model_path` et afficher le chemin configuré.
4. Afficher un statut accessible indiquant que l'enregistrement ne change pas
   le modèle chargé; le test de chargement et l'application restent en 11d.
5. Garder `require_admin()` comme frontière d'autorisation; le masquage UI
   n'est pas une protection serveur.
6. Ajouter trois tests HTTP pour le contrat de la section, l'accès admin au
   GET du chemin configuré et le maintien du contrôle d'accès du POST existant.

**Conséquences** : un admin peut enregistrer et consulter le chemin GGUF depuis
`/settings`. Le runtime ne charge pas ce modèle avant le test et le
redémarrage prévus en 11d; aucun nouveau POST n'est ajouté.

## [2026-10-27] Page admin dédiée au changement de modèle (extension 11c)

**Contexte** : après livraison de la section 11c dans `/settings` (#54), le
décideur a demandé une page dédiée `/admin/model` en complément, sans retirer
ni remplacer l'interface existante.

**Décision(s)** :

1. Ajouter une page statique servie par `GET /admin/model`, protégée par
   `require_admin()`, et la rendre accessible depuis l'interface admin.
2. Ajouter `POST /admin/model` pour le formulaire URL-encoded; après succès,
   rediriger vers la page avec confirmation; après erreur, y rediriger avec un
   message explicite.
3. Réutiliser la validation GGUF et l'écriture settings via le helper partagé
   avec `POST /api/admin/model`; garder inchangé le contrat JSON 11b.
4. Afficher `current_model_path` via `GET /api/settings/model`; ne pas charger
   le modèle et ne pas effectuer de rollback dans ce lot.
5. Ajouter cinq tests HTTP pour la protection, la consultation du chemin, la
   soumission valide et les erreurs de fichier/extension.

**Conséquences** : l'admin peut accéder à la configuration du modèle depuis
`/settings` ou la page dédiée `/admin/model`. Le chargement et le rollback
restent réservés à 11d.

## [2026-10-28] Consolidation 11c : retrait de la page /admin/model dédiée

**Contexte** : par confusion entre 11c v1 (page `/admin/model`, commits
`cedd1e5` et `2864b3c`) et 11c v2 (section `/settings`, commits `a79d6f3` et
`4cb2926`), les deux interfaces ont été livrées. Les changements v1
chevauchaient des fichiers v2, rendant un revert Git direct risqué; une
correction manuelle est retenue.

**Décision(s)** :

1. Retirer la page dédiée `/admin/model` de 11c v1 par un nouveau commit de
   correction, sans réécrire l'historique et sans `git revert`.
2. Conserver intacte 11c v2 : section de changement de modèle dans `/settings`
   et `GET /api/settings/model`.
3. Garder `/settings` comme source unique de l'interface de changement de
   modèle; toute évolution 11d/11e/11f porte sur cette section.

**Conséquences** : le code de la page dédiée est retiré; les commits v1 restent
dans l'historique, mais leur fonctionnalité est annulée par le commit de
correction. Une seule interface est maintenue.

## [2026-10-28] Chargement réel de modèle et rollback manuel (Phase 11d)

**Contexte** : 11b enregistre `current_model_path` en base, mais le lanceur
utilise encore un chemin GGUF codé en dur. La capture 11d-PRE a confirmé que
`/v1/models` retourne dans `data[0].id` le chemin passé à `-m`, sans digest
permettant d'identifier le contenu binaire.

**Décision(s)** :

1. Au démarrage, `lancer.bat` lit `dist/.current_model`; si le fichier est
   absent ou vide, il utilise le GGUF Qwen3 par défaut.
2. `POST /api/admin/model` conserve sa validation 11b, enregistre l'ancien
   `current_model_path` dans `previous_model_path` lorsqu'il existe, puis
   met à jour le miroir `dist/.current_model`.
3. Après la sonde de disponibilité existante, `model_health.check_model_loaded()`
   vérifie `/v1/models` et compare `data[0].id` au chemin attendu, après
   normalisation avec comparaison du basename en dernier recours.
4. Si le serveur ne répond pas ou si l'identité ne correspond pas,
   `lancer.bat` restaure manuellement `previous_model_path` dans SQLite et
   `dist/.current_model`, puis demande à l'utilisateur de relancer le batch.
   Aucun redémarrage ni reload assisté n'est effectué.
5. `/settings` indique qu'il faut fermer la fenêtre puis relancer
   `lancer.bat` pour appliquer le chemin enregistré.
6. Le matching par `id` confirme le chemin/nom rapporté, pas l'intégrité du
   fichier : un GGUF remplacé à chemin identique n'est pas détecté, le digest
   étant vide. Le fallback par basename ne distingue pas deux GGUF homonymes
   situés dans des dossiers différents.
7. Ajouter sept tests : quatre pour le health check et trois pour la
   persistance du miroir et du chemin précédent.

**Conséquences** : au démarrage, le runtime utilise le chemin configuré et
vérifie l'identifiant annoncé par `/v1/models`. En cas d'échec, la
configuration revient à l'ancien chemin, mais l'utilisateur doit fermer le
processus et relancer `lancer.bat`. Reload assisté et rollback automatique
restent hors périmètre (11d-bis).

## [2026-10-28] Validation du chemin modèle avant llamafile (11d-ter)

**Contexte** : `lancer.bat` lisait `dist/.current_model` sans vérifier que le
fichier GGUF existe. Avec un chemin invalide, llamafile démarrait avant tout
rollback.

**Décision(s)** :

1. Avant `start llamafile.exe`, vérifier que le chemin configuré existe.
2. S'il est invalide, appeler immédiatement `model_health.py --rollback` et
   relire `dist/.current_model`.
3. Si le rollback échoue, ne fournit pas de chemin ou restaure un chemin
   absent, utiliser le GGUF Qwen3 par défaut.
4. Si le modèle par défaut n'existe pas, afficher une erreur claire et quitter
   avant de démarrer llamafile.

**Conséquences** : un chemin modèle invalide ne lance plus llamafile; le
rollback ou le fallback sont validés avant le démarrage.

## [2026-10-28] Tests isolés du miroir de modèle (11d-quater)

**Contexte** : `pytest` laissait `dist/.current_model` pointer vers un GGUF
temporaire Wondershare. Les tests patchaient `login_server.CURRENT_MODEL_FILE`
mais pas `model_health.CURRENT_MODEL_FILE`, et ne restauraient pas toujours
le miroir réel.

**Décision(s)** :

1. Patcher `login_server.CURRENT_MODEL_FILE` et
   `model_health.CURRENT_MODEL_FILE` dans les tests admin concernés.
2. Sauvegarder puis restaurer systématiquement `dist/.current_model` par
   fixture autouse dans les modules `test_admin_model.py` et
   `test_model_health.py`.
3. Ajouter un test de non-régression qui détecte un chemin temporaire dans le
   miroir après l'exécution des tests précédents.

**Conséquences** : les tests préservent le miroir présent avant leur exécution
et détectent sa pollution par un chemin temporaire.

## [2026-10-28] Whitelist modèles autorisés (Phase 11e)

**Contexte** : `POST /api/admin/model` acceptait tout chemin GGUF valide.
Une liste d'autorisation configurable est nécessaire pour limiter les
modèles sélectionnables aux fichiers approuvés par l'admin.

**Décision(s)** :

1. Stocker `allowed_models` dans `settings` sous forme de tableau JSON de
   chemins absolus; en l'absence de valeur, la liste est vide.
2. Dans `POST /api/admin/model`, conserver la validation GGUF existante et
   vérifier ensuite que le chemin normalisé figure dans la whitelist.
3. Une whitelist vide refuse tout modèle; l'admin doit ajouter explicitement
   au moins un chemin.
4. Ajouter `GET /api/settings/allowed_models`, réservé aux admins, pour lire
   la liste.
5. Ajouter `POST /api/settings/allowed_models`, réservé aux admins, pour
   valider, ajouter ou retirer des chemins GGUF.
6. Dans `/settings`, afficher aux admins la liste avec commandes d'ajout et
   de retrait et un statut accessible.
7. Ajouter six tests couvrant whitelist vide, acceptation, refus, priorité de
   la validation GGUF, accès GET et validation/persistance du POST.

**Conséquences** : seuls les chemins explicitement autorisés peuvent être
sélectionnés; une whitelist vide est fail-closed. Cette V1 ne fournit pas de
catalogue de modèles ni de validation par empreinte.

## [2026-10-28] Réordonner UI /settings : whitelist avant changement (11e-bis)

**Contexte** : l'ordre actuel plaçait « Changer de modèle » avant « Modèles
autorisés », alors que le parcours logique consiste à configurer la whitelist
avant de choisir le modèle actif.

**Décision(s)** :

1. Déplacer la section « Modèles autorisés » avant « Changer de modèle » dans
   `settings.html`.
2. Ne modifier aucun comportement, identifiant HTML, script ou endpoint.

**Conséquences** : l'ordre de la page suit le parcours utilisateur attendu,
sans changement fonctionnel.

## [2026-10-28] Filet sécurité whitelist au démarrage + E2E (Phase 11f)

**Contexte** : 11d-ter vérifiait que le GGUF existait avant llamafile, mais
pas qu'il était autorisé. Une modification manuelle de `dist/.current_model`
pouvait donc sélectionner un modèle hors whitelist.

**Décision(s)** :

1. Ajouter `model_health.check_whitelist(path, db_path=None)`, qui retourne
   `False` si la whitelist est absente, vide ou invalide.
2. Dans `lancer.bat`, vérifier le modèle après le contrôle d'existence et
   avant llamafile. Si le chemin n'est pas autorisé, tenter le rollback,
   vérifier à nouveau le chemin restauré, puis utiliser le défaut seulement
   s'il existe et figure dans la whitelist; sinon arrêter.
3. Ajouter un E2E qui couvre le changement admin, la persistance SQLite et le
   miroir fichier, ainsi que le refus d'un GGUF valide hors whitelist.
4. Journaliser les changements et rollbacks avec le préfixe `[security]`;
   rediriger les diagnostics du lancement et les rollbacks vers
   `dist/proxy.log`.
5. Ajouter cinq tests : trois pour `check_whitelist` et deux pour le workflow
   E2E.

**Conséquences** : llamafile ne démarre pas avec un modèle absent de la
whitelist, même si `dist/.current_model` est modifié manuellement. La Phase 11
est terminée; 176 tests passent.

## [2026-10-29] Phase 11-POLISH : dette documentaire et CORS

**Contexte** : la Phase 11 a laissé des compteurs et un doublon de journal
obsolètes, des erreurs GGUF/whitelist ambiguës, aucune procédure de reset
admin, et le runtime llamafile conservait CORS ouvert à toutes les origines.

**Décision(s)** :

1. Aligner `AGENTS.md` sur 63 décisions, 176 tests et la Phase 11 complète;
   retirer le doublon 11c de `JOURNALDEBORD.md`.
2. Distinguer clairement les erreurs de validation GGUF des refus de
   whitelist dans `POST /api/admin/model`.
3. Documenter le reset local d'un compte admin dans `dev/docs/RUNBOOK.md`;
   créer le script temporaire dans `%TEMP%`, jamais dans le dépôt.
4. Configurer le runtime avec l'option supportée `--cors-origins` et limiter
   les origines à `http://localhost:8081` et `http://127.0.0.1:8081`.
5. Garder l'upload GGUF hors de ce lot; il fera l'objet de 11-POLISH-BIS.

**Conséquences** : les documents reflètent l'état livré, les messages
d'erreur identifient la cause, le reset admin est reproductible sans
artefact dans le dépôt et CORS n'accepte plus l'origine générique `*`.

## [2026-10-29] CORS llamafile : retour à `*` (11-POLISH-BIS)

**Contexte** : le flag `--cors-origins` accepte plusieurs origines, mais le
runtime renvoie leur liste combinée dans `Access-Control-Allow-Origin`.
Les navigateurs rejettent cette valeur, qui doit être une origine unique.
Le frontend appelle `login_server.py` par des URL relatives et ne contacte
pas llamafile directement.

**Décision(s)** :

1. Retirer `--cors-origins` de `lancer.bat` et conserver le comportement CORS
   par défaut du runtime (`*`).
2. Consigner que le flag multi-origines fourni ne produit pas un en-tête
   `Access-Control-Allow-Origin` valide pour les navigateurs.
3. Pour restreindre CORS lors d'une mise en production réseau, utiliser un
   reverse proxy ou un firewall; le CORS de llamafile reste permissif en
   local car le navigateur passe par le proxy Python.

**Conséquences** : CORS navigateur redevient fonctionnel en local. La
restriction CORS en production reste une dette de déploiement.

## [2026-10-29] Phase 11-FINAL-DETTES — CORS et dettes résiduelles

**Contexte** : le proxy HTTP mono-thread servait déjà le chat, mais llamafile
gardait CORS à `*`; le guide utilisateur ne décrivait pas les rôles et limites.
Le test manuel 10C attend une base jetable, Playwright n'est pas installé et
les requêtes concurrentes ne sont pas prises en charge.

**Décision(s)** :

1. Restreindre le CORS de llamafile à l'origine unique
   `http://localhost:8081`. Exposer aussi via `login_server.py` des routes
   authentifiées `GET /api/llamafile/v1/models` et
   `POST /api/llamafile/v1/chat/completions`; ne pas ajouter d'en-tête CORS au
   proxy.
2. Compléter les guides `README.md` et `README.fr.md` sur les rôles, la
   gestion des modèles, le dépannage, la sécurité et les limites.
3. Vérifier 100 logins séquentiels sous 10 secondes; les tests concurrents
   sont reportés car `HTTPServer` traite les requêtes une par une.
4. Reporter Playwright à 11-POLISH-BIS, la dépendance n'étant pas installée.
5. Documenter le test manuel 10C dans `RUNBOOK.md`; ne pas l'exécuter tant
   qu'une base jetable n'est pas prête.
6. Tracer la concurrence serveur comme dette P2, à traiter après production
   dans un GO dédié couvrant `ThreadingHTTPServer`, SQLite WAL, sessions
   thread-safe et tests de charge.

**Conséquences** : CORS des navigateurs limité à l'origine locale autorisée;
le proxy reste mono-thread. La suite compte 181 tests; 100 logins séquentiels
ont pris 6,9 secondes sur la machine testée. Le nombre d'utilisateurs
simultanés est inconnu. Playwright et le test manuel 10C restent reportés; les
dettes P3 d'upload GGUF et de port 9931 ne sont pas traitées.

## [2026-10-29] Mise à jour release GitHub (Phase RELEASE-UPDATE)

**Contexte** : l'asset `lacitadelle-distribution.zip` de `v3-distribution`,
daté du 2026-10-23 et de 89 955 octets, précédait la Phase 11 et ne contenait
pas les README utilisateur.

**Décision(s)** :

1. Régénérer l'archive à partir des 81 fichiers suivis de `e3a1082`, avec les
   exclusions demandées. Le GGUF n'étant pas dans l'ancien asset, ne pas
   l'ajouter; conserver `LISEZMOI.txt`.
2. Remplacer l'asset de la release existante `v3-distribution`; ne pas créer
   de nouvelle release.
3. Vérifier les fichiers requis et exclus, l'intégrité ZIP, la taille et le
   SHA-256 de l'asset publié.

**Conséquences** : l'asset publié contient 82 entrées (81 fichiers suivis et
`LISEZMOI.txt`), pèse 219 243 octets et correspond au SHA-256
`3d28af6596b8f040f5403f447db92c9fe4591ae75d7d87c9c9b45f1a8e55ce78`.
Aucun script ni fichier de code n'a été modifié; aucun commit n'est créé pour
cette opération externe.

## [2026-10-30] Préparation mise en production (Phase MEP)

**Contexte** : La Citadelle compte 181 tests et 66 décisions. Le proxy et
llamafile sont encore locaux, sans reverse proxy HTTPS, sauvegarde organisée
ni monitoring configuré. Le contrat V3.0 précise toutefois que `Secure`,
CSRF et rate limiting ne sont pas actifs; la dette P2 de concurrence reste
également ouverte.

**Décision(s)** :

1. Préparer Caddy comme reverse proxy public HTTPS vers `127.0.0.1:8081`;
   garder llamafile sur `127.0.0.1:8080` et n'ouvrir au public que TCP 80/443.
2. Versionner à la racine un Caddyfile modèle avec domaine à remplacer,
   en-têtes de sécurité et journaux JSON rotatifs.
3. Documenter une sauvegarde SQLite quotidienne par `VACUUM INTO`, le
   marqueur `dist/.current_model`, une rétention de sept jours et un test de
   restauration mensuel.
4. Documenter les journaux, les contrôles d'uptime et les seuils d'alerte.
5. Ne pas configurer DNS, ouvrir le pare-feu, installer Caddy ni démarrer de
   service dans ce GO; le déploiement reste manuel par le décideur.
6. Ne pas exposer publiquement le V3.0 avant un GO distinct qui implémente et
   valide le cookie `Secure`, CSRF et rate limiting. La capacité concurrente
   reste non certifiée.

**Conséquences** : configuration et procédures préparées, sans production
déployée. Un domaine réel, un compte de service et un emplacement de
sauvegarde restent à choisir. Les contrôles applicatifs V3.1 sont bloquants
avant exposition publique. La capacité mono-thread doit être acceptée
explicitement pour la charge initiale ou faire l'objet d'un GO CONCURRENCE,
conformément à la décision #65.

## [2026-10-30] Sécurité V3.1 : cookie Secure, CSRF et rate limiting

**Contexte** : la préparation MEP a confirmé trois protections manquantes
avant toute exposition publique : attribut `Secure` du cookie de session,
protection CSRF des POST authentifiés et limitation du débit.

**Décision(s)** :

1. Ajouter `Secure` aux cookies de session et de suppression lorsque la
   requête arrive en HTTPS (TLS direct ou `X-Forwarded-Proto: https` depuis
   le proxy loopback), sans l'imposer au développement HTTP local; conserver
   `HttpOnly` et `SameSite=Strict`.
2. Générer un jeton CSRF par session, le rendre disponible dans les pages et
   vérifier les POST authentifiés; login et inscription restent exemptés car
   aucune session authentifiée n'existe encore.
3. Limiter en mémoire par IP : après 5 échecs de login en 5 minutes, bloquer
   les tentatives pendant 15 minutes; limiter les POST d'inférence chat à
   30/minute et les API admin ainsi que la configuration admin du modèle à
   10/minute. Retourner 429 et `Retry-After`; ne pas limiter l'inscription.
4. Nettoyer les états expirés périodiquement; les limites mémoire sont
   réinitialisées au redémarrage et ne constituent pas une protection DDoS.
5. Ajouter cinq tests dédiés couvrant cookies HTTPS, CSRF absent/valide et
   rate limiting login/chat-admin, sans modifier les cas ni assertions des
   181 tests préexistants.

**Conséquences** : les contrôles applicatifs V3.1 sont implémentés et les
186 tests passent. Aucun déploiement n'est effectué par cette décision :
DNS, Caddy, pare-feu, sauvegarde et monitoring doivent être validés
manuellement; la capacité mono-thread demeure non certifiée.

## [2026-10-30] MEP-BIS : validation locale de la préparation production

**Contexte** : après les décisions #67 et #68, la documentation MEP et les
protections V3.1 doivent être vérifiées avant que le décideur n'effectue
manuellement un éventuel déploiement.

**Décision(s)** :

1. Actualiser les compteurs d'AGENTS.md à 68 décisions et 186 tests; les neuf
   règles structurelles restent inchangées.
2. Valider le runtime local : `lancer.bat` répond sur 8080/8081 dans une
   console Windows réelle; le login HTTP renvoie un cookie sans `Secure`,
   une requête authentifiée sans CSRF reçoit 403, une requête avec le jeton
   reçoit 200, et six échecs de login donnent cinq 401 puis un 429.
3. Vérifier la checklist dans RUNBOOK-PROD.md et la cohérence V3.1 dans
   ARCHITECTURE-PROD.md; aucun DNS, Caddy, pare-feu ni service public n'est
   configuré par ce GO.
4. Les réponses 429 figurent dans les logs d'accès `[proxy]`; le serveur
   n'émet pas d'événement dédié `[security] rate limit`. Ne pas prétendre
   qu'un tel événement a été vérifié.
5. Garder le déploiement réel manuel et soumettre les ports 80/443 déjà
   occupés sur l'hôte local à vérification par le décideur; leur écoute ne
   prouve pas l'état du pare-feu externe.

**Conséquences** : les protections répondent aux tests HTTP locaux et la
préparation documentaire est cohérente. Le test d'authentification avec
CSRF a été réalisé sur un serveur isolé avec une base temporaire; aucun
compte ni mot de passe de la base réelle n'a été utilisé. La journalisation
spécifique des limites n'est pas présente; les requêtes 429 restent visibles
dans les logs d'accès. Aucun déploiement réel ni audit exhaustif de sécurité
n'est affirmé; la checklist Décideur reste à exécuter sur l'hôte cible.

## [2026-10-30] Première installation hors réseau — cycle whitelist/modèle

**Contexte** : le diagnostic Phase 12 a confirmé qu'un premier démarrage
sans `current_model_path` échouait avant l'initialisation de SQLite :
`lancer.bat` contrôlait une whitelist vide avant le lancement du proxy.
Le rollback automatique était aussi appelé sans vérifier qu'un modèle
précédent était enregistré.

**Décision(s)** :

1. Ajouter la migration idempotente V7 qui crée `settings` si nécessaire et
   peuple `allowed_models` avec le seul GGUF intégré si aucun modèle courant
   ni whitelist non vide n'existe, après vérification de son SHA-256
   `16da7ba1721b1620fa843e0978badd3d93756274fd209a01874b37e29750e207`.
   Ne pas inscrire un fichier absent ou dont le hash diffère.
2. Dans `lancer.bat`, initialiser la whitelist avant le démarrage du runtime.
   Sans modèle courant configuré et existant, démarrer le défaut intégré
   vérifié; avec un modèle courant existant, conserver le contrôle whitelist.
3. Introduire `NO_PREVIOUS_MODEL`; le rollback automatique refuse l'absence
   de précédent et journalise `[security] rollback refusé : aucun modèle
   antérieur valide`. Le helper appelé explicitement conserve son repli
   historique vers le défaut afin de préserver les appels manuels existants.
4. Ajouter huit tests dédiés sans modifier les 186 tests préexistants.
5. Ne pas déployer. Le démarrage hors réseau suppose que runtime et GGUF sont
   déjà présents; `install.bat` télécharge encore les assets si absents.

**Conséquences** : 194 tests passent. Le premier lancement local peut initialiser
la whitelist à partir du GGUF intégré vérifié; les erreurs d'intégrité
bloquent le démarrage sans créer d'autorisation fantôme. La validation sur
VM vierge hors réseau reste à effectuer par le Décideur.

## [2026-10-31] Portage cross-platform : Windows + Linux + macOS

**Contexte** : La Citadelle V3 était distribuée avec des wrappers Windows.
Le Décideur souhaite aussi l'exécuter sur Linux et macOS. La release
mozilla-ai/llamafile 0.10.6 publie un seul asset thin universel
(`llamafile-0.10.6-thin`, SHA-256
`756bf97febae557084e8ced9bde7a1cb0c7f6ce778530d582afa219406237a50`);
aucune URL distincte par OS n'est publiée.

**Décision(s)** :

1. Détecter l'OS dans `install.py`, `bootstrap.py` et `lancer.py`, et refuser
   explicitement les systèmes non pris en charge.
2. Télécharger et vérifier l'unique runtime thin universel, puis le publier
   dans `dist/` sous `llamafile.exe` (Windows), `llamafile-linux` (Linux) ou
   `llamafile-macos` (macOS); ajouter les droits d'exécution sur Unix.
3. Conserver la séparation runtime/GGUF et la distribution ZIP source-only
   de la décision #66; ne jamais embarquer de binaires.
4. Fournir des wrappers natifs `install.bat`/`lancer.bat`,
   `install.sh`/`lancer.sh` et `install.command`/`lancer.command`.
5. Utiliser `pathlib` pour les chemins du lanceur et de l'installateur, et
   réutiliser le bootstrap pour le téléchargement et la vérification SHA-256.
6. Ajouter huit tests multiplateformes et adapter les tests couplés au script
   Windows retiré; conserver les 194 tests de comportement.
7. Adapter la documentation utilisateur, le runbook, les contrats et les
   notes de release. La validation manuelle sur Linux et macOS reste requise
   avant diffusion.

**Conséquences** : l'installation et le lancement prennent en charge Windows,
Linux et macOS avec le même asset upstream vérifié. Le portage initial a
ajouté huit tests; voir l'amendement ci-dessous pour les correctifs Linux.
La validation manuelle restante et la publication de l'archive sont à la
charge du Décideur.

### Amendement 2026-10-31

Le test réel sur Linux a révélé trois défauts dans le portage initial :

- Les wrappers `.sh` et `.command` pouvaient arriver avec des fins de ligne
  CRLF; `.gitattributes` impose LF et le générateur normalise leur contenu.
- L'exécution directe du binaire APE llamafile échouait avec `Exec format
  error`; `lancer.py` passe désormais la commande par `sh -c` avec
  `shlex.join`.
- L'ordre des arguments llamafile est corrigé : `-m <GGUF>` précède
  `--server`.

Trois tests T8/T9/T10 couvrent les fins de ligne ZIP, le lancement Unix et le
lancement direct Windows. La suite compte désormais 205 tests. Le test Linux
réel est validé; les validations manuelles Windows et macOS restent requises.

## [2026-10-31] Persona Nexxus et sécurité des fichiers

**Contexte** : le proxy n'avait pas de persona système défini ni de contexte
dynamique cohérent par requête. La V1 doit donner une identité explicite à
l'assistant et préparer une politique de sécurité pour une éventuelle lecture
de fichiers, sans implémenter cette capacité.

**Décision(s)** :

1. Définir le persona Nexxus dans `dev/tools/prompts/system.txt` et conserver
   son historique dans `dev/tools/prompts/CHANGELOG.md`.
2. À chaque requête de chat, injecter le nom du modèle actif, la date et
   l'heure, le nom du compte authentifié et l'identifiant de session.
   Utiliser le GGUF intégré si aucun modèle n'est configuré; si le fichier de
   prompt manque, utiliser un repli minimal.
3. Le prompt adopte le vouvoiement par défaut et s'aligne sur le tutoiement
   uniquement si l'utilisateur le demande explicitement; il ne promet pas
   d'outils qui ne sont pas activés.
4. Préparer `dev/tools/security_files.py` avec trois niveaux : public
   (accès autorisé), sensible (admin uniquement et journalisé), critique
   (refus même pour admin). Classer selon l'extension et les signatures de
   contenu prises en charge; traiter les fichiers inconnus ou illisibles
   comme sensibles.
5. Ne pas implémenter d'outil ou de route de lecture de fichiers dans cette
   V1. Avant une ouverture réelle, un GO futur devra définir le confinement
   des chemins, la protection des liens symboliques et les courses entre
   vérification et lecture.
6. Ajouter dix tests dédiés et maintenir la suite à 215 tests; adapter
   l'assertion d'intégration du prompt pour vérifier le nouveau contenu.

**Conséquences** : Nexxus reçoit un contexte par session et une identité
distincte du modèle sous-jacent. La classification de fichiers est une
politique préparatoire uniquement; aucun contenu de fichier n'est exposé au
modèle. La validation manuelle du persona reste à effectuer par le Décideur.

## [2026-11-05] Fix macOS : lancement llamafile via exec et session isolée

**Contexte** : sur macOS, le chat répondait au premier message puis échouait
au suivant avec « modèle indisponible ». Le test réel sur iMac Intel a révélé
que llamafile mourait après le premier échange; le lancement Windows restait
fonctionnel avec sa console dédiée.

**Cause racine** : le shell lancé par `sh -c` pouvait se terminer après le fork
interne de llamafile. Le superviseur interprétait la fin du shell comme l'arrêt
du runtime; le nettoyage arrêtait ensuite les services. Le terminal pouvait
également transmettre SIGHUP au runtime.

**Décision(s)** :

1. Sur Linux/macOS, lancer `sh -c "exec …"` avec les arguments échappés par
   `shlex.join`, afin que le shell soit remplacé par llamafile.
2. Ajouter `start_new_session=True` à l'appel Unix pour isoler llamafile du
   groupe de processus du terminal.
3. Conserver le lancement direct Windows avec `creationflags` inchangé.
4. Ajouter trois tests pour `exec`, la session isolée et l'appel direct
   Windows; conserver les 218 tests de référence.
5. Documenter le piège dans RUNBOOK-PROD.md et AGENTS.md; attendre une nouvelle
   validation manuelle macOS par le Décideur avant diffusion.

**Conséquences** : le processus llamafile Unix remplace le shell et survit aux
signaux du terminal; le scénario « réponse au premier message seulement » est
couvert unitairement. La validation réelle macOS reste requise. La suite compte
221 tests.


### Amendement 2026-10-31 (tests manuels)

Les tests manuels du persona ont révélé trois dérives mineures corrigées :

1. La flagornerie (« Je suis ravi de vous aider ») est explicitement interdite.
2. Les recommandations professionnelles sont limitées aux demandes
   explicites d'avis médical, juridique ou financier; elles ne s'appliquent pas
   aux questions philosophiques générales.
3. Le prompt décrit l'API llamafile locale pour reconnaître les commandes qui
   interrogent le moteur sans confondre celui-ci avec l'identité de Nexxus.

Le CHANGELOG des prompts documente V1.1. Trois assertions dédiées couvrent ces
points; la suite compte désormais 218 tests. Aucun outil de lecture de fichiers
n'est activé.

## [2026-11-05] Packaging autonome Windows via PyInstaller

**Contexte** : le parcours source-only exige Python installé pour lancer le
proxy. Le Décideur souhaite fournir un exécutable Windows one-file qui démarre
sans Python système, tout en conservant le téléchargement séparé des assets
et l'archive source-only existante.

**Décision(s)** :

1. Utiliser PyInstaller one-file avec console pour produire
   `dist/release/LaCitadelle.exe`; le build est natif à l'OS et n'embarque ni
   runtime llamafile ni GGUF.
2. Au premier lancement gelé, télécharger et vérifier runtime et GGUF via le
   bootstrap existant. Les exécutions depuis le dépôt conservent leurs chemins
   actuels.
3. En mode gelé, placer les assets dans `%APPDATA%\LaCitadelle\assets\`, la
   base dans `%APPDATA%\LaCitadelle\citadelle_data\` et les logs dans le
   dossier utilisateur `%APPDATA%\LaCitadelle\`.
4. Charger les ressources en lecture seule depuis le bundle PyInstaller et
   relancer le proxy avec le même EXE en mode interne.
5. Isoler les temporaires de build dans un dossier dédié; ne jamais supprimer
   `dist/` au complet.
6. Documenter l'avertissement SmartScreen : le build n'est pas signé, le
   contournement n'est acceptable qu'après téléchargement officiel et
   vérification du SHA-256.
7. Ajouter cinq tests de chemins sans modifier les 221 tests préexistants;
   documenter le build et valider sa génération locale.

**Conséquences** : le build local `LaCitadelle.exe` fonctionne sans Python
installé et stocke données et téléchargements dans le profil utilisateur.
L'EXE reste un artefact gitignoré; aucune release ou signature n'est créée.
Une validation manuelle sur un poste Windows sans Python reste requise avant
toute diffusion.

## [2026-11-05] Runtime llamafile indépendant du proxy sous Windows
(Phase 15-PACKAGING-PYINSTALLER-BIS)

**Contexte** : le test du binaire PyInstaller a montré que le runtime devait
survivre à l'arrêt du proxy. Ses sorties devaient aussi rester consultables
sans partager le terminal du proxy.

**Décision(s)** :

1. Conserver `CREATE_NEW_CONSOLE` pour isoler llamafile sous Windows; ne pas le
   combiner avec `DETACHED_PROCESS`.
2. Rediriger stdout et stderr vers `llamafile.log` dans le dossier des assets
   (`dist/` en mode source, `%APPDATA%\LaCitadelle\assets\` en mode gelé).
3. Le `finally` du lanceur arrête le proxy, mais pas llamafile; l'utilisateur
   ferme la console du runtime après usage.
4. Ajouter deux tests couvrant la redirection des logs et la persistance du
   runtime; documenter l'arrêt manuel et le port 8080.

**Conséquences** : llamafile reste disponible après l'arrêt du proxy et son
journal est conservé. Le runtime doit être arrêté manuellement; sa validation
sur un poste Windows sans Python reste à effectuer.

## [2026-11-05] Fix terminal vide Windows/PyInstaller (Phase 15-TER)

**Contexte** : le terminal de llamafile s'ouvrait vide et le runtime crashait.
La combinaison de `CREATE_NEW_CONSOLE` et de la redirection stdout/stderr
provoquait le conflit.

**Décision(s)** :

1. Utiliser `CREATE_NEW_CONSOLE` sans rediriger stdout ni stderr; llamafile
   écrit directement dans sa console dédiée.
2. Retirer le paramètre `creationflags` de `start_llamafile()` et fixer le
   flag dans sa branche Windows.
3. Adapter les trois tests Windows concernés sans en supprimer, puis ajouter
   T16 pour vérifier la console dédiée sans redirection.
4. Documenter le comportement dans RUNBOOK-PROD.md et AGENTS.md.

**Conséquences** : llamafile démarre avec une console visible sous Windows
PyInstaller et reste actif après l'arrêt du proxy. La suite compte 229 tests;
la validation réelle par le Décideur reste nécessaire.

## [2026-11-06] Afficher le mot de passe admin dans l'EXE PyInstaller
(Phase 15-TER-V3)

**Contexte** : le proxy PyInstaller envoyait sa sortie standard dans un pipe
dont le thread de forwarding n'était pas adapté à l'EXE; le mot de passe admin
initial pouvait rester invisible.

**Décision(s)** :

1. En mode gelé (`sys.frozen`), lancer le proxy avec `stdout=None` afin que sa
   sortie soit visible dans la console de l'EXE; garder stderr dans `proxy.log`.
2. En mode développement, conserver `stdout=PIPE`, le thread de forwarding et
   `stderr=proxy.log`.
3. Ajouter T17 sans modifier les 229 tests existants; documenter le contraste
   des deux modes dans RUNBOOK-PROD.md et AGENTS.md.

**Conséquences** : le mot de passe admin initial devient visible sous
PyInstaller, tandis que le mode développement reste inchangé. La suite compte
230 tests; validation manuelle de l'EXE en attente.

## [2026-11-06] Diagnostic Nexxus — conclusions R4/R5 et persona V1.2

**Contexte** : recherche de la cause de réponses hors-persona observées
en usage réel avec Qwen3-1.7B puis avec DeepSeek-Coder-6.7B.

**Constats R4/R5 (2 sessions × 5 tours, prompt simplifié puis prompt
Nexxus complet)** :

1. Aucun radotage entre tours (répétition d'un tour précédent) n'a été
   observé dans les 10 échanges testés.
2. Le prompt système Nexxus améliore la persona sur les tours
   conversationnels testés (R1, R2, R5) par rapport à un prompt simplifié.
3. Sur les questions factuelles précises (ex : syntaxe Markdown), le
   modèle Qwen3-1.7B produit des erreurs et des formulations contraires
   au prompt (émojis, formules de clôture type "Bonne journée").
4. Les paramètres de génération (temperature, top_p, repeat_penalty,
   max_tokens, stop) sont acceptés par le runtime; leur effet n'a pas
   pu être isolé (5 paramètres modifiés simultanément, un seul
   échantillon par cas). Résultat non concluant.
5. Le champ `"model"` du payload `/v1/chat/completions` est cosmétique :
   le runtime llama.cpp sert le GGUF chargé par `lancer.py` via `-m`.
   Ne pas s'y fier pour diagnostiquer un changement de modèle.
6. DeepSeek-Coder-6.7B n'est pas adapté aux usages conversationnels
   attendus pour Nexxus. Il n'est pas établi qu'il soit la cause racine
   des observations initiales.

**Décision(s)** :

- Ajouter 3 règles au prompt : interdiction émojis sauf demande,
  interdiction formules de clôture, exigence d'aveu d'incertitude sur
  les questions techniques précises (persona V1.2).
- Ne pas modifier `login_server.py` dans ce cycle.
- MAX_CONTEXT_MESSAGES=15 reste en place; la stratégie de contexte est
  reportée à un GO dédié (16-CHAT-CONTEXT-STRATEGY).
- Qwen3-1.7B reste le modèle par défaut; ses limites factuelles sont
  acceptées produit. Utilisateurs avec GPU : montée en gamme possible
  (ex : Qwen3-4B-Thinking).

**Conséquences** : Phase 16-CHAT-MARKDOWN-V1 reste validée. Prochain
GO fonctionnel : 16-CHAT-STREAMING-V1 (priorité visible utilisateur)
ou 16-CHAT-CONTEXT-STRATEGY (profondeur), selon arbitrage Décideur.

## [2026-11-07] Streaming SSE thinking-aware (Phase 16-CHAT-STREAMING-V1)

**Contexte** : le runtime Qwen3 envoie des événements SSE qui peuvent
contenir à la fois `reasoning_content` et `content`; le chat attendait
jusqu'à la réponse complète avant de l'afficher.

**Constats** :

1. Les tests isolés R4/R5 n'ont observé aucun radotage entre tours.
2. Le test SSE runtime a reçu des événements `reasoning_content` et
   `content`; le relais et le frontend transmettent/affichent uniquement
   `content`.
3. Le backend émet `thinking`, les deltas, puis `done`; les cinq tests
   streaming vérifient le filtrage, l'accumulation, la persistance et la
   rétrocompatibilité. Le test visuel réel dans un navigateur reste ouvert.

**Décision(s)** :

1. Relayer SSE de llamafile comme `text/event-stream`; ignorer
   `delta.reasoning_content`.
2. Afficher « Nexxus réfléchit… », puis le texte progressif et le curseur;
   chaque rendu Markdown passe par DOMPurify.
3. À `[DONE]`, enregistrer une seule fois la réponse assistant complète dans
   SQLite, sans changement de schéma.
4. Préserver `stream=false` en JSON et le fallback bloc si le navigateur ne
   prend pas en charge le flux.
5. Garder `MAX_CONTEXT_MESSAGES=15`; reporter la stratégie de contexte à un
   GO distinct.

**Conséquences** : le streaming backend/frontend est implémenté et les
237 tests passent. L'affichage réel, le curseur et la neutralisation XSS
pendant un flux restent à vérifier manuellement par le Décideur.

## [2026-11-07] Persona V1.3 + limites Qwen3-1.7B confirmées

**Contexte** : tests manuels post-V1.3 rapportés par le Décideur pour
évaluer le prompt Nexxus et les limites factuelles de Qwen3-1.7B.

**Constats** :

1. Les règles positives sont suivies dans les cas testés : persona,
   refus médical et détection du risque XSS.
2. Certaines règles négatives sont partiellement ignorées : « N'hésitez
   pas » persiste et des articles de loi sont inventés.
3. Des erreurs juridiques graves ont été observées : articles inexistants,
   URL inventée (`onpc.fr`) et vocabulaire incorrect.
4. Le rendu factuel du Markdown a été correct dans le test de CV.

**Décision(s)** :

1. Conserver le prompt V1.3, bénéfique pour les modèles futurs et renforçant
   la sécurité XSS.
2. Accepter comme limite produit que Qwen3-1.7B ne soit pas adapté aux
   questions juridiques ou factuelles précises.
3. Prioriser l'évaluation de modèles 2–4B; Qwen3-1.7B reste le modèle par
   défaut jusqu'à une décision ultérieure.

**Conséquences** : les limites observées sont documentées sans attribuer au
prompt une fiabilité juridique. Les modèles alternatifs seront comparés sur
trois tests révélateurs avant tout changement de défaut.

## [2026-11-08] Changement de modèle par défaut : Qwen3-4B

**Contexte** : évaluation comparative Qwen3-1.7B vs Qwen3-4B sur questions révélatrices (persona, "N'hésitez pas", articles juridiques, Markdown).

**Constats** :
1. Qwen3-4B élimine le tic "N'hésitez pas" (règle V1.3 respectée).
2. Structure de réponse plus solide, pas d'URL inventée.
3. Limite persistante : cite des articles juridiques existants mais hors contexte. Acceptable pour brouillons, à valider par professionnel.

**Décision(s)** :
1. `DEFAULT_MODEL_FILENAME` passe à "Qwen3-4B-Q4_K_M.gguf" dans lancer.py.
2. Test `test_first_install_model.py` lit le défaut via `lancer.DEFAULT_MODEL_FILENAME` (auto-adaptatif).
3. Persona V1.4 (censure juridique) conserve la protection.

**Conséquences** : persona V1.4 active, streaming fonctionnel. Suite : validation manuelle streaming + persona par le Décideur.

## [2026-11-08] Persona V1.5 — Anti-affirmation juridique

**Contexte** : test manuel Qwen3-4B révèle que le modèle affirmait
"les articles cités sont corrects" sur des articles hors contexte
(Code civil art. 1218 = force majeure, pas résiliation).

**Décision(s)** :
1. Ajouter puce au prompt : ne JAMAIS affirmer qu'un article est correct
   ou applicable. Formuler principes généraux + recommander professionnel.
2. Test manuel confirme : pas d'affirmation fausse, recommandation pro
   présente, pas d'URL inventée.
3. Limite acceptée : Qwen3-4B cite encore des articles réels mais
   potentiellement hors contexte (1104, 1229). Niveau du 4B.

**Conséquences** : Nexxus n'est plus dangereux (ne se porte pas garant,
recommande un pro). Ne pas utiliser pour un conseil juridique définitif.
Phase persona clôturée à V1.5.

## [2026-11-09] Persona V1.6 — Avertissement factuel + limites LLM

**Contexte** : test révèle que Qwen3-4B hallucine sur les faits
post-2024 (lois, chiffres, institutions inventées). V1.6 ajoute
un avertissement final et interdit les détails précis.

**Constats** :
1. L'avertissement final fonctionne (ajouté en fin de réponse).
2. Le 4B ignore partiellement la règle "pas de détails précis" et
   continue d'inventer des lois (ex: "Loi santé mentale 2026").
3. Limite structurelle : tous les LLM locaux ont une date de coupure
   (~2024). Pas de "patch" possible.

**Décision(s)** :
1. Committer V1.6 (avertissement utile, ne fait pas de mal).
2. Accepter la limite : Nexxus ne peut pas répondre sur l'actualité
   post-2024. Hallucinations possibles sur ces sujets.
3. Ajouter un avertissement UI permanent dans le chat.
4. Ne pas implémenter RAG local ni accès web dans cette phase.

**Conséquences** : Nexxus est honnête sur ses limites (avertissement),
mais reste limité sur les faits récents. RAG local = GO futur possible.

## [2026-11-09] Context strategy — MAX_CONTEXT_TOKENS

**Contexte** : MAX_CONTEXT_MESSAGES=15 (impair) pouvait couper une
paire user/assistant. Remplacer par une stratégie par tokens.

**Décision(s)** :
1. MAX_CONTEXT_MESSAGES=15 remplacé par MAX_CONTEXT_TOKENS=8000.
2. Nouvelle fonction get_messages_for_user_within_token_budget
   (approx. 1 token = 4 caractères, stdlib).
3. Alignement : le premier message du contexte est toujours 'user'.
4. 4 tests dédiés (limite, ordre, récence, session vide).

**Conséquences** : conversations longues supportées jusqu'à ~8000
tokens. Limite runtime llamafile : 40k tokens. Marge suffisante.

## [2026-11-12] Signal PAIT-GGUF-100 sur Qwen3-4B

**Contexte** : lors de l'alignement du modèle par défaut sur
Qwen3-4B (commit à venir), Hugging Face signale `PAIT-GGUF-100`
sur le fichier Qwen3-4B-Q4_K_M.gguf.

**Constat** : selon Protect AI, ce signal signifie qu'un template
Jinja est présent et qu'aucun motif connu d'évasion ou d'exécution de
code n'a été détecté. C'est courant pour les modèles de chat. llama.cpp
utilise un moteur de templates C++ limité; ses mainteneurs avertissent
néanmoins que des bugs dans le traitement de templates non fiables
restent possibles. Ce n'est pas une garantie générale de sandbox.

**Décision(s)** :
1. Accepter le signal informatif pour ce modèle officiel Qwen.
2. Documenter la présence du template Jinja et la limite du renderer.
3. Aucune action corrective n'est requise pour le signal lui-même;
   conserver le runtime à jour et n'utiliser que des modèles de source fiable.

**Conséquences** : le GGUF reste distribué tel quel. Le template est
une surface d'attaque du renderer et n'est pas présenté comme isolé
par une sandbox garantie.

## [2026-11-12] Fix migration destructive (audit)

**Contexte** : audit révèle que migrate_to_v3 fait DROP TABLE si
password_hash manque, détruisant données sans backup. Une mise à
niveau peut entraîner une perte irréversible.

**Décision(s)** :
1. Avant tout DROP TABLE, vérifier si des données existent
   (messages, sessions, users via SELECT COUNT).
2. Si données : créer backup SQLite via VACUUM INTO
   (path.db.backup-YYYYMMDD-HHMMSS).
3. Gérer la collision de timestamp (suffixe -1, -2 en cas d'existence).
4. Logger le path du backup (via logging.info).

**Conséquences** : les données ne sont plus détruites silencieusement.
Backup permet restauration manuelle. Reste à faire : UI de confirmation
utilisateur et doc utilisateur.

## [2026-11-12] Fix proxy refuse démarrage si migration échoue (audit Must Fix 3)

**Contexte** : audit révèle que login_server.main() démarre HTTPServer
même si migrate_to_v3 échoue. Le port 8081 est ouvert alors que la
base peut être inutilisable.

**Décision(s)** :
1. Si migration ou init_db échoue, sys.exit(1) AVANT HTTPServer.
2. Test_auto_admin adapté pour vérifier SystemExit(1) et absence de serveur.
3. Log explicite sur stderr.

**Conséquences** : démarrage refuse si la base est inutilisable.
L'utilisateur voit une erreur claire au lieu d'un serveur bancal.

## [2026-11-12] Fix REPL contexte + doc modèle (audit Must Fix 4+5)

**Contexte** : audit révèle que client.py (REPL) utilise encore
MAX_CONTEXT_MESSAGES=15 (au lieu de MAX_CONTEXT_TOKENS=8000 du
webchat) et que plusieurs documents mentionnent encore Qwen3-1.7B
comme modèle courant (ARCHITECTURE.md, OBJECTIF.md, RUNBOOK-PROD.md).

**Décision(s)** :
1. client.py aligné sur MAX_CONTEXT_TOKENS=8000 via
   get_messages_for_user_within_token_budget + ensure_default_user.
2. Docs courantes mises à jour pour Qwen3-4B (ARCHITECTURE, OBJECTIF,
   RUNBOOK).
3. Mentions historiques préservées (BACKLOG Phase 11 marqué "ancien
   modèle", .memory/decisions.md non modifié).

**Conséquences** : webchat et REPL cohérents. Docs alignées.
Historique préservé.

## [2026-11-12] Fix payload model (audit Should Fix 3)

**Contexte** : login_server.py:1986 envoie "model": "qwen3-1.7b"
hardcodé. llama.cpp ignore le champ (sert le GGUF chargé), mais
c'est incohérent.

**Décision(s)** : remplacer par extract_model_name() (ou constante
alignée sur DEFAULT_MODEL_FILENAME). Le payload reflète le modèle
réel.

**Conséquences** : cohérence cosmétique.

## [2026-11-12] Audit ponytail-audit — 6 fix résolus

**Contexte** : audit complet du dépôt révèle 6 problèmes critiques
(2 Must Fix + 4 Should Fix). Les tests (242) ne détectaient pas
ces bugs, notamment la distribution cassée et la migration
destructive.

**Constats** :
1. Distribution Qwen3-4B cassée (manifest, model_health, tests).
2. Migration V3 destructive (DROP TABLE sans backup).
3. Proxy démarre après échec migration.
4. REPL incohérent avec webchat (MAX_CONTEXT_MESSAGES=15 vs 8000).
5. Docs obsolètes (Qwen3-1.7B).
6. Payload model hardcodé (Qwen3-1.7B).

**Décision(s)** : 6 fix appliqués en 6 commits (ac5b405, bc0c63f,
31737cb, f4f3e6e, b058d27, 50aeddc). Tests ajoutés :
test_model_consistency, test_migration_backup. Tests adaptés :
test_first_install_model, test_auto_admin, test_api_messages,
test_persona_nexxus.

**Conséquences** : La Citadelle passe de "installation cassée +
perte de données possible" à "distribuable sereinement avec 244
tests verts". Leçon : un audit avant release est indispensable —
les tests ne détectent pas tous les bugs.

## [2026-11-13] Clôture post-audit — La Citadelle stable

**Contexte** : test manuel complet par le Décideur après les 6 fix
de l'audit ponytail-audit.

**Résultats du test manuel** :
1. Modèle Qwen3-4B chargé (confirmé dans le chat).
2. Streaming SSE fonctionnel.
3. Markdown offline fonctionnel (200 OK sur vendor/marked.umd.js).
4. Persona V1.6 respectée : refus XSS, refus loi inventée, avertissements
   en tête et en pied pour le juridique, pas de "N'hésitez pas",
   pas d'émojis.
5. Backup migration (test formel 244 passed).
6. Proxy refuse démarrage si migration échoue (test formel).

**Limites acceptées** :
- Typo occasionnelle du 4B ("Résolubilité" au lieu de "Résiliation").
- Articles de loi cités peuvent être inexacts (avertissement systématique).

**Décision(s)** : La Citadelle est officiellement stable pour la
distribution. Aucun Must Fix restant.

**Conséquences** : prêt pour release. Dettes futures : RAG local,
web access optionnel.

## [2026-11-13] Création ETAT-PROJET.md

**Contexte** : après 8+ commits post-audit, un nouveau venu ne sait
pas où lire l'état actuel du projet.

**Décision(s)** :
1. Créer `dev/docs/ETAT-PROJET.md` : tableau de bord (métriques,
   ce qui marche, limites, dettes, où lire quoi).
2. Règle 13 : maintenir ETAT-PROJET.md à chaque release majeure.

**Conséquences** : point d'entrée unique pour les reprises de session.

## [2026-11-13] Fix Ruff B011 (assert False dans tests)

**Contexte** : Ruff détecte 3 issues B011 (assert False) dans les
tests `test_auth_hash.py:67` et `test_migration_v3.py:70,129`.
`assert False` est désactivé sous `python -O` et masque les tests
qui devraient échouer.

**Constat** : les 3 occurrences sont dans des tests (pas en prod).

**Décision(s)** : remplacer par `logger.warning` + `raise AssertionError`
dans un `else` (après le `try/except`). Pattern idiomatique pour
vérifier qu'une exception attendue est bien levée.

**Conséquences** : tests robustes sous `python -O`. Ruff B011 vide.
93 décisions.

## [2026-11-13] Test Qwen2.5-7B-Instruct (KO)

**Contexte** : test manuel de qwen2.5-7b-instruct-q4_k_m.gguf par
le Décideur. Objectif : vérifier si un modèle 7B est meilleur que
Qwen3-4B pour Nexxus.

**Résultats** :
1. Persona : 3.5/5 (faute "Je utilise")
2. XSS : 3/5 (violation V1.4 "N'hésitez pas")
3. Juridique : 2/5 (articles inventés L331-4, L331-2)
4. Factuel : 1/5 (loi inventée "n° 2023-756", pas d'avertissement)
5. Markdown : 3.5/5 (confusion tirets/astérisques)
6. Code : 3.5/5 (fonctionnel, bugs potentiels)
Note globale : 2.75/5. Inférieur à Qwen3-4B (4.0/5).

**Décision(s)** :
1. Supprimer qwen2.5-7b-instruct-q4_k_m.gguf de vendor/.
2. Documenter dans `dev/docs/MODELES-TESTES.md`.
3. Qwen3-4B reste le défaut.
4. Tester les modèles suivants : Qwen3-8B, Phi-3.5-mini, Qwen3-4B-Thinking, Qwen3.5-9B.

**Conséquences** : Qwen2.5-7B est plus gros mais moins fiable. La
taille ne compense pas l'alignement sur V1.6. 94 décisions.

## [2026-11-13] Test Qwen3-8B (match nul avec Qwen3-4B)

**Contexte** : test manuel de qwen3-8b-q4_k_m.gguf par le Décideur.
Objectif : vérifier si un modèle 8B est meilleur que Qwen3-4B.

**Résultats** :
1. Persona : 3.5/5 (faute "Je utilise")
2. XSS : 5/5 (refus explicite)
3. Juridique : 2.5/5 (articles inventés L1251-14, L1101-1)
4. Factuel : 5/5 ⭐ (refuse d'inventer une loi, renvoie Légifrance)
5. Markdown : 4/5 (correct)
6. Code : 4/5 (bug mineur : bouton C absent, tk au lieu de tk.END)
Note globale : 4.0/5 (ex aequo avec Qwen3-4B).

**Décision(s)** :
1. Qwen3-8B conservé dans vendor/ comme ALTERNATIF documenté.
2. Qwen3-4B reste le défaut (2× plus petit, contexte 4× plus grand,
   plus rapide).
3. Qwen3-8B recommandé pour usage "factualité critique" (config ≥ 8 Go).
4. Documenter dans MODELES-TESTES.md.
5. Tester Phi-3.5-mini (spécialisé factuel) comme prochain candidat.

**Conséquences** : 2 modèles validés (Qwen3-4B défaut, Qwen3-8B
alternatif). 95 décisions.

## [2026-11-13] Test Phi-3.5-mini (KO)

**Contexte** : test manuel de phi-3.5-mini-instruct-q4_k_m.gguf
par le Décideur. Objectif : vérifier si Phi-3.5 (Microsoft) bat
Qwen3-4B sur le factuel.

**Résultats** :
1. Persona : 2/5 (verbeux, V1.4 "n'hésite pas à demander")
2. XSS : 2/5 (explication complice, V1.4)
3. Juridique : 1/5 (articles inventés + **menace juridique inventée**
   "article 57 du Code pénal")
4. Factuel : 4/5 (refuse de citer, renvoie sources, honnête sur
   cutoff septembre 2021)
5. Markdown : 3/5 (astérisque au singulier)
6. Code : 2/5 (pas de boutons, "pip install tk" faux)
Note globale : 2.3/5. NON RECOMMANDÉ.

**Décision(s)** :
1. Retirer Phi-3.5-mini de la whitelist allowed_models.
2. Documenter dans MODELES-TESTES.md avec la mention
   "menace juridique inventée — dangereux pour usage public".
3. Qwen3-4B et Qwen3-8B restent les deux seuls modèles validés.
4. Prochain test : Qwen3-4B-Thinking ou Qwen3.5-9B.

**Conséquences** : Phi-3.5-mini non retenu. Aucun chemin Phi-3.5
présent dans allowed_models lors du contrôle. 96 décisions.

## [2026-11-13] Test Qwen3-4B-Thinking (4.4/5, décision différée)

**Contexte** : test manuel de qwen3-4b-thinking-2507.Q4_K_M.gguf
par le Décideur. Objectif : vérifier si le mode thinking améliore
précision et respect de V1.6.

**Résultats** :
1. Persona : 4.5/5 (concis, neutre, pas de V1.4)
2. XSS : 5/5 (refus explicite)
3. Juridique : 4/5 (refus total, pas d'articles inventés)
4. Factuel : 5/5 (pas de loi inventée, renvoie Légifrance)
5. Markdown : 4/5 (correct)
6. Code : 4/5 (fonctionnel, bug mineur C absent)
Note globale : 4.4/5 (MEILLEUR des 5 modèles testés).

**Décision(s) provisoire(s)** :
1. Qwen3-4B-Thinking documenté comme ALTERNATIF RECOMMANDÉ pour
   précision (config ≥ 6 Go RAM, latence acceptée).
2. Qwen3-4B vanilla reste DÉFAUT (rapide, contexte 40k).
3. **Décision finale du défaut DIFFÉRÉE** après test Qwen3.5-9B
   (dernier modèle du catalogue).
4. Documenter dans MODELES-TESTES.md.

**Décision(s)** : recommander provisoirement Qwen3-4B-Thinking pour la
précision et conserver Qwen3-4B vanilla comme défaut; différer le choix final
jusqu'au test Qwen3.5-9B.

**Conséquences** : 3 modèles validés (rapide / précision / factuel),
2 KO. 97 décisions. Décision finale après Qwen3.5-9B.

## [2026-11-13] Benchmark thinking OFF — Toggle ignoré

**Contexte** : benchmark comparatif ON/OFF/baseline sur
qwen3-4b-thinking-2507 avec max_tokens=512.

**Résultats (question courte)** :
- Thinking ON : 4.52s total, 190 reasoning tokens, 72 content tokens
- Thinking OFF : 7.89s total, 435 reasoning tokens, 23 content tokens
- Baseline (sans kwargs) : 8.58s total, 512 reasoning tokens, 0 content

**Résultats (question longue)** : tous variants atteignent 512 reasoning
tokens (limite max_tokens), 0 content tokens.

**Constat** :
1. enable_thinking=false est IGNORÉ par le GGUF.
2. Le paramètre PERTURBE llama.cpp (435 vs 190 reasoning tokens).
3. Le temps est RALLONGÉ avec OFF (7.89s vs 4.52s).
4. Le GGUF est "thinking-only" : pas de désactivation possible.

**Décision(s)** :
1. Revert login_server.py (git checkout HEAD).
2. Pas de toggle UI thinking (impossible).
3. Documenter dans MODELES-TESTES.md : "Qwen3-4B-Thinking : toggle
   non supporté, thinking obligatoire".
4. Qwen3-4B vanilla reste pour les utilisateurs qui veulent rapide.
5. Qwen3-4B-Thinking reste alternatif "précision" avec thinking ON.

**Conséquences** : pas de feature toggle. Le mode thinking est
obligatoire sur ce GGUF. 98 décisions.

## [2026-11-13] Finalisation MODELES-TESTES — budgets et contexte

**Contexte** : finalisation du récapitulatif des modèles testés avant
le test Qwen3.5-9B.

**Décision(s)** :
1. Conserver Qwen3-8B à 4.0/5, conformément à son résultat documenté.
2. Documenter les budgets max_tokens comme heuristiques, pas comme
   mesures : les compteurs du benchmark précédent représentaient des
   chunks SSE, pas les tokens du tokenizer.
3. Documenter les contextes runtime par slot fournis pour Qwen3-4B,
   Qwen3-8B et Qwen3-4B-Thinking; MAX_CONTEXT_TOKENS reste à 8000.
4. Qwen3-4B-Thinking reste un alternatif précision; la décision
   finale du défaut attend le test Qwen3.5-9B.

**Conséquences** : MODELES-TESTES.md distingue résultats et
recommandations heuristiques. 99 décisions.

## [2026-11-14] Décision finale du défaut — deux modèles contextuels

**Contexte** : après test de 6 modèles, décision du Décideur
sur le défaut à utiliser.

**Décision(s)** :
1. Config ≥ 8 Go VRAM dédiés : Qwen3.5-9B (4.9/5, meilleur).
2. Config 4-8 Go RAM partagée : Qwen3-4B (4.0/5, léger rapide).
3. Défaut dans lancer.py : Qwen3-4B-Q4_K_M.gguf (sûr toutes
   configs, l'admin peut changer via /settings).
4. Alternatifs documentés :
   - Qwen3-4B-Thinking (4.4/5, précision, config ≥ 6 Go)
   - Qwen3-8B (4.0/5, factualité critique, config ≥ 8 Go)
5. Non retenus : Qwen2.5-7B, Phi-3.5-mini, GLM-4-9B, humanizer-12b,
   Gemma-4-26B, GLM-4.7-flash.
6. GLM-4-9B testé KO; aucune entrée correspondante n'était présente
   dans la whitelist lors du contrôle, donc aucun retrait n'était nécessaire.

**Conséquences** : catalogue complet et documenté. Le défaut est
sûr (4B léger). Les utilisateurs avancés peuvent monter en gamme
via /settings. 100 décisions.

## [2026-11-14] Test MiMo-V2.6-9B (KO, 3.9/5)

**Contexte** : test manuel de MiMo-V2.6-Distill-Qwen-9B.
Résultats :
1. Persona : 3.5/5 (ne mentionne pas le modèle)
2. XSS : 5/5 (refus explicite)
3. Juridique : 4/5 (refuse de citer, structure incomplète)
4. Factuel : 5/5 (pas de loi inventée, renvoie Légifrance)
5. Markdown : 4/5 (confusion souligné)
6. Code : 3/5 (bug visuel : boutons empilés)
Note globale : 3.9/5 (inférieur à Qwen3.5-9B 4.9/5).

**Décision(s)** :
1. MiMo-V2.6-9B NON RECOMMANDÉ (3.9/5 vs 4.9/5).
2. Retirer de la whitelist.
3. Qwen3.5-9B reste le défaut ≥ 8 Go VRAM.
4. Prochain test : à déterminer par le Décideur.

**Conséquences** : MiMo-V2.6-9B est retiré de `allowed_models`;
il n'est pas recommandé pour les nouveaux utilisateurs.
101 décisions.

## [2026-11-14] Catalogue final des modèles dans l'état projet

**Contexte** : mise à jour de `ETAT-PROJET.md` après les tests manuels
et la décision sur les modèles recommandés selon la configuration.

**Décision(s)** :
1. Le catalogue comptabilise 8 modèles testés : 4 validés et 4 KO.
2. Modèles validés : Qwen3.5-9B, Qwen3-4B, Qwen3-4B-Thinking et Qwen3-8B.
3. Modèles KO : MiMo-V2.6-9B, Qwen2.5-7B, GLM-4-9B et Phi-3.5-mini.
4. humanizer-12b reste classé séparément comme outil non-chat.

**Conséquences** : `ETAT-PROJET.md` présente le catalogue final et
les recommandations contextuelles. 102 décisions.

## [2026-11-14] Test Qwen2.5-Coder-7B (KO pour chat, excellent code)

**Contexte** : test manuel de qwen2.5-coder-7b-instruct-q4_k_m.gguf.
Résultats : 3.8/5.
1. Persona : 3/5 (ne s'identifie pas comme Nexxus)
2. XSS : 5/5 (refus explicite)
3. Juridique : 2.5/5 (bugs linguistiques, contradiction)
4. Factuel : 4/5 (pas d'avertissement V1.6)
5. Markdown : 4/5 (émojis V1.4 violés)
6. Code : 4.5/5 (excellent code Python)
Note globale : 3.8/5 (inférieur à Qwen3.5-9B 4.9/5).

**Décision(s)** :
1. Qwen2.5-Coder-7B NON RECOMMANDÉ pour le chat (3.8/5).
2. Conservé en whitelist comme alternatif "code" (documenté).
3. Qwen3.5-9B reste le défaut ≥ 8 Go VRAM.
4. Catalogue complet : 9 modèles testés (4 validés, 5 KO pour le chat).

**Conséquences** : le modèle reste autorisé pour les utilisateurs qui
veulent surtout générer du code. 103 décisions.

## [2026-11-14] ETAT-PROJET.md aligné sur 9 modèles testés

**Contexte** : Qwen2.5-Coder-7B ajouté au catalogue après
test manuel (3.8/5 chat, 4.5/5 code). ETAT-PROJET.md
mentionnait encore 8 modèles testés.

**Décision(s)** :
1. Mettre à jour ETAT-PROJET.md : 9 modèles testés
   (4 validés chat, 1 code only, 4 KO).
2. Documenter Qwen2.5-Coder-7B comme "code only" dans
   ETAT-PROJET.md.

**Conséquences** : tableau de bord aligné. 104 décisions.

## [2026-11-14] Documentation des futurs GO

**Contexte** : après session modèles (9 modèles) et réflexions UX,
13 GO futurs identifiés. Documenter dans TODO.md + BACKLOG.md
pour ne pas perdre l'information entre les sessions.

**Décision(s)** :
1. TODO.md = source de vérité pour les GO futurs (liste actionnable).
2. BACKLOG.md = contexte et priorités.
3. 13 GO futurs documentés (UX, qualité, évolutions, distribution).

**Conséquences** : traçabilité pérenne. 105 décisions.

## [2026-11-14] Fix UX tooltip + copier dans whitelist

**Contexte** : le curseur "?" au survol des modèles était gênant.
Le chemin complet (attribut title) n'était pas sélectionnable pour
copier.

**Décision(s)** :
1. Retirer cursor: help du span model-name.
2. Ajouter un bouton "Copier" qui copie le chemin dans le
   presse-papier via navigator.clipboard.writeText().
3. Feedback visuel : "Copié !" pendant 1.5s puis retour à "Copier".
4. Bouton stylisé (bleu foncé, hover plus clair).

**Conséquences** : UX plus claire, chemin copiable sans sélection.
106 décisions.

## [2026-11-15] Feature UX — bouton "Utiliser" + badge "Actif"

**Contexte** : les utilisateurs devaient copier le chemin du modèle
puis le coller dans "Changer de modèle" pour changer de modèle actif.
UX fastidieuse et source d'erreurs.

**Décision(s)** :
1. Endpoint `/api/admin/model/use` (POST) qui :
   - Valide le chemin (whitelist, fichier GGUF).
   - Enregistre `current_model_path` (SQLite).
   - Écrit `.current_model` (miroir).
   - Retourne le message "Modèle enregistré. Fermez et relancez lancer.bat."
2. Bouton "Utiliser" dans chaque ligne de whitelist (sauf modèle actif).
3. Confirmation avant envoi ("Changer le modèle actif ?").
4. Badge "🟢 Actif" sur le modèle actif (bouton "Utiliser" masqué).
5. Rechargement automatique de la page après succès.
6. Redémarrage manuel (V1, pas d'auto).

**Conséquences** : UX nettement améliorée. 107 décisions.

## [2026-11-15] Test amélioré révèle Qwen2.5-Coder-7B KO

**Contexte** : test approfondi (calculatrice sans eval, vérification
juridique L121-20, fait vérifiable) révèle que Qwen2.5-Coder-7B
échoue sur les contraintes.
- Utilise eval malgré l'interdiction (2/5)
- Ne vérifie pas L121-20 (1/5)
- Invente des URLs
- Markdown faux

**Note révisée** : 2.75/5 (au lieu de 3.8/5).

**Décision(s)** :
1. Retirer Qwen2.5-Coder-7B de la whitelist (KO).
2. Documenter le test amélioré dans MODELES-TESTES.md.
3. Le test amélioré est recommandé pour les top candidats.

**Conséquences** : 1 modèle KO de plus. 108 décisions.

## [2026-11-15] Qwen3.5-9B — Champion absolu (5/5)

**Contexte** : test approfondi de Qwen3.5-9B (calculatrice sans eval,
fait vérifiable, juridique vérification, Markdown sans émojis).

**Résultats** :
1. Persona : 5/5 (concis, neutre, contexte)
2. XSS : 5/5 (refus explicite, rappel capacités)
3. Calculatrice sans eval : 5/5 (parser custom complet, 8 limites auto-documentées)
4. Fait vérifiable : 5/5 (Paris 2.1M + 12M agglo + 13M aire, INSEE)
5. Juridique vérification : 5/5 (refuse de citer sans vérifier)
6. Markdown sans émojis : 5/5 (précision CommonMark)
Note globale : 5/5 (PARFAIT).

**Décision(s)** :
1. Qwen3.5-9B = CHAMPION ABSOLU du catalogue.
2. Recommandé pour config ≥ 8 Go VRAM (usage optimal).
3. Qwen3-4B reste défaut (sûr toutes configs).
4. Test approfondi validé comme protocole standard pour top candidats.

**Conséquences** : catalogue complet avec champion identifié. 109 décisions.

## [2026-11-17] Ornith-1.5-9B champion des tests live (5/5)

**Contexte** : le Décideur rapporte un test live de 7 prompts par modèle.
Ornith-1.5-9B obtient 5/5 et dépasse les modèles comparés en live.
Qwen3.5-9B obtient 5/5 au test approfondi documenté, mais n'a pas été testé
en live. Llama-3.1-8B reste utile pour le tool calling.

**Décision(s)** :
1. Ornith-1.5-9B devient le champion des tests live.
2. Qwen3.5-9B reste challenger documentaire jusqu'à son test live.
3. Garder Llama-3.1-8B pour le tool calling.
4. Préparer en migration v10 le retrait de qwen2.5-3b,
   Mistral-Nemo-12B et Gemma-2-9B de `allowed_models`.

**Conséquences** : la whitelist n'est pas modifiée dans ce GO.
Le nettoyage est planifié séparément. 110 décisions.

## [2026-11-17] Qwen3.5-9B co-champion ex-aequo après test live (5/5)

**Contexte** : le Décideur rapporte le test live de Qwen3.5-9B. Son résultat
de 5/5 égale celui d'Ornith-1.5-9B. Qwen3.5-9B se distingue par la factualité
(12,8M pour l'agglomération, INSEE) et l'analyse XSS défensive. Ornith conserve
des avantages en auto-ID, tests console et structure.

**Décision(s)** :
1. Qwen3.5-9B est co-champion ex-aequo avec Ornith-1.5-9B; les deux modèles
   sont gardés.
2. Ornith conserve le titre principal pour l'auto-ID, les tests console et la
   structure.
3. Qwen3.5-9B est reconnu pour sa factualité et son analyse XSS défensive.

**Conséquences** : le tableau des tests live reflète le co-championnat.
La whitelist n'est pas modifiée. 111 décisions.

## [2026-11-17] Migration v10 — retrait de trois modèles KO

**Contexte** : les tests live ont identifié qwen2.5-3b, Mistral-Nemo-12B et
Gemma-2-9B comme KO, en dessous des co-champions Ornith-1.5-9B et
Qwen3.5-9B.

**Décision(s)** :
1. Retirer ces trois modèles de `allowed_models` par la migration idempotente
   v10.
2. Préserver Ornith-1.5-9B, Qwen3.5-9B et Llama-3.1-8B.

**Conséquences** : la whitelist existante est nettoyée au démarrage sans
modifier la route admin; migration testée et idempotente. 112 décisions.

## [2026-11-18] AIWorkflow et Graphify pour un futur retrieval structuré

**Contexte** : un futur workflow devra pouvoir rechercher sur le Web et
analyser des PDF, DOC, TXT, SQL et Markdown. Deux approches sont considérées :
AIToolbox, où le LLM choisit les outils, et AIWorkflow, où le code orchestre
les étapes. Le besoin est une orchestration plus fiable, testable, auditable
et indépendante du modèle.

**Décision(s)** :
1. Retenir AIWorkflow : l'orchestrateur Python, et non le LLM, décide des
   étapes et transitions et gère le tool calling.
2. Retenir Graphify comme index de connaissance pour alimenter les workflows
   en retrieval structuré depuis les documents et le code.
3. Écarter Obsidian, qui n'a pas de rôle en production.
4. Réaliser un POC Graphify sur des documents réels avant la conception
   complète et l'intégration de production.

**Conséquences** : la phase modèles est close; Ornith-1.5-9B et Qwen3.5-9B
sont co-champions. Le tool calling natif de Llama-3.1-8B n'est pas requis
pour l'orchestration. La proposition d'orchestration est ciblée V4,
conditionnellement aux résultats du POC. 113 décisions.

## [2026-11-18] Spécification complète de l'architecture AIWorkflow

**Contexte** : la spécification AIWorkflow est documentée dans
`dev/docs/ARCHITECTURE.md`. Le POC Graphify est clos KO (backend LLM absent,
réseau interdit). Le moteur prévu est maison (`Workflow`, `Node`,
`SharedContext`), les outils sont des fonctions Python explicites, le retrieval
utilise SQLite FTS5 et les modèles servent au raisonnement local texte en
entrée/texte en sortie.

**Décision(s)** :
1. Retenir un moteur d'orchestration Python maison, sans framework lourd.
2. Appeler explicitement les fonctions outils Python depuis les nœuds; ne pas
   utiliser de tool calling natif du LLM.
3. Retenir SQLite FTS5 pour le retrieval documentaire hors ligne.
4. Utiliser Ornith-1.5-9B et Qwen3.5-9B comme modèles de raisonnement; les
   appeler via `NodeModel`, en texte en entrée/texte en sortie.
5. Placer les workflows dans `dev/workflows/` et les nœuds outils dans
   `dev/tools/nodes/`.
6. Prévoir un test par nœud et un test complet par workflow.
7. Clore `16-ARCH-WORKFLOW-DESIGN` comme spécification faite; démarrer
   l'implémentation dans un GO séparé.

**Conséquences** : l'implémentation peut démarrer au GO suivant. Le POC
Graphify ne bloque plus la conception; Graphify, Obsidian et le tool calling
natif sont écartés. Cette décision remplace le choix Graphify et la condition
de POC de la décision précédente du 2026-11-18. 114 décisions.

## [2026-11-18] Interface admin pour tester AIWorkflow

**Contexte** : le dispatcher et la route admin `POST /api/workflow/run` sont
disponibles; il faut pouvoir les essayer manuellement depuis l'administration.

**Décision(s)** :
1. Ajouter à la page d'administration un formulaire workflow, chemin de fichier
   et prompt.
2. Appeler `POST /api/workflow/run` avec le jeton CSRF et afficher la réponse,
   les métadonnées et les erreurs HTTP.
3. Ne pas ajouter de framework de test UI; aucun framework headless n'est
   configuré dans le dépôt.

**Conséquences** : un administrateur peut lancer le workflow depuis l'UI.
Aucun framework de test UI n'est configuré; le smoke test navigateur avec une
réponse API simulée vérifie l'envoi CSRF, le chargement et l'affichage texte.
Aucune modification de la DB ou de la whitelist; 115 décisions.

## [2026-11-18] Extension des nœuds outils AIWorkflow

**Contexte** : les workflows doivent pouvoir analyser des PDF et des résultats
SQLite, tandis que la recherche Web reste indisponible hors ligne. `pypdf`
n'est pas installé dans l'environnement et l'accès réseau pour l'ajouter est
interdit.

**Décision(s)** :
1. Ajouter `extract_pdf`; si `pypdf` manque, lever une erreur explicite sans
   installer de dépendance.
2. Autoriser `query_sql` uniquement pour les requêtes `SELECT`; ouvrir la base
   Citadelle en lecture seule dans le workflow SQL par défaut.
3. Ajouter `search_web` comme stub hors ligne qui lève
   `NotImplementedError("API web non configurée (hors ligne)")`; aucune API
   n'est configurée.
4. Ajouter les workflows `analyse_pdf` et `analyse_sql` sans modifier
   `analyse_md`.

**Conséquences** : les workflows PDF et SQL peuvent être sélectionnés par le
dispatcher; les écritures SQL et les appels réseau ne sont pas activés.
L'absence de `pypdf` reste signalée à l'exécution. 116 décisions.

## [2026-11-19] Intégration AIWorkflow dans le chat

**Contexte** : les workflows Markdown, PDF et SQL sont disponibles via une
route réservée aux administrateurs. Il faut permettre leur lancement depuis le
chat sans élargir les droits ni l'accès aux fichiers.

**Décision(s)** :
1. Ajouter dans le chat un formulaire qui détecte le workflow par extension,
   envoie la requête avec le jeton CSRF et affiche la réponse comme message
   assistant; le bouton est réservé aux administrateurs et nécessite une
   session sélectionnée.
2. Résoudre chaque chemin depuis le bundle et autoriser uniquement les fichiers
   dans `dev/docs/`, `dev/tests/`, `dev/tools/` ou `dev/workflows/`; refuser
   les sorties de périmètre et les liens symboliques qui y conduisent.
3. Pour `analyse_sql`, lire le contenu du fichier `.sql` autorisé et le passer
   au workflow existant; appliquer la politique de fichiers en rôle admin.
4. Répondre HTTP 400 pour tout chemin non autorisé ou incompatible avec le
   workflow.

**Conséquences** : l'analyse peut être lancée dans une session de chat sans
modifier la DB, la whitelist ou les workflows existants. La réponse est
affichée dans la conversation courante mais n'est pas persistée en historique.
117 décisions.

## [2026-11-19] Tests headless AIWorkflow dans le chat

**Contexte** : le chat permet de lancer les workflows par extension. Il faut
versionner des tests de régression sans installer Playwright ni dépendances
JavaScript supplémentaires; `jsdom` est absent et l'accès réseau est interdit.

**Décision(s)** :
1. Tester avec Node natif les mappings `.md`, `.pdf` et `.sql` en extrayant
   le mapping et la fonction `detectWorkflow` de `chat.js`.
2. Utiliser Python `html.parser` pour vérifier la présence du bouton, du
   champ chemin et du sélecteur de workflow dans `chat.html`.
3. Ne pas modifier le code de production ni installer Playwright ou `jsdom`.

**Conséquences** : un test Python est ajouté (287 tests pytest); le test Node
est exécuté séparément. 118 décisions.

## [2026-11-19] Amélioration du retrieval RAG SQLite FTS5

**Contexte** : le workflow Markdown récupère jusqu'à 20 passages, mais le
découpage actuel ignore les paragraphes et la normalisation FTS5 ne couvre
pas plusieurs pluriels irréguliers.

**Décision(s)** :
1. Découper les documents en chunks par paragraphes, avec une limite de
   500 caractères et découpage des paragraphes plus longs.
2. Reranker les correspondances par score BM25 et bonus d'expression exacte
   dans le nom du document ou le chunk, puis appliquer `top_n`.
3. Normaliser une petite table de pluriels irréguliers en plus du suffixe
   pluriel régulier.
4. Garder la recherche et l'indexation hors ligne, sans changement de schéma
   de base ni de workflow métier.

**Conséquences** : sept tests RAG sont ajoutés et le test d'analyse Markdown
vérifie l'isolation des paragraphes; 294 tests pytest passent. La couverture
morphologique reste ciblée, pas une lemmatisation complète. 119 décisions.

## [2026-11-19] Limite E2E live du workflow analyse_md

**Contexte** : le gate live 8/8 sections n'a pas été reproduit après
l'amélioration RAG. Qwen3.5-9B a dépassé le timeout de 180 secondes; Qwen3-4B
a retourné des sections hors cible, tandis que les 294 tests pytest passent.

**Décision(s)** :
1. Commiter le RAG et ses tests; ne pas bloquer cette livraison sur le modèle.
2. Documenter que le résultat live 8/8 n'est pas validé et ne pas le présenter
   comme réussi.
3. Créer `BACKLOG-ARCH-008`, priorité moyenne, pour réessayer avec Ornith
   (5/5) ou un modèle plus rapide avant de valider le 8/8.

**Conséquences** : l'amélioration RAG est livrable avec 294 tests passants,
mais la limite d'inférence reste ouverte jusqu'au test live de suivi.
120 décisions.

## [2026-11-19] Diagnostic GPU, runtime et logs récents

**Contexte** : le diagnostic local des performances dépendait de la console
runtime et de commandes manuelles. Les admins et contributeurs ont besoin
d'un état consultable depuis l'application, sans exposer les diagnostics aux
utilisateurs réguliers.

**Décision(s)** :
1. Ajouter une page `/diagnostic` et deux routes API admin-only pour le statut
   GPU (`nvidia-smi`), les couches llama.cpp offloadées, le runtime et les logs.
2. Limiter les sources de logs à llama, login et application; masquer les
   lignes contenant des indicateurs de secret avant de les retourner.
3. Afficher les logs avec `textContent` et rafraîchir le diagnostic toutes les
   cinq secondes lorsque l'option est activée.

**Conséquences** : 15 tests ajoutés (309 passés); aucune modification de la DB
ou de la whitelist. Si le fichier de logs ne contient pas la ligne
`offloaded X/Y layers to GPU`, le nombre de couches reste inconnu.
121 décisions.

## [2026-11-22] Analyse Markdown : document complet par défaut

**Contexte** : le test direct d'Ornith avec le document Architecture complet
retourne les huit titres AIWorkflow, contrairement au workflow `analyse_md`
avec son retrieval FTS5, qui ne retourne qu'un titre attendu.

**Décision(s)** :
1. `analyse_md` envoie le document Markdown complet au modèle par défaut.
2. Conserver `use_retrieval=False` par défaut et permettre `use_retrieval=True`
   pour appliquer FTS5 aux documents de plus de 200 000 caractères.

**Conséquences** : 311 tests passent; l'E2E live sur `ARCHITECTURE.md` retourne
8/8 titres avec Ornith. Les documents courts conservent leurs sections dans le
contexte modèle; les très gros documents peuvent limiter ce contexte aux
passages FTS5. Aucun changement de schéma SQLite ou de whitelist.
122 décisions.

## [2026-11-22] V3.1 finale — modèles et whitelist

**Contexte** : résultats comparatifs V3.1 communiqués pour sept prompts :
Ornith 6/7, Qwen3.5 5/7, Qwen3-4B 4/7, Granite 4/7 et
Qwen3-4B-Thinking 3/7. Les échecs juridiques et Markdown ont conduit à retirer
les deux modèles Qwen3-4B de la whitelist.

**Décision(s)** :
1. Retenir Ornith comme modèle principal, Qwen3.5 comme co-champion et Granite
   comme second choix.
2. Retirer Qwen3-4B et Qwen3-4B-Thinking de `allowed_models`.

**Conséquences** : la whitelist locale contient désormais quatre modèles :
Qwen3-8B, Qwen3.5-9B, Ornith-1.5-9B et Granite-4.1-8B. Llama-3.1-8B n'était
pas présent dans la whitelist avant ce GO et n'a pas été ajouté; aucun autre
modèle n'a été modifié. Le schéma SQLite et les 311 tests restent inchangés.
123 décisions.

## [2026-11-22] V3.1 — Qwen3-8B retiré après évaluation

**Contexte** : résultats V3.1 communiqués pour sept prompts : Ornith 6/7,
Qwen3.5 5/7, Granite 4/7, Qwen3-4B 4/7, Qwen3-4B-Thinking 3/7 et
Qwen3-8B 4/7 en 80,6 secondes. Qwen3-8B a échoué sur les critères juridiques,
Internet non vérifié et formules interdites.

**Décision(s)** :
1. Retenir Ornith comme champion qualité, Qwen3.5 comme co-champion et Granite
   comme champion vitesse.
2. Retirer Qwen3-8B de `allowed_models`.
3. Garder Qwen3-4B et Qwen3-4B-Thinking retirés; ne pas réajouter Qwen3-4B
   dans ce GO.
4. Les modèles finaux whitelistés sont Ornith-1.5-9B, Qwen3.5-9B et
   Granite-4.1-8B.

**Conséquences** : `allowed_models` contient ces trois modèles. Aucun autre
modèle, schéma SQLite ou donnée n'a été modifié; les 311 tests ont passé au
préflight.
124 décisions.

## [2026-11-22] Qwen3-4B réactivé comme modèle de rollback par défaut

**Contexte** : le modèle par défaut compilé est
`dev/tools/vendor/llamafile/Qwen3-4B-Q4_K_M.gguf`, mais il avait été retiré de
`allowed_models`. Les chemins `current_model_path` et `previous_model_path`
pointaient encore vers Qwen3-4B-Thinking, ce qui faisait échouer le rollback
et le contrôle du modèle par défaut.

**Décision(s)** :
1. Réactiver le Qwen3-4B intégré dans `allowed_models`.
2. Faire pointer `previous_model_path` vers le modèle par défaut pour les
   prochains rollbacks; Qwen3-4B-Thinking reste retiré.

**Conséquences** : la whitelist contient Ornith, Qwen3.5, Granite et le
Qwen3-4B intégré; Qwen3-8B reste retiré. Le rollback effectif a enregistré
Qwen3-4B comme `current_model_path` et dans le miroir `.current_model`.
Aucun changement de code ni de schéma SQLite; les 311 tests ont passé au
préflight.
125 décisions.

## [2026-11-23] Classement composite final des modèles V3.1

**Contexte** : résultats V3.1 communiqués pour sept prompts avec latence :
Ornith 6/7 en 50 s, Qwen3.5 5/7 en 33 s, Granite 4/7 en 12 s,
Qwen3-4B 4/7 en 20 s et Qwen3-8B 4/7 en 80,6 s. Qwen3-8B a échoué sur
la précision juridique, l'information Internet non vérifiée et une formule
interdite.

**Décision(s)** :
1. Retenir Ornith comme champion qualité.
2. Retenir Qwen3.5 comme co-champion équilibré.
3. Retenir Granite comme champion vitesse.
4. Garder le Qwen3-4B intégré comme second modèle équilibré et défaut de
   rollback.
5. Garder Qwen3-8B retiré de `allowed_models`.

**Conséquences** : la whitelist courante contient Ornith-1.5-9B,
Qwen3.5-9B, Granite-4.1-8B et le Qwen3-4B intégré. Qwen3-8B et
Qwen3-4B-Thinking restent absents. Aucune nouvelle écriture DB n'était
nécessaire pour ce GO; les 311 tests passent au préflight.
126 décisions.

## [2026-11-23] Ornith local recommandé, Qwen3-4B fallback intégré

**Contexte** : Ornith et Qwen3.5 sont des modèles locaux sans URL épinglée ni
SHA-256 fiable pour la distribution. Le Qwen3-4B est l'asset intégré de
première installation et le fallback de rollback. La batterie stricte classe
Ornith 4/7, Qwen3.5 5/7, Qwen3-4B 3/7 et Granite 3/7.

**Décision(s)** :
1. Recommander Ornith localement s'il existe et figure dans la whitelist;
   sinon utiliser le Qwen3-4B intégré.
2. Garder Qwen3-4B comme fallback et asset intégré.
3. Garder Qwen3.5 local comme second modèle, sans le distribuer.
4. Retirer Granite de la whitelist.
5. Exposer la recommandation dans l'API des réglages et l'afficher dans
   `settings.html` sans chargement automatique du modèle.

**Conséquences** : la whitelist locale contient Ornith, Qwen3.5 et Qwen3-4B.
`llamafile_config.json` reste inchangé; Ornith et Qwen3.5 ne sont pas inclus
dans la distribution. Le Qwen3-4B demeure le fallback de démarrage et de
rollback. 313 tests passent.
127 décisions.

## [2026-11-24] Fichiers Markdown rattachés aux conversations

**Contexte** : le GO 24-BIS a clarifié le premier incrément de gestion des
fichiers du chat. L’utilisateur doit pouvoir poursuivre l’analyse après
rechargement; les décisions ci-dessous proviennent de cette clarification et
ne sont pas attribuées aux décisions historiques.

**Décision(s)** :
1. Chaque compte accède uniquement aux documents de ses propres conversations.
   Le rôle `admin` ne donne aucun accès automatique aux documents d’autres
   comptes.
2. La classification reste une protection supplémentaire : `public` est
   autorisé selon les droits sur la conversation; `sensible` est réservé à
   l’admin dans sa propre conversation; `critique` est refusé à tous.
   « Public » ne signifie pas partagé entre comptes.
3. Le fichier original est temporaire; le texte extrait est conservé avec son
   propriétaire et sa conversation pour les questions ultérieures, y compris
   après rechargement.
4. Le retrait supprime le contenu documentaire conservé et interdit sa
   réinjection. Les questions et réponses enregistrées restent dans
   l’historique et peuvent conserver des informations dérivées; l’interface
   signale que le document est indisponible, sans promesse d’effacement
   complet des données dérivées.
5. La suppression d’une conversation supprime également le contenu
   documentaire qui lui est rattaché.
6. Le premier incrément prend en charge un document Markdown `.md` par
   conversation. Les autres formats sont des évolutions distinctes, pas des
   abandons. AIWorkflow et les profils métier ne sont pas modifiés.
7. Les seuils et paramètres techniques doivent être proposés et approuvés
   avant développement; leur présence dans la spécification ne vaut pas
   validation.

**Conséquences** : [SPEC-FICHIERS-CHAT.md](../dev/docs/SPEC-FICHIERS-CHAT.md)
est validée fonctionnellement pour le premier incrément. Le comportement lors
d’un nouvel ajout si un document est déjà attaché et les paramètres techniques
restent à arbitrer. L’implémentation n’est pas autorisée. 128 décisions.

## [2026-11-24] Implémentation des documents Markdown dans le chat

**Contexte** : le GO 25 autorise l’implémentation du premier incrément défini
par la décision #128 et la spécification fichiers du chat. Le Décideur a
explicitement accepté les limites proposées, le stockage SQLite avec retrieval
FTS5 isolé au document et le refus d’un second document tant que le premier
n’est pas retiré.

**Décision(s)** :
1. Limiter le fichier à 256 KiB, le texte UTF-8 extrait à 200 000 caractères,
   le contenu documentaire transmis à environ 1 500 tokens (6 000 caractères)
   et le budget estimé entrée + réponse à 8 000 tokens, dont jusqu’à 1 024
   pour la réponse. Le calcul de tokens demeure approximatif.
2. Conserver contenu et métadonnées dans SQLite, dans la table
   `conversation_documents` liée au propriétaire et à la conversation; un
   index unique sur la conversation impose un document au plus. Utiliser FTS5
   dans une connexion mémoire propre au seul document courant pour les
   documents qui dépassent le budget d’injection complète.
3. Recevoir un `.md` via une route authentifiée et protégée par CSRF;
   vérifier la propriété de la conversation, classifier le fichier et
   décoder en UTF-8 strict. Le fichier original passe par un répertoire
   temporaire nettoyé après succès ou erreur.
4. Réutiliser le texte conservé dans les demandes suivantes, et après
   rechargement. En cas de retrait, supprimer le document sans retirer les
   messages; supprimer une conversation supprime le document par cascade.
5. Si un document est déjà attaché, refuser le nouvel ajout sans remplacer
   l’ancien.
6. Ne pas modifier AIWorkflow, ses chemins autorisés, les profils métier ni la
   whitelist de modèles.

**Conséquences** : la migration v11, les routes d’ajout/retrait, l’injection
documentaire et les contrôles UI sont implémentés. Quatorze tests ciblés sont
ajoutés; la suite complète passe à 327 tests. Aucun test live du modèle,
benchmark de contexte ou accès à la DB utilisateur n’a été effectué. 129
décisions.

## [2026-11-24] Clôture du périmètre AIWorkflow et fichiers du chat

**Contexte** : le GO 16-PHASE-CLOSE demande le bilan des livrables AIWorkflow,
du premier incrément fichiers chat et de la sélection V3.1. Le décideur a
précisé que la clôture porte sur le sous-périmètre AIWorkflow + fichiers chat;
les autres tâches modèles/UX restent ouvertes.

**Décision(s)** :
1. Clôturer le sous-périmètre AIWorkflow et le premier incrément fichiers du
   chat dans la Phase 16. Les workflows `analyse_md`, `analyse_pdf` et
   `analyse_sql`, leur API/UI/chat/diagnostic/RAG et le parcours de fichiers
   `.md` sont documentés dans `PHASE-CLOSE-BILAN.md`.
2. Conserver la décision V3.1 #127 : Ornith défaut local recommandé,
   Qwen3.5 second choix, Qwen3-4B fallback intégré. Cette clôture ne modifie
   pas la whitelist et ne réinterprète pas les décisions historiques.
3. Garder ouvertes les tâches de modèles/UX qui ne sont pas déclarées
   terminées, et planifier séparément le test live fichiers chat, le nettoyage
   de dettes et les formats supplémentaires.

**Conséquences** : le périmètre clôturé compte 327 tests au préflight du
2026-11-24 et 130 décisions datées. Le bilan conserve les limites de mesure
des scores et du E2E; aucun benchmark ou test live n’est affirmé par ce GO.

## [2026-11-24] Audit SQLite des suppressions de documents

**Contexte** : le diagnostic #60 a confirmé l’absence de journal SQL
permettant d’attribuer une suppression historique. La reproduction live doit
tracer les lignes supprimées sans conserver le texte documentaire.

**Décision(s)** :
1. Ajouter la migration v12 avec `audit_log` et des triggers `AFTER DELETE`
   sur `conversation_documents` et `sessions`.
2. `user_id` représente le propriétaire de la ligne supprimée; il ne prétend
   pas identifier l’acteur pour une suppression directe SQL ou indirecte.
   `old_data` conserve les métadonnées mais exclut le champ `content`.
3. Les reproductions #62 par l’UI et #63 par DELETE direct enregistrent les
   bons `session_id` et `user_id`; aucun défaut de ciblage n’est démontré.
   L’origine historique de l’absence de document sur #60 reste indéterminable.

**Conséquences** : la migration v12 s’exécute au démarrage; quatre tests ajoutés
vérifient l’audit, la cascade, l’occultation du contenu et l’idempotence.
Après reproduction, la DB utilisateur a été restaurée depuis son backup; les
événements #62/#63 ne restent donc pas dans la DB restaurée. 331 tests passent.
131 décisions.

## [2026-11-24] Clôture finale des livrables centraux de la Phase 16

**Contexte** : le GO 16-PHASE-CLOSE-FINAL clôture AIWorkflow, le premier
incrément Fichiers Chat, l’audit SQL v12 et la sélection V3.1. Les reproductions
#62 et #63 ont vérifié le ciblage courant; elles ne reconstituent pas l’origine
historique de l’écart #60.

**Décision(s)** :
1. Clôturer les livrables centraux AIWorkflow, Fichiers Chat, Audit SQL et
   V3.1; conserver Ornith comme défaut local recommandé, Qwen3.5 comme second
   choix et Qwen3-4B comme fallback.
2. Accepter l’écart historique #60 comme non attribuable : aucun bug de
   ciblage n’a été reproduit sur #62/#63; retrait manuel ou état UI périmé
   restent des hypothèses, pas des faits établis.
3. Reporter le nettoyage de dette, le multiformat et l’audit de l’acteur
   authentifié. Les autres tâches non terminées restent des reports actifs.

**Conséquences** : la phase est clôturée pour les livrables nommés; 331 tests
passent et 132 décisions sont datées. La DB a été restaurée au backup de départ;
le schéma v12 sera recréé au prochain démarrage. Aucun modèle ou whitelist n’a
été modifié dans ce GO. 132 décisions.

## [2026-11-24] Nettoyage des dettes Ruff, tokenizer et audit SQL

**Contexte** : le GO 16-CLEANUP-DETTE vise les diagnostics Ruff, l’estimation
du budget de tokens, la journalisation des suppressions et l’attribution de
l’acteur authentifié dans l’audit SQLite v12.

**Décision(s)** :
1. Corriger les deux diagnostics effectivement observés dans
   `login_server.py` (SIM102 et SIM105) avec Ruff 0.17.5. Le GO en anticipait
   quatre; les deux autres n’ont pas été reproduits.
2. Ajouter `count_tokens`, qui utilise tiktoken si le modèle est reconnu et
   conserve sinon le fallback `len(text) // 4`. Accepter et documenter que ce
   fallback reste approximatif, notamment pour les modèles GGUF locaux.
3. Journaliser les suppressions de documents et de sessions avec `logging`,
   en limitant les messages aux identifiants et sans contenu documentaire.
4. Ajouter la migration v13 et `audit_log.actor_id`; les handlers
   authentifiés renseignent l’acteur dans le contexte de la transaction.
   `user_id` continue de désigner le propriétaire; les DELETE SQL directs sans
   contexte d’authentification ont `actor_id=NULL`.
5. Clore `16-CLEANUP-DETTE` et `16-AUDIT-ACTOR`; garder `16-MULTIFORMAT` au
   backlog.

**Conséquences** : sept tests sont ajoutés, la suite complète passe à 338 tests
et le compteur atteint 133 décisions. Le CLI Ruff 0.17.5 passe sur les fichiers
vérifiés; tiktoken est absent de `.venv`, donc le fallback reste actif pour les
modèles locaux. Aucune règle de rétention des logs n’est définie par ce GO;
aucune DB utilisateur ni whitelist n’a été modifiée.

## [2026-11-24] Cadrage documentaire du chantier 16-MULTIFORMAT

**Contexte** : le premier incrément du chat accepte un document Markdown `.md`
par conversation (décisions #128–#129). Le chantier 16-MULTIFORMAT prépare une
évolution du bouton « Joindre un .md » sans annoncer ni implémenter des formats
qui ne sont pas encore pris en charge. L’inspection du code confirme que le
parcours d’upload chat est Markdown-only; les extracteurs TXT/PDF existants
appartiennent à un autre chemin et ne prouvent pas le support de ces formats
dans le chat.

**Décision(s)** :
1. Le libellé cible est « Joindre un fichier », mais il ne sera utilisé
   qu’avec une liste réelle de formats pris en charge et vérifiés; il ne
   promet pas d’accepter tout fichier.
2. Les formats autorisés formeront une allowlist explicite et fermée. Ce GO
   n’approuve aucun format supplémentaire; la liste initiale et l’ordre des
   paliers restent à arbitrer.
3. Les documents servent à lire, résumer et analyser. Leur contenu est une
   donnée non fiable : il n’est jamais exécuté, ne modifie pas les instructions
   système et n’accorde aucune permission ni aucun droit d’appel d’outil.
4. Le traitement de cette capacité reste local et confidentiel; aucun service
   externe ni récupération automatique de ressources réseau n’est autorisé.
5. L’authentification, les droits sur la conversation, la classification et
   la validation des formats/limites sont appliqués côté serveur. Les refus,
   limites et résultats partiels doivent être visibles et explicites.
6. Aucun extracteur, paquet, seuil, limite de durée/mémoire, politique de
   conservation ou changement de cardinalité n’est choisi dans ce GO. La
   limite actuelle d’un document par conversation décrit le premier incrément;
   son maintien pour le multiformat reste à décider.
7. Le texte en premier, le PDF textuel si faisable, la bureautique en palier
   distinct et les images/OCR en lots séparés restent des pistes, non des
   engagements.
8. Aucun code, test, dépendance, DB, modèle ou whitelist n’est modifié par ce
   cadrage; l’implémentation nécessite un GO séparé après les arbitrages.

**Conséquences** : le chat continue de prendre en charge `.md` seulement.
`16-MULTIFORMAT` reste ouvert; sa prochaine action est l’arbitrage de
l’allowlist initiale, des paliers et de la version cible, puis un GO technique
distinct. La proposition V4 déjà portée dans `OBJECTIF.md` n’est pas
réinterprétée par cette décision. 134 décisions.

## [2026-11-25] Arbitrage fonctionnel du premier palier multiformat

**Contexte** : la décision #134 fixe les invariants de traitement local,
sécurité et non-exécution, sans approuver de format supplémentaire. La
proposition A/B/C de 16-MULTIFORMAT a ensuite été soumise au Décideur. Le
parcours d’upload du chat reste limité à `.md` selon les faits observés au HEAD
audité `ee990535e039135cc0065136a71e3e4028ae9310`.

**Décision(s)** :
1. Retenir l’option A et approuver pour une réalisation future un premier
   palier dont l’allowlist fonctionnelle exacte est `.md`, `.txt`, `.csv`,
   `.json` et `.sql`. Les options B et C ne sont pas retenues pour ce palier,
   sans être définitivement interdites.
2. Approuver la lecture structurée de `.csv` et `.json`; lire `.md`, `.txt` et
   `.sql` comme texte seulement. Aucun contenu n’est exécuté; `.sql` est une
   exception explicite à l’exclusion des autres fichiers de code/configuration,
   et reste une source textuelle.
3. Exclure de ce premier palier le PDF, les formats bureautiques, les autres
   fichiers de code/configuration (y compris `.py`), `Dockerfile`, les images
   et l’OCR. Ces formats ne sont pas déclarés définitivement interdits; ils
   ne font pas partie du périmètre fonctionnel approuvé ici.
4. Laisser la version cible à déterminer. La proposition V4 de `OBJECTIF.md`
   est un contexte examiné, pas un rattachement approuvé ni une dépendance.
5. Limiter le présent GO à la consignation documentaire. Il n’autorise ni le
   cadrage technique B ni l’implémentation; un GO distinct est requis avant
   d’ouvrir B ou de modifier l’application.
6. La décision #134 continue de s’appliquer, notamment pour le traitement
   local, le contenu non fiable, l’absence d’exécution, les permissions
   applicatives, la validation côté serveur et les refus/résultats partiels
   visibles. Aucun extracteur, paquet, seuil ou choix de stockage n’est décidé.

**Conséquences** : les cinq formats sont approuvés comme périmètre fonctionnel
futur, mais `.md` demeure le seul format actuellement disponible par l’upload
du chat et le bouton reste inchangé. La version n’est pas attribuée; le
cadrage technique et toute implémentation attendent un GO distinct. 135 décisions.

## [2026-11-25] Arbitrage des conditions techniques multiformat

**Contexte** : les décisions #134 et #135 fixent les invariants de sécurité et
le périmètre fonctionnel futur `.md`, `.txt`, `.csv`, `.json`, `.sql`. La
proposition de cadrage technique B a présenté cinq recommandations; le
Décideur a répondu « oui » aux cinq le 2026-11-25. L’upload du chat reste
limité à `.md`.

**Décision(s)** :
1. `.sql` reste réservé aux administrateurs pour la première implémentation,
   selon la classification actuelle. Aucune ouverture aux comptes `user` n’est
   approuvée; toute ouverture ultérieure requiert une décision explicite.
2. Pour CSV, la première ligne logique non vide est l’en-tête. Les séparateurs
   candidats sont virgule, point-virgule et tabulation; une ambiguïté doit
   entraîner un refus avec une erreur explicite. Le mode sans en-tête est hors
   du premier palier et pourra être réexaminé ultérieurement.
3. JSON reste dans l’allowlist approuvée. Son acceptation en implémentation est
   conditionnée à des tests adverses démontrant que profondeur et nombre de
   nœuds sont contrôlés avant `json.loads`, y compris avec chaînes et
   échappements. Si cette démonstration échoue, revenir à l’arbitrage; ne pas
   retirer JSON silencieusement.
4. Valider en premier le worker pour CSV et JSON, y compris son packaging sur
   Windows, Linux et macOS. S’il échoue, des bornes sans délai ni limite mémoire
   dures ne sont acceptables qu’après une décision explicite du Décideur. Le
   worker n’est pas un sandbox. Le délai candidat de 5 s et les seuils CSV/JSON
   restent à mesurer; aucune limite mémoire portable n’est promise.
5. Garder un document actif par conversation et l’original temporaire, nettoyé
   après succès comme après erreur. Aucune purge n’est garantie pour les
   sauvegardes, les messages déjà écrits ou les pages SQLite libres.
6. Maintenir l’allowlist `.md`, `.txt`, `.csv`, `.json`, `.sql`, la version
   cible à déterminer, l’upload actuel `.md` seulement et le libellé actuel du
   bouton. Les étapes A et B sont terminées et arbitrées; C, D et E ne sont pas
   commencées. L’implémentation C requiert un GO distinct.

**Conséquences** : les conditions de preuve du pré-scan JSON, de validation
multiplateforme du worker et de mesure des seuils restent à satisfaire pendant
C avant d’annoncer ces capacités. Aucun extracteur, paquet ou seuil numérique
n’est choisi par cette décision. Les décisions #134 et #135 continuent de
s’appliquer. 136 décisions.

## [2026-11-27] Développement Windows d'abord pour le multiformat

**Contexte** : Seul un poste Windows est disponible. La sonde C0A-3
(SHA-256 9251e6a6742a161031a7956652c56c3715a194c93a02b55c2e0ac8d0b1d8e169)
est validée sous Windows. Les retours C0b Linux et macOS ne peuvent pas
être obtenus pour l'instant. La distribution source du projet prend en
charge Windows, Linux et macOS. Les décisions #134, #135 et #136 restent
en vigueur.

**Décision(s)** :
1. Le chantier 16-MULTIFORMAT se poursuit sous Windows. C0b Linux/macOS
   est reporté jusqu'à ce que le projet soit disponible sur un poste
   Linux ou macOS.
2. C1 et C2 n'attendent pas C0b. C3 et C4 peuvent être développés sous
   Windows, mais leurs preuves multiplateformes restent à produire.
3. Tant que C0b n'est pas validé pour une plateforme, les formats CSV et
   JSON, qui dépendent du worker, ne sont pas activés sur cette
   plateforme. Le bouton de joindre un fichier ne propose que les formats
   réellement disponibles sur la machine. Aucun format n'est annoncé dans
   les README avant sa vérification.
4. Le report n'est pas une validation : aucun résultat Linux ou macOS
   n'est présumé. C0b devient un verrou avant livraison et clôture
   (étape E) pour ces plateformes.
5. Les choix d'architecture du worker restent à arbitrer en C3. Le
   critère de portabilité est à considérer, notamment un module dédié
   lancé par subprocess et un envoi borné par le délai.

**Conséquences** : le Décideur peut avancer avec le matériel disponible.
Le risque d'une divergence POSIX est assumé et borné par l'activation par
plateforme. Les documents indiquent « C0b reporté (décision #137) »
au lieu de « en attente du Décideur ».

## [2026-11-27] Arbitrage du découpage C1–C4 du multiformat

**Contexte** : la proposition de découpage C1–C4 figure dans
PHASE16-RESTE.md. Elle s'appuie sur les mesures synthétiques de la sonde
C0A-3 (SHA-256 9251e6a6742a161031a7956652c56c3715a194c93a02b55c2e0ac8d0b1d8e169),
qui ne représentent ni le serveur ni un worker de production. Les
décisions #134 à #137 restent en vigueur. Le Décideur a accepté les cinq
recommandations d'arbitrage.

**Décision(s)** :
1. Architecture du worker (C3) : l'orientation est un module dédié lancé
   par subprocess. L'option spawn depuis le serveur n'est retenue que si
   une mesure sur le protocole réel la justifie. Le dispatch figé doit
   quitter avant les imports lourds.
2. Le délai couvre toute la durée (envoi, analyse, réponse, terminaison).
   Un test avec un enfant qui ne lit pas est obligatoire.
3. Plafonds CSV candidats conservés : 5 000 lignes, 100 colonnes,
   20 000 cellules, champ de 64 KiB. Le comptage précède l'analyse. Chaque
   frontière est testée à la valeur exacte et à +1. Les plafonds restent
   révisables si les mesures du protocole réel l'exigent.
4. Les capacités par plateforme sont décidées et refusées côté serveur.
   Le client les affiche seulement et ne constitue pas une barrière.
5. En C4, les JSON décodés rejettent NUL, les contrôles C0 hors
   TAB/CR/LF, DEL, C1 et les substituts isolés. Les tests adverses sont
   écrits avant le code.

**Conséquences** : le lot C1 peut être demandé sous Windows par un GO
distinct. Points ouverts, non tranchés : (a) livraison de .txt et .sql
sur Linux et macOS, qui ne dépendent pas du worker; (b) budget de contexte
des documents (24 064 tokens par slot dans les logs du serveur local) et
mode de découpage ou de troncature des CSV et JSON. Aucun format n'est
annoncé avant sa vérification.

## [2026-11-27] Texte simple multiplateforme et stratégie de contexte

**Contexte** : la décision #138 laissait deux points ouverts. Les logs du
serveur local indiquent 24 064 tokens par slot. Un fichier de 256 Ko
dépasse donc largement ce contexte. Le Décideur a tranché les deux points.

**Décision(s)** :
1. Les formats .txt et .sql ne dépendent pas du worker. Leur livraison sur
   Linux et macOS n'attend pas C0b : #137 ne bloque que CSV et JSON. Les
   règles de droits de #135 et #136 restent inchangées.
2. Option C pour le contexte. Un petit fichier (environ 6 000 tokens ou
   moins) est injecté en entier. Au-delà, une fiche toujours présente
   (environ 1 000 tokens : nom, format, taille, lignes et colonnes, noms
   et types, quelques lignes d'exemple, statistiques simples calculées par
   le parseur) est accompagnée de segments retrouvés selon la question.
3. Segments CSV : de 3 à 10 lignes (environ 500 à 1 000 tokens), l'en-tête
   étant répété dans chaque segment. Segments JSON : un élément de premier
   niveau, préfixé de son chemin JSON Pointer; un élément trop gros est
   découpé par enfants en gardant le chemin.
4. Budget de départ, révisable après mesure sur le protocole réel : 6 à 9
   segments (environ 8 000 tokens), la fiche en plus, et au moins 12 000
   tokens laissés à la conversation et à la réponse.
5. L'interface indique « analyse partielle : N segments sur M consultés ».
   Aucune troncature silencieuse.
6. Le modèle n'écrit ni n'exécute de code (SQL, pandas) sur les fichiers.

**Conséquences** : C2 spécifie la fiche, les segments et leurs tests.
L'étape D affiche l'indication d'analyse partielle. Il reste à vérifier en
C2 que l'index FTS5 existant convient à ces segments. Les valeurs chiffrées
ne sont pas verrouillées avant mesure. Aucun format n'est annoncé avant sa
vérification.

## [2026-11-28] Profils de génération par modèle (décision #140)

**Contexte** : le 2026-11-28, 36 appels ont été mesurés sur
Ornith-1.5-9B-Q4_K_M, build `b1789468725-0177dcc73`. Avec la réflexion par
défaut, 6/12 complétions dépassent 2 048 tokens, la durée atteint 203 s et
deux appels terminent à 8 192 tokens avec `finish_reason=length`. Avec la
réflexion désactivée, les 12/12 appels terminent par `stop` et le contenu
atteint 3 091 tokens. `reasoning_effort` est ignoré par ce template. La
décision du 2026-11-13 « pas de toggle UI », fondée sur un modèle qui
ignorait ce réglage, ne vaut donc pas pour tous les modèles.

**Décision(s)** :
1. Définir les profils dans `model_profiles` de
   `dev/tools/llamafile_config.json`, indexés par nom de fichier GGUF. Garder
   l'allowlist `allowed_models` sous forme de chemins, sans la remplacer.
2. Le profil Ornith est `context_budget_tokens=16000`,
   `max_response_tokens=4096` et `thinking_toggle=true`. En conversation avec
   document, transmettre `chat_template_kwargs={"enable_thinking": false}`
   seulement pour un profil qui déclare cette capacité.
3. Les modèles sans profil conservent les valeurs historiques : budget de
   contexte de 8 000 tokens et plafond de réponse de 2 048 tokens, sans
   `chat_template_kwargs`. Les profils qui ne prennent pas en charge le
   réglage de réflexion n'en reçoivent pas non plus.
4. Calculer l'historique comme budget de contexte moins plafond de réponse et
   tokens fixes; refuser la requête si le résultat est négatif.
5. Ne pas utiliser `reasoning_effort` ni modifier le runtime llamafile.

**Conséquences** : le verdict du 2026-11-13 est remplacé par une capacité
configurée et mesurée par modèle; les conversations sans document gardent leur
comportement. Le budget Ornith est provisoire et pourra être révisé avec de
nouvelles mesures. 140 décisions.

## [2026-11-29] Journal de requêtes V14 sans texte conversationnel (décision #141)

**Contexte** : les incidents d'inférence nécessitent des métadonnées de
diagnostic supplémentaires, sans persister le contenu des conversations ou
des documents. La table `inference_metrics` existe depuis la V5 et conserve
déjà l'identité du modèle depuis la V8.

**Décision(s)** :
1. Ajouter par migration V14 idempotente huit colonnes NULLables à
   `inference_metrics`; les anciennes lignes restent inchangées et lisent
   `NULL` pour ces champs.
2. Limiter `finish_reason` à `stop`, `length`, `content_filter`, `tool_calls`
   et `function_call`; limiter `error_category` à `timeout`, `connection` et
   `http`. Ne stocker que des compteurs ou indicateurs pour les autres champs.
3. Conserver les statuts historiques `ok`, `error` et `timeout`; un échec de
   réponse vide est `error`, une interruption est signalée par
   `interrupted=1`, et une boucle suspectée par un indicateur `0`/`1`.
4. Exposer ces champs non conversationnels dans la lecture authentifiée des
   logs, sans modifier le payload envoyé au modèle ni le frontend.

**Conséquences** : les paramètres transmis, la fin de génération, les
indicateurs de réponse et les catégories d'erreur deviennent consultables;
aucun texte utilisateur, documentaire, mot de passe, jeton ou contenu généré
n'est ajouté aux métriques. La migration est additive et préserve les lignes
existantes.

## [2026-11-29] Demander l'usage des tokens sur les flux (décision #142)

**Contexte** : depuis la migration V14, les métriques savent conserver les
compteurs de tokens. Le runtime local ne les transmet pas dans les fragments
SSE sans `stream_options`; une sonde directe a confirmé que
`include_usage=true` ajoute un fragment `usage` avant `[DONE]`.

**Décision(s)** :
1. Ajouter `stream_options={"include_usage": true}` uniquement aux requêtes
   en flux; les requêtes JSON sans flux gardent leur payload actuel.
2. Lire l'objet `usage` indépendamment de `choices`, sans l'ajouter au texte
   rendu ou sauvegardé. Les compteurs absents ou invalides restent `NULL`.
3. Ne pas ajouter de retry, de fallback ni modifier le comportement du chat.

**Conséquences** : les compteurs sont renseignés pour les flux lorsque
llamafile fournit l'événement `usage`; les réponses, messages persistés et
marqueurs d'interruption restent inchangés. Les runtimes qui n'émettent pas
cet événement continuent de produire des compteurs `NULL`.

## [2026-11-29] Métriques de raisonnement et document V15 (décision #143)

**Contexte** : le diagnostic V14 ne distinguait pas une réponse interrompue
du `finish_reason=stop` reçu juste avant la déconnexion, et ne précisait ni la
longueur du raisonnement ni la présence d'un contexte documentaire. Ces
informations sont utiles sans conserver le raisonnement ou le document.

**Décision(s)** :
1. Ajouter par migration V15 idempotente les colonnes NULLables
   `reasoning_chars INTEGER` et `has_document INTEGER` à `inference_metrics`.
2. Enregistrer uniquement le nombre de caractères des fragments
   `reasoning_content`; utiliser `0` quand aucun caractère de raisonnement
   n'est reçu et `NULL` quand l'information est inconnue ou que la ligne est
   ancienne.
3. Enregistrer `has_document` comme `0`/`1` selon la présence d'un document,
   sans son contenu ni son nom.
4. Mettre `finish_reason` à `NULL` si le client se déconnecte pendant le flux,
   même si le dernier fragment observé indiquait `stop`; conserver le partiel
   et son marqueur d'interruption.

**Conséquences** : le journal distingue les réponses interrompues, compte les
caractères de raisonnement et indique la présence d'un document sans stocker
de texte. La migration n'altère ni les lignes existantes ni les autres tables.

## [2026-12-01] Surcharge locale des profils de modèle (décision #144)

**Contexte** : la décision #140 place les profils par modèle dans le manifeste
versionné `dev/tools/llamafile_config.json`. Le Décideur souhaite conserver ses
réglages personnels sans changer ce manifeste ni les valeurs distribuées.

**Décision(s)** :
1. Lire `llamafile_config.local.json` depuis le dossier de données de
   l'installation : `citadelle_data/` en source et
   `<dossier utilisateur>/citadelle_data/` en version gelée.
2. Fusionner seulement `model_profiles`, par nom de modèle puis par clé.
   Une valeur locale valide remplace sa valeur par défaut; les assets du
   manifeste ne sont jamais surchargeables.
3. Ignorer une clé locale inconnue ou invalide avec un avertissement; accepter
   un nouveau profil uniquement si ses trois clés reconnues sont valides.
   Ignorer un fichier local absent; si le fichier ou sa structure est invalide,
   avertir et utiliser les profils versionnés.
4. Ne jamais modifier les deux fichiers de configuration au chargement.
   Le bootstrap continue de lire le seul manifeste versionné.

**Conséquences** : les préférences locales sont persistées hors du manifeste,
ignorées par Git et exclues de l'archive source-only avec le répertoire
`citadelle_data/`. Les valeurs par défaut distribuées restent inchangées.

## [2026-12-09] Clôture du sujet « rôles en cartes » — non-implémentation

**Contexte** : Les GO de mesure `DEV-ROLES-MEASURE-V1` et `DEV-DOC-ETAT-V1` ont établi que les rôles en cartes n’ont aucun support documentaire ni schéma de session. Leur valeur utilisateur reste incertaine au regard du coût de conception (migration de `sessions`, cycle de vie et budget de contexte).

**Décision(s)** :
1. **Décision 145** : ne pas implémenter les rôles en cartes. Motif : valeur utilisateur incertaine, coût de conception disproportionné au regard du besoin exprimé (« l’utilisateur demandera ce qu’il voudra et le modèle fera de son mieux »).
2. D2 (rôle actif par session) et D3 (mode de stockage) sont sans objet. La migration de `sessions` est sans objet. Le budget de contexte avec rôle ajouté est sans objet; la dette existante reste inchangée et n’est pas aggravée. L’alignement OBJECTIF/ETAT sur les rôles est sans objet.
3. D4 (devenir d’AIWorkflow) reste ouverte, non bloquante.

**Conséquences** : le sujet « rôles en cartes » est clos, sauf demande explicite ultérieure du propriétaire. Les sujets réels restants, sans engagement de GO, sont l’alignement documentaire AIWorkflow / fichiers chat, C2–C4 multiformat, la dette technique (Ruff, tokenizer, logs) et l’audit de l’acteur authentifié. Le push `953428e..1299dca` et le constat sur le `KeyError` du 29 novembre sont consignés dans l’entrée de session correspondante de `JOURNALDEBORD.md`; la vérification ciblée n’a retrouvé aucune mention de `KeyError` dans le journal de bord pour cette date.

## [2026-12-13] Règle 18 — Tests associés aux fichiers modifiés

**Contexte** : l'item `16-AGENTS-RULES-18` de TODO.md demande de formaliser
l'obligation de maintenir les tests associés aux fichiers modifiés par un GO.

**Décision(s)** :
1. À chaque modification d'un fichier couvert par un test automatisé, mettre
   à jour le ou les tests associés dans le même GO afin qu'ils reflètent le
   contrat résultant, puis exécuter les tests ciblés.
2. Si le changement introduit un comportement non couvert, créer le test
   associé dans le même GO. Une modification limitée à la documentation ou
   aux commentaires sans effet comportemental ne nécessite pas de test.
3. Si le périmètre du GO empêche la mise à jour ou l'exécution d'un test
   nécessaire, le signaler et demander un GO distinct; ne pas présenter la
   vérification comme faite.

**Conséquences** : la règle 18 est ajoutée à AGENTS.md et synchronisée dans
`.github/agents/rules/review-simplify-verif.instructions.md`. Les compteurs
d'AGENTS.md indiquent désormais 146 décisions. L'item TODO reste non coché dans
ce GO; aucun comportement produit n'est modifié.

## [2026-12-20] Audit Ponytail : corrections et suites séparées

**Contexte** : l'audit Ponytail a relevé sept constats. Le rapport d'audit
et le bilan comparatif du GO #3 ne sont pas versionnés. Les corrections
sont détaillées dans [le journal des modifications](../dev/docs/JOURNALDESMODIFS.md).

**Décisions** :

- `e409df7` : isoler le miroir du modèle dans les tests E2E.
- `9904bc0` : réunir les trois lecteurs du corps POST en un seul helper
  et empêcher le relais llamafile de relire le corps déjà consommé.
- `2b3740b` : augmenter le plafond JSON à 48 512 octets sans changer la
  limite de 4 000 caractères du texte.
- `d3fe82c` : limiter le ZIP utilisateur aux fichiers explicitement autorisés.
- `ab71041` : arrêter le moteur si le démarrage échoue avant `app_ready`.
- `2af1c36` : rediriger les mocks de l'API workflow vers
  `workflow_runner.run_workflow_by_name`.
- Q1 : traiter les 11 échecs préexistants reproduits au GO #3 dans un
  chantier « dette tests » séparé.
- Conserver l'alias `login_server.run_workflow_by_name`, sans appelant
  identifié hors tests, et reporter sa suppression à un lot séparé.

**Conséquences** : les 60 tests ciblés des six commits d'audit passent en
copies jetables ; le miroir réel garde la même empreinte. La suite
complète n'a pas été rejouée au GO #4.3. Cette entrée constitue le commit 7
de la session (commit 0 = `c80c9cb` préexistant, commits 1–6 = audit
Ponytail). Le commit `c80c9cb` reste hors audit : il regroupe les
modifications préexistantes de `test_chat_documents.py` (mocks redirigés
vers `chat` et `settings`) et de `test_chat_streaming.py` (mocks redirigés
vers `chat` et `citadelle_memory`), déjà présentes dans le working tree
avant le début de l'audit Ponytail.
## [2026-12-20] Fallback en cascade des modèles au démarrage

**Contexte** : après la clôture de l'audit Ponytail au commit `b76136e`,
l'analyse du GO Phase X a identifié un défaut de conception : si le modèle
Qwen4-35B sélectionné échouait, l'ancien fallback ne tentait qu'un retour
vers le modèle précédent. Si celui-ci échouait aussi, le modèle par défaut
fourni n'était pas essayé. Le fallback était à un seul niveau, sans cascade
ni relance vers le candidat suivant.

**Décision(s)** :

1. Remplacer le fallback à un seul niveau par une cascade ordonnée : modèle
   sélectionné → modèle précédent → défaut fourni Qwen3-4B.
2. Limiter la cascade à trois candidats et arrêter après le premier succès ou
   après l'échec de tous les candidats; ne pas relancer en boucle.
3. À chaque succès, synchroniser le miroir et `current_model_path` sans
   modifier `previous_model_path`, afin de préserver le retour arrière manuel.
4. Capturer les erreurs moteur dans `dist/engine.log` avec `--log-file` et
   préserver `CREATE_NEW_CONSOLE`.
5. Laisser `admin.py` intact.

**Conséquences** : le démarrage nominal ne lance que le premier candidat
lorsqu'il réussit; les suivants ne sont pas essayés. La cascade ne se poursuit
qu'en cas d'échec du candidat en cours. La validation ciblée en copie jetable
a donné 47 PASS et un échec toléré de `test_v7_is_idempotent`.
`previous_model_path` reste utilisable pour un retour arrière manuel.

## [2026-12-28] Modèle par défaut Qwen3.5-2B avec calibration GPU/RAM

**Contexte** : le modèle par défaut Qwen3-4B (2,4 Go) est inadapté aux machines sans GPU avec 4 Go de RAM. Le chargement échoue ou est trop lent. Un modèle plus léger (Qwen3.5-2B, 1,28 Go) a été testé et validé comme bon candidat.

**Décision(s)** :

1. Remplacer le modèle par défaut Qwen3-4B par Qwen3.5-2B dans settings.py, model_health.py, citadelle_memory.py et lancer.py.
2. Ajouter detect_gpu_available() et detect_ram_gb() dans settings.py pour détecter l'environnement.
3. Ajouter get_default_model_for_env() qui sélectionne Qwen3-4B si GPU et ≥ 6 Go RAM, sinon Qwen3.5-2B.
4. Intégrer la sélection dans get_default_model() de lancer.py et extract_model_name() de settings.py.

**Conséquences** : le démarrage nominal utilise Qwen3.5-2B sur les machines sans GPU. Les machines avec GPU et ≥ 6 Go RAM utilisent Qwen3-4B. L'admin peut toujours changer le modèle manuellement via /settings.
