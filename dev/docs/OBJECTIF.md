## 1. Produit livré à l'utilisateur

Le produit livré comprend :

- le runtime llamafile-thin universel 0.10.6, téléchargé dans `dist/` et
  nommé selon l'OS (`llamafile.exe`, `llamafile-linux` ou
  `llamafile-macos`) ;
- le modèle GGUF externe Qwen3-4B Q4_K_M, téléchargé dans
  `dev/tools/vendor/llamafile/` ;
- un proxy Python local (`login_server.py`) et un webchat.

La distribution est une archive ZIP autonome, sans Git ni binaire intégré.
Elle prend en charge Windows, Linux et macOS. L'utilisateur l'extrait, lance
`install.bat`/`lancer.bat`, `install.sh`/`lancer.sh` ou
`install.command`/`lancer.command` selon son OS. Le navigateur ouvre le
webchat sur `http://localhost:8081`.

La release GitHub `v0.1.0` a été supprimée. La release GitHub
`v3-distribution` existe pour l'archive source-only. TODO.md prévoit
distinctement la publication de `v3.1.0`, avec l'EXE Windows et l'archive
source-only, après validation du Décideur.

## 2. Public cible

Utilisateur non-technique souhaitant une IA locale. L'interface livrée est un
webchat local servi par le proxy Python.

## 3. Contrainte d'exécution

Python 3.10+ requis chez l'utilisateur : OUI (bootstrap et proxy).
Réseau requis au premier lancement : OUI (runtime et GGUF téléchargés).
Réseau requis après installation : NON ; les services communiquent en local.
Parcours d'installation automatisé : Windows 10+, Linux et macOS avec Python
3.10+ et les wrappers natifs `.bat`, `.sh` et `.command`. Le runtime upstream
est un asset thin universel unique; les destinations sont adaptées à chaque OS.
L'accès web contrôlé mentionné comme option dans TODO.md reste non arbitré; il
ne modifie pas la promesse de fonctionnement hors ligne après installation.

## 4. Rapport à llamafile upstream (mozilla-ai/llamafile)

llamafile est le runtime d'inférence. Le bootstrap télécharge le runtime
llamafile-thin 0.10.6 depuis la release upstream mozilla-ai/llamafile et le
GGUF séparément depuis Hugging Face. Aucun assemblage par `zipalign` n'est
effectué sur le parcours utilisateur.

## 5. Famille de produit visée

Famille 2 : application Python avec runtime external, distribuée dans une
archive ZIP autonome sans Git ni binaires pré-téléchargés.

Dans ce document, **distribution V3** désigne l'archive ZIP et son parcours
utilisateur. Les numéros **V3.0**, **V3.1** et **V3.2** désignent les versions
du périmètre d'authentification et d'administration, pas les versions de
l'archive.

## 6. Périmètre et non-objectifs

- Distribution V3 — Phase 13 (décision #71) : Windows, Linux et macOS avec
  runtime llamafile universel et wrappers natifs.
- Authentification V3.0 : login local et webchat, sans routes d'administration.
- Authentification V3.1 : routes d'administration, HTTPS, CSRF et rate limiting.
- Authentification V3.2 : multi-admin.
- V2+ : détection GPU.
- AIWorkflow (livré en Phase 16) : orchestration Python où le code gère les
  étapes des workflows `analyse_md`, `analyse_pdf` et `analyse_sql`. Le POC
  Graphify est KO; Graphify n'est pas intégré.
- Fichiers du chat : premier incrément `.md` livré en Phase 16, avec un
  document par conversation, distinct d'AIWorkflow; règles fonctionnelles
  validées par la décision #128 et choix techniques et première implémentation
  consignés par la décision #129. Les formats autres que `.md` restent des
  évolutions distinctes dans 16-MULTIFORMAT.
- Pas de tool calling, d'agent PC ni de modification du code C++ de
  llamafile dans le périmètre V3 actuel.
- La compatibilité de la proposition 14-PERSONA-NEXXUS-V2 de TODO.md (outils
  de lecture de fichiers) avec ces non-objectifs et sa version cible restent à
  arbitrer; elle n'est pas déclarée livrée.

## 7. Décisions dérivées

- v1 = distribution external : runtime préconstruit, GGUF téléchargé séparément,
  proxy Python local et webchat.
- Le runtime llamafile-thin et le modèle GGUF sont téléchargés et vérifiés par
  checksum lors de l'installation ; ils sont ensuite utilisés hors ligne.
- Le parcours utilisateur est : extraction de l'archive, installateur natif,
  puis lanceur natif correspondant à Windows, Linux ou macOS.
- Python est requis pour l'installation et le proxy.
- L'administration web est reportée en V3.1 ; le multi-admin en V3.2.
- Décision #145 : ne pas implémenter les rôles en cartes. D2 (rôle actif par
  session), D3 (mode de stockage), la migration `sessions`, le budget de
  contexte avec rôle et l'alignement OBJECTIF/ETAT sur les rôles sont sans
  objet. D4 (devenir d'AIWorkflow) reste ouverte, non bloquante.
