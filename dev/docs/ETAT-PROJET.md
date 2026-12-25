# État du projet La Citadelle

**Mis à jour** : 2026-12-09

**Dernier commit de code audité** : `6e8ef08` (audit SQL v12; cette mise à
jour documentaire ne réalise pas de nouvel audit de code).

Ce point de reprise décrit l'état documenté au 2026-12-09 après la décision
#145 et le push `1299dca..770e5fe`. Les livrables centraux AIWorkflow, premier
incrément Fichiers Chat, audit SQL et V3.1 de la Phase 16 restent clôturés. Les
autres tâches restent des reports actifs; les limites non mesurées en live
sont signalées. Aucun chemin absolu de DB ou de modèle local n’est publié ici.

## Résumé

La Citadelle est une application de chat IA locale destinée à un public
non-technique. L'archive source fournit les wrappers natifs; le bootstrap
télécharge le runtime llamafile-thin et le modèle GGUF séparément. Le webchat
communique avec le proxy Python local, qui relaie les requêtes vers llamafile
et conserve les données applicatives dans SQLite. Voir [README.md](../../README.md),
[OBJECTIF.md](./OBJECTIF.md) et [ARCHITECTURE.md](./ARCHITECTURE.md).

## Modèles

| Catégorie | État au 2026-11-23 | Source / limite |
|---|---|---|
| Runtime distribué | `llamafile-thin`, téléchargé séparément du GGUF. | [llamafile_config.json](../tools/llamafile_config.json) le déclare requis; le téléchargement réel n'a pas été testé dans ce GO. |
| Modèle distribué | Qwen3-4B Q4_K_M est l'asset GGUF requis au bootstrap; il n'est pas incorporé au binaire llamafile. | [llamafile_config.json](../tools/llamafile_config.json) et [BOOTSTRAP_CONTRACT.md](../tools/BOOTSTRAP_CONTRACT.md). |
| Modèles locaux autorisés | La whitelist SQLite lue en mode `ro` contient Ornith-1.5-9B, Qwen3.5-9B et le Qwen3-4B intégré. Les trois fichiers existaient lors du relevé. | Mesure de ce GO; les chemins machine-locaux ne sont pas reproduits. |
| Modèle actif enregistré | `current_model_path` pointe vers Ornith-1.5-9B. `previous_model_path` pointe vers le Qwen3-4B intégré. | Réglages SQLite lus en mode `ro` pendant ce GO. Cela ne prouve pas quel GGUF est actuellement chargé en mémoire. |
| Défaut / recommandation | Le lanceur choisit Ornith si son fichier est présent et explicitement whitelisté; sinon il retourne au Qwen3-4B intégré. Ornith est le modèle retenu après tests manuels d'environ vingt modèles par le Décideur (champion, 5/5, voir [MODELES-TESTES.md](./MODELES-TESTES.md)). Qwen3-4B reste le modèle intégré de fallback. L'API et l'UI exposent cette recommandation sans forcer le chargement. | [lancer.py](../tools/lancer.py#L67), [model_health.py](../tools/model_health.py#L19), [login_server.py](../tools/login_server.py#L726). |
| Modèle effectivement chargé | Non vérifié dans le GO 18. Le GO 17 avait observé Ornith sur `/v1/models` le 2026-11-23; cette observation antérieure ne remplace pas un contrôle live dans le présent GO. | Historique du GO 17; aucun serveur n'a été interrogé ou lancé dans ce GO. |

La batterie stricte rapportée le 2026-11-23 donne Ornith 4/7, Qwen3.5 5/7,
Granite 3/7 et Qwen3-4B 3/7 dans la reclassification stricte. Une entrée
antérieure du même journal donne Qwen3-4B à 4/7; les sorties brutes ne sont
pas archivées dans le dépôt. Ces scores sont historiques, non rejoués dans ce
GO, et ne sont pas comparables aux notes sur cinq critères de
[MODELES-TESTES.md](./MODELES-TESTES.md).

Après les tests manuels du Décideur (environ vingt modèles testés), Ornith-1.5-9B
est le modèle retenu (champion, 5/5), Qwen3.5-9B est co-champion ex-aequo (5/5),
et Qwen3-4B reste le modèle intégré par défaut/fallback. Ces résultats sont
consignés dans [MODELES-TESTES.md](./MODELES-TESTES.md).

## Tests et décisions

- **Dernière suite complète enregistrée** : 460 tests au GO
  DEV-CONFIG-LOCAL-2 du 2026-12-01; non rejouée dans ce GO. D3 avait enregistré
  `418 passed in 108.58s`;
  D2 `411 passed in 141.68s`; D `409 passed in 112.56s`.
- **Décisions datées** : 145 entrées, dernier titre #145 daté du 2026-12-09,
  comptées dans [.memory/decisions.md](../../.memory/decisions.md). Le
  comptage est calculé sur les titres `## [AAAA-MM-JJ]`; les décisions #134 et #135
  cadrent les invariants et l’arbitrage fonctionnel; #136 arbitre les
  conditions techniques, #137 autorise la poursuite Windows-first, #138
  arbitre les lots C1–C4, #139 tranche les formats texte POSIX et l’option C
  de contexte, et #140 définit les profils de génération par modèle. La
  décision #145 clôt le sujet des rôles en cartes : D2 et D3 sont sans objet;
  D4 reste ouverte, non bloquante.
- **Profil de génération** : Ornith utilise 16 000 tokens de contexte,
  4 096 tokens de réponse et désactive la réflexion en chat documentaire.
  Les modèles sans profil conservent le budget et le plafond historiques.
  Configuration dans `dev/tools/llamafile_config.json`.
- **Décision modèle précédente** : Ornith recommandé s'il est local et
  whitelisté; Qwen3-4B reste le modèle intégré de fallback; Qwen3.5 reste local;
  Granite est retiré de la whitelist ([decisions.md](../../.memory/decisions.md#L2882)).

## Services et parcours

| Composant | Configuration observée dans le code | État runtime dans ce GO |
|---|---|---|
| llamafile | API locale sur `127.0.0.1:8080`. | Non vérifié. |
| Proxy web Python | `HTTPServer` sur `127.0.0.1:8081`; authentification, webchat, API et relais vers llamafile. | Non vérifié. |
| Données | Le code inclut le stockage documentaire v11 et l’audit des suppressions v12; `old_data` omet le contenu documentaire. | La DB a été restaurée depuis le backup du test; v12 sera réappliquée au prochain démarrage. |

Références : [lancer.py](../tools/lancer.py#L42), [login_server.py](../tools/login_server.py#L86),
[ARCHITECTURE.md](./ARCHITECTURE.md).

## Fonctions livrées, propositions et limites

- AIWorkflow est présent dans le code sous forme de workflows Python
  `analyse_md`, `analyse_pdf` et `analyse_sql`. Les chemins sont limités à des
  répertoires du projet et le workflow SQL n'accepte que `SELECT`
  ([workflow_runner.py](../tools/workflow_runner.py#L23),
  [ARCHITECTURE.md](./ARCHITECTURE.md#L269)).
- AIWorkflow est livré en Phase 16; le POC Graphify est KO et Graphify n'est
  pas intégré. L'alignement avec [OBJECTIF.md](./OBJECTIF.md) ne présente donc
  plus Graphify comme une fonctionnalité livrée.
- Le premier incrément de fichiers du chat accepte un `.md` attaché à une
  conversation, conserve le texte extrait par propriétaire et permet le suivi
  après rechargement. Les limites de contexte sont estimées; aucun benchmark
  ni test live de modèle n’a été exécuté dans le GO 25
  ([SPEC-FICHIERS-CHAT.md](./SPEC-FICHIERS-CHAT.md),
  [décision #129](../../.memory/decisions.md#L2941)). Le test live a ensuite
  vérifié le parcours et les limites. Le premier incrément `.md` est livré et
  sa clôture est consignée par la décision #132; les formats supplémentaires
  restent dans 16-MULTIFORMAT.
- `16-MULTIFORMAT` reste ouvert après arbitrages A/B et décisions #137–#139.
  C1, D, D2 et D3 sont livrés sous Windows : les capacités authentifiées
  alimentent le bouton et l’attribut `accept`; `user` reçoit `.md`/`.txt`,
  `admin` aussi `.sql`. D2 rappelle le fichier actif et vérifie le format avant
  l’upload. D3 traite `finish_reason=length`, signale les réponses coupées et
  réserve 2 048 tokens à la réponse documentaire dans le budget estimé de 8 000.
  Le serveur reste l’autorité. Linux/macOS ne reçoivent que `.md` tant que le
  drapeau explicite est désactivé. C0b Linux/macOS reste reporté, sans résultat
  présumé; CSV/JSON attendent C0b. #139 permet `.txt`/`.sql` POSIX après
  vérification propre. C2/C3/C4 sont implémentés et testés sous Windows :
  parseurs structurés, locators FTS5, worker borné, dispatch gelé et contrôles
  JSON décodés. Build one-file et smoke du mode worker réussis avec PyInstaller
  6.22.3 de `.venv`, dans un dossier temporaire; l’EXE release n’a pas été écrasé.
  Le démarrage complet de l’app n’a pas été vérifié. Les capacités CSV/JSON
  restent désactivées; C0b Linux/macOS reste à vérifier. Le plafond documentaire
  courant reste 1 500 tokens; les budgets candidats #139 ne sont pas recalibrés.
  `.md`, `.txt`, `.csv`, `.json` et `.sql` sont approuvés comme périmètre futur;
  CSV/JSON seront lus structurellement et Markdown/TXT/SQL comme texte non
  exécuté. L’option C de contexte est retenue avec valeurs de départ révisables;
  C2 a vérifié l’adéquation de FTS5 aux segments sous Windows. Les README n'annoncent
  aucun format non vérifié. Aucun paquet, schéma ni dépendance n’est ajouté; la
  version cible reste à déterminer; le prochain GO est à choisir.
  Voir
  [BACKLOG 16-MULTIFORMAT](./BACKLOG.md#16-multiformat),
  [décision #135](../../.memory/decisions.md#2026-11-25-arbitrage-fonctionnel-du-premier-palier-multiformat),
  [décision #136](../../.memory/decisions.md#2026-11-25-arbitrage-des-conditions-techniques-multiformat) et
  [invariants #134](../../.memory/decisions.md#2026-11-24-cadrage-documentaire-du-chantier-16-multiformat).
- L’audit v12 journalise les suppressions avec le propriétaire de la ligne,
  pas nécessairement l’acteur. Le test #62 via UI et #63 par DELETE direct
  cible les bonnes sessions; l’origine historique de l’écart #60 reste
  indéterminée (décisions #131–#132).
- Le chat général n'a pas de base RAG personnalisée ni d'accès web déclaré
  livré; un document attaché à une conversation ne constitue pas une
  bibliothèque générale. Le retrieval FTS5 d'AIWorkflow est limité à ses
  workflows documentaires et ne constitue pas une base de connaissances
  générale du chat. L'accès web contrôlé de
  [TODO.md](../../TODO.md#L104) reste une proposition non arbitrée; il ne
  modifie pas la promesse hors ligne après installation d'OBJECTIF.md.
- La proposition 14-PERSONA-NEXXUS-V2 de
  [TODO.md](../../TODO.md#L69) porte sur des outils de lecture de fichiers;
  sa compatibilité avec les non-objectifs V3 d'OBJECTIF.md et sa version cible
  restent à arbitrer. Elle n'est pas déclarée livrée.
- Le serveur Python est mono-thread; la charge concurrente n'est pas validée.
  La mise en production derrière Caddy reste une préparation, pas un
  déploiement constaté ([README.md](../../README.md),
  [ARCHITECTURE-PROD.md](./ARCHITECTURE-PROD.md)).

## Écarts documentaires restant à traiter

- [CONTRIBUTING.md](../../CONTRIBUTING.md) et
  [CONTRIBUTING.fr.md](../../CONTRIBUTING.fr.md) consignent encore le résultat
  historique de 313 tests (GO 18); le GO 25 en mesure 327.
- [MODELES-TESTES.md](./MODELES-TESTES.md) est daté du 2026-11-19, décrit une
  ancienne batterie à cinq critères et conserve Qwen3-4B comme défaut.
- [JOURNALDESMODIFS.md](./JOURNALDESMODIFS.md) conserve des entrées historiques
  où le hash de livraison se résout par `git log`; les entrées de bilan citent
  le commit de référence observé au préflight.
- [TODO.md](../../TODO.md#L83) contient encore la proposition non vérifiée de
  sélection automatique matérielle Qwen3.5/Qwen3-4B; cette proposition ne
  décrit pas le comportement actuel du lanceur. [TODO.md](../../TODO.md#L94)
  et le [BACKLOG.md](./BACKLOG.md#L732) mentionnent un nettoyage de whitelist.
  Un relevé SQLite antérieur signalait une divergence entre les cibles de ce
  nettoyage et l'état alors observé; la base n'a pas été relue dans ce GO, donc
  l'état actuel et la nécessité d'une migration restent à vérifier.
- L'alignement documentaire AIWorkflow / fichiers du chat dans les documents
  hors OBJECTIF.md et ETAT-PROJET.md reste à planifier; ces deux documents sont
  alignés dans la présente mise à jour.

## Prochaines suites possibles

1. Compléter l'alignement documentaire AIWorkflow / fichiers du chat dans les
   documents hors OBJECTIF.md et ETAT-PROJET.md.
2. Valider C0b Linux/macOS et exécuter le smoke PyInstaller one-file Windows
   lorsque PyInstaller est déjà disponible; ne pas activer CSV/JSON avant les
   preuves requises.
3. Planifier le nettoyage des dettes Ruff, tokenizer et logs.
4. Auditer l'acteur authentifié dans l'audit SQL, au-delà du propriétaire.

## Références de reprise

Suivre l'ordre de lecture défini dans [AGENTS.md](../../AGENTS.md#L47), puis
croiser le périmètre dans [OBJECTIF.md](./OBJECTIF.md), l'implémentation dans
[ARCHITECTURE.md](./ARCHITECTURE.md), les décisions dans
[.memory/decisions.md](../../.memory/decisions.md), les tâches dans
[TODO.md](../../TODO.md) et les derniers événements dans
[JOURNALDEBORD.md](./JOURNALDEBORD.md).

## Modèle, contexte et profils : constats mesurés (2026-12-06)

Statuts : fait (confirmé par le code ou la configuration), estimation
(valeur documentaire non vérifiée à l'exécution) et inconnu (non établi dans
le périmètre). Vérification en lecture seule; aucun test, workflow ou runtime
n'a été exécuté.

### Modèles

- **Fait** : Qwen3-4B-Q4_K_M.gguf est le modèle par défaut et de repli.
  Ornith-1.5-9B-Q4_K_M.gguf est choisi par le lanceur seulement si son fichier
  existe et figure dans `allowed_models`
  (`dev/tools/lancer.py:46-49,67-96`;
  `dev/tools/model_health.py:19-28,54-90`).
- **Fait** : en mode empaqueté, le lanceur appelle `bootstrap.main()` si le
  runtime ou le modèle par défaut est absent
  (`dev/tools/lancer.py:294-303`). Le téléchargement depuis la configuration
  versionnée et l'absence de téléchargement d'Ornith ne sont pas établis ici.
- **Décision du propriétaire** : Ornith reste le modèle retenu après l'essai
  rapporté d'environ vingt modèles; cette décision n'est pas déduite du code.
- **Mesuré (GO de mesure du 2026-12-06, runtime ou fichier non relu dans ce GO)** :
  le modèle actif rapporté par `GET /v1/models` était
  Ornith-1.5-9B-Q4_K_M.gguf. Cela ne décrit pas nécessairement l'état actuel.

### Rollback

- **Fait — aucun chemin courant persistant valide (absent ou cible non fichier)** :
  le lanceur sélectionne directement le modèle par défaut, sans rollback
  (`dev/tools/lancer.py:178-187`; `dev/tools/model_health.py:134-139`).
- **Fait — chemin courant persistant existant, mais miroir absent, invalide
  ou non autorisé** : le lanceur tente de restaurer le modèle précédent; s'il
  n'est pas utilisable, il choisit le défaut
  (`dev/tools/lancer.py:188-214`; `dev/tools/model_health.py:151-180`).
- **Fait — contrôle d'identité après disponibilité** : un échec de la
  vérification via `/v1/models` déclenche une tentative de restauration de la
  sélection précédente, puis le lanceur sort et demande une relance; il ne
  redémarre pas automatiquement (`dev/tools/lancer.py:321-341`;
  `dev/tools/model_health.py:92-132,151-180,258-260`).
- **Fait — timeout ou arrêt pendant l'attente** : le lanceur signale l'erreur
  avant d'atteindre le contrôle d'identité; aucun appel explicite au rollback
  n'est fait dans ce chemin (`dev/tools/lancer.py:245-264,321-341`).
- **Fait — panne après démarrage réussi** : la surveillance signale l'arrêt
  du serveur ou du proxy sans appeler explicitement le rollback
  (`dev/tools/lancer.py:395-398`).

### Contexte du serveur

- **Mesuré (GO de mesure du 2026-12-06, runtime ou fichier non relu dans ce GO)** :
  `n_ctx` runtime = 24064 pour Ornith (`GET /props`).
- **Mesuré (GO de mesure du 2026-12-06, runtime ou fichier non relu dans ce GO)** :
  la commande du serveur utilisait `-m Ornith-1.5-9B-Q4_K_M.gguf --server
  --host 127.0.0.1 --port 8080 --nologo --log-timestamps --cors-origins
  (origine locale)`. Aucune option `-c`, `--ctx-size`, `--ctx`, `-ngl`,
  `--jinja`, `--grammar`, `--parallel` ou `-np` n'a été relevée.
- **Mesuré (GO de mesure du 2026-12-06, runtime ou fichier non relu dans ce GO)** :
  aucun fichier `.args` voisin des dossiers du binaire ou du modèle, ni membre
  `.args` dans l'index ZIP du binaire, n'a été relevé.
- **Mesuré (GO de mesure du 2026-12-06, runtime ou fichier non relu dans ce GO)** :
  les métadonnées du GGUF Ornith rapportaient l'architecture `qwen35`,
  `context_length=262144`, 33 blocs et un `tokenizer.chat_template` présent.
- **Estimation (documentaire)** : MODELES-TESTES.md rapporte 40 960 tokens par
  slot pour Qwen3-4B; cette valeur n'a pas été mesurée à nouveau
  (`dev/docs/MODELES-TESTES.md:243-251`).
- **Inconnu** : la source de `n_ctx=24064`. Un calcul interne du runtime reste
  une hypothèse non prouvée.

### Profils applicatifs

- **Fait** : le profil versionné d'Ornith définit 16 000 tokens de contexte,
  4 096 tokens de réponse et `thinking_toggle=true`
  (`dev/tools/llamafile_config.json:33-40`).
- **Mesuré (GO de mesure du 2026-12-06, runtime ou fichier non relu dans ce GO)** :
  la surcharge locale d'Ornith contient uniquement `thinking_toggle=false`;
  elle faisait 79 octets et était ignorée par Git. Son contenu n'a pas été
  relu dans ce GO.
- **Fait** : le code fusionne les valeurs locales valides sur le profil
  versionné (`dev/tools/login_server.py:385-387,452-500`).
- **Fait** : Qwen3-4B n'a pas de profil dans la configuration versionnée ni
  dans le relevé local précédent; le code utilise alors les défauts
  8 000 / 2 048 / `false`
  (`dev/tools/llamafile_config.json:33-40`;
  `dev/tools/login_server.py:118-130,503-538`).
- **Fait** : les budgets de surcharge doivent être des entiers positifs
  (hors booléens), et `thinking_toggle` un booléen. Une valeur locale invalide
  est ignorée; le champ versionné reste inchangé. Un profil existant incomplet
  échoue à la validation; les défauts ne le complètent pas
  (`dev/tools/login_server.py:400-409,452-500,503-538`).
- **Inconnu** : l'effet exact de `thinking_toggle`, le chemin frozen et le
  profil effectivement appliqué à une requête réelle.
- **Ambiguïté documentaire** : les lignes 53-54 affirment qu'Ornith désactive
  la réflexion, alors que `thinking_toggle` vaut `true` dans la configuration
  versionnée et `false` localement. Le sens du champ n'étant pas établi, la
  cohérence n'est pas établie.

### Chat ordinaire et transmission

- **Fait** : le client web envoie le contenu et l'indicateur de streaming,
  sans plafond de génération ni taille de contexte
  (`dev/tools/web/chat.js:526-534`).
- **Fait** : l'historique du chat ordinaire utilise un budget estimé de 8 000
  tokens et limite la lecture à 200 messages
  (`dev/tools/login_server.py:118-130,3335,3382-3385`;
  `dev/tools/citadelle_memory.py:1185-1208`).
- **Fait** : l'appel ordinaire au générateur ne passe pas de valeur
  `max_tokens`; le paramètre est optionnel et vaut `None` par défaut
  (`dev/tools/login_server.py:2961,3478`).
- **Fait, côté client** : aucun champ `tools` ou `tool_choice` n'est envoyé
  par le client web (`dev/tools/web/chat.js:526-534`).
- **Non vérifié dans ce GO** : le corps HTTP envoyé à llamafile est hors des
  plages autorisées. Établi par le GO DEV-TOOLS-PLUGIN-INTENT-V1 (rapport
  antérieur) : `chat.js:534` transmet les messages à
  `login_server.py:3786-3788` sans `tools` ni `tool_choice`; constat non relu
  ici.

### Poids du prompt

- **Mesuré (GO de mesure du 2026-12-06, runtime ou fichier non relu dans ce GO)** :
  le gabarit brut de `system.txt` comptait 419 tokens, dont 30 tokens pour les
  lignes liées aux outils (sous-ensemble, non additionnel). Le suffixe
  documentaire comptait 50 tokens, uniquement avec un document joint.

### À décider (hors périmètre)

- L'alignement d'OBJECTIF.md (2026-11-24) sur ETAT-PROJET.md (2026-11-28).
- `tools_list` reste non autorisé, sans conception arrêtée.
