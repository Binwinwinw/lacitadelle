# Runbook de préparation production

## Première installation (poste neuf)

La Citadelle s'exécute localement sous Windows, Linux et macOS. L'archive est
source-only : elle ne contient ni llamafile ni modèle GGUF. Une connexion
Internet est nécessaire à la première installation si ces assets ne sont pas
déjà présents.

### Pré-requis et durée

- Windows 10/11, une distribution Linux avec Bash, ou macOS avec Bash.
- Python 3.10+ dans le `PATH` (`python` sous Windows, `python3` sous Linux/macOS);
  Python 3.13.17 a été testé sous Windows.
- Sous macOS, Homebrew est recommandé pour installer Python.
- Connexion Internet et droits d'écriture sur le dossier d'installation.
- Environ 2 Go d'espace disque libre.
- Prévoir 5–15 minutes pour télécharger environ 1,33 Go, selon la connexion,
  puis 1–2 minutes pour le démarrage; durée totale indicative : 10–20 minutes.

### Étapes

1. Télécharger l'archive `lacitadelle-distribution.zip` depuis la source
   officielle et l'extraire dans un dossier accessible en écriture, par
   exemple `C:\citadelle\`.
2. Facultatif : calculer le SHA-256 avec
   `Get-FileHash .\lacitadelle-distribution.zip -Algorithm SHA256` et le
   comparer à l'empreinte publiée séparément avec l'archive.
3. Lancez l'installateur natif :
    - Windows : double-cliquer sur `install.bat`.
    - Linux : exécuter `./install.sh`. Si nécessaire, commencer par
      `chmod +x install.sh lancer.sh`.
    - macOS : ouvrir `install.command`. Si Gatekeeper bloque le premier
      lancement, faire un clic droit sur le fichier puis choisir **Ouvrir**.
4. L'installateur télécharge l'unique runtime llamafile-thin universel et le
    GGUF, vérifie leurs SHA-256 depuis `dev/tools/llamafile_config.json`, puis
    lance `lancer.py`. Le runtime est placé dans `dist/` sous le nom
    `llamafile.exe` (Windows), `llamafile-linux` (Linux) ou
    `llamafile-macos` (macOS).
5. Une console du runtime est ouverte sous Windows; la console du lanceur
    affiche la sortie du proxy.
6. **Copier immédiatement le mot de passe admin affiché dans la console du
   lanceur.** Il n'est affiché qu'une fois. Le lanceur relaie la sortie standard
   du proxy; ses erreurs standard sont redirigées vers
   `dist/proxy.log`. Le mot de passe n'est donc pas récupérable depuis ce log.
7. Ouvrir `http://127.0.0.1:8081/`, se connecter comme `superadmin` avec le
   mot de passe copié, puis le changer lorsqu'il est demandé.
8. Utiliser le chat. Le lanceur ouvre aussi automatiquement l'interface;
    le relancer (`lancer.bat`, `lancer.sh` ou `lancer.command`) est utile après
    un arrêt.

### Vérifications après installation

- Le runtime adapté à l'OS et
  `dev/tools/vendor/llamafile/Qwen3-4B-Q4_K_M.gguf` existent.
- `citadelle_data/memory.db` existe et la liste
  `settings.allowed_models` contient le GGUF intégré autorisé.
- Au premier lancement, `dist/.current_model` peut être absent : c'est
  normal. Sans modèle courant configuré, le lanceur utilise le GGUF intégré
  vérifié; le miroir est créé lors d'un changement de modèle.
- Vérifier `dist/proxy.log` pour les erreurs d'initialisation ou
  `[security] rollback refusé`; ce dernier message n'est pas attendu sur une
  première installation saine.

## Dépannage — Première installation

### Runtime llamafile introuvable ou non exécutable

L'installation n'a pas terminé le bootstrap ou le runtime manque. Relancer
`install.bat`, `install.sh` ou `install.command` avec Internet disponible.
Les chemins attendus sont `dist/llamafile.exe` sous Windows,
`dist/llamafile-linux` sous Linux et `dist/llamafile-macos` sous macOS.
Sous Linux/macOS, appliquer `chmod +x` au wrapper puis relancer l'installation
si le runtime n'a pas le droit d'exécution. Pour une installation manuelle,
comparer son SHA-256 à `dev/tools/llamafile_config.json`.

### « Permission denied » sous Linux/macOS

L'archiveur peut avoir retiré le bit exécutable lors de l'extraction. Depuis
le dossier extrait, exécuter `chmod +x install.sh lancer.sh
install.command lancer.command`, puis relancer l'installateur.

### Gatekeeper bloque `install.command` ou `lancer.command` sous macOS

Vérifier que l'archive vient de la source officielle et que les sommes de
contrôle sont valides. Faire un clic droit (ou Control-clic) sur le fichier
`.command`, choisir **Ouvrir**, puis confirmer l'ouverture. Ne pas désactiver
Gatekeeper globalement.

### « Python introuvable »

Installer Python 3.10+ depuis [python.org](https://www.python.org/) sous
Windows (cocher **Add Python to PATH**). Sous Linux/macOS, installer Python 3.10+
depuis le gestionnaire de paquets de la distribution ou Homebrew. Vérifier
`python --version` sous Windows ou `python3 --version` sous Linux/macOS.

### Téléchargement échoué ou expiré

Vérifier la connexion, puis relancer l'installateur natif; le bootstrap reprend les
assets manquants et vérifie leur checksum. Sur un réseau d'entreprise,
configurer `HTTP_PROXY`/`HTTPS_PROXY` selon les consignes de l'organisation.
Ne pas remplacer un fichier partiel par un asset de source non vérifiée.

### Page vide ou fichiers web introuvables

Vérifier que l'archive contient `dev/tools/web/` avec notamment `login.html`,
`chat.html`, `settings.html` et `admin.html`. En cas de fichiers absents,
retélécharger et ré-extraire l'archive officielle sans déplacer ce dossier.

### Initialisation whitelist refusée ou SHA-256 invalide

Vérifier la présence de
`dev/tools/vendor/llamafile/Qwen3-4B-Q4_K_M.gguf` et comparer son SHA-256
au manifeste. Relancer l'installateur natif avec Internet pour laisser le bootstrap
réparer un asset corrompu. Le lanceur ne doit pas inscrire un fichier absent
ou dont le hash est invalide.

### « rollback refusé : aucun modèle antérieur valide »

Ce message signifie qu'aucun chemin précédent n'est enregistré; il ne prouve
pas à lui seul que le GGUF est corrompu. Sur une première installation saine,
le chemin courant est absent et le lanceur démarre directement le modèle
intégré après vérification de son hash. Si le message apparaît, consulter
`dist/proxy.log` et distinguer ce refus d'un échec explicite de vérification
SHA-256.

### Mot de passe admin perdu

Si la console du lanceur est encore ouverte, récupérer le mot de passe one-time
dans la sortie standard relayée du proxy; il n'est pas dans `dist/proxy.log`. Si une
session admin authentifiée reste ouverte, l'utiliser pour réinitialiser le
compte.

Sans session admin utilisable, le dernier recours consiste à arrêter les deux
serveurs et à sauvegarder `citadelle_data\memory.db`, ses éventuels fichiers
`memory.db-wal`/`memory.db-shm` et `dist\.current_model`. Déplacer ensuite ces
fichiers hors de leurs chemins actifs (ensemble pour la base et ses sidecars),
puis relancer le lanceur natif. Une base neuve recrée `superadmin` et affiche un
nouveau mot de passe dans la console. Cette réinitialisation fait perdre de la
base active tous les comptes, sessions, conversations, préférences, métriques
et réglages; conserver la sauvegarde. Restaurer l'ancienne base rétablit aussi
l'ancien hash et ne révèle pas le mot de passe oublié.

### Port 8080 ou 8081 déjà utilisé

Identifier le processus avant d'agir; ne pas terminer un PID inconnu :

```powershell
Get-NetTCPConnection -State Listen -LocalPort 8080,8081
```

Sous Linux, utiliser `ss -ltnp '( sport = :8080 or sport = :8081 )'`;
sur macOS, utiliser `lsof -nP -iTCP:8080 -sTCP:LISTEN` puis la même commande
avec `8081`.

Arrêter proprement l'instance La Citadelle concernée, puis relancer
le wrapper natif `lancer.bat`, `lancer.sh` ou `lancer.command`.

## Statut et prérequis bloquants

Le parcours de première installation décrit ci-dessus couvre Windows, Linux
et macOS. Les procédures d'exploitation Caddy ci-dessous restent orientées
Windows; aucun DNS, pare-feu, certificat, service Caddy ni serveur public
n'est configuré par ce GO.

Les contrôles V3.1 (cookie `Secure` si HTTPS, CSRF sur les POST authentifiés
et rate limiting) sont implémentés par la décision #68. Cette préparation ne
déploie rien : avant l'ouverture publique, valider ces contrôles derrière le
Caddy réellement installé, le DNS, le certificat, les sauvegardes et les
alertes sur l'hôte cible.

La concurrence reste aussi non certifiée : `login_server.py` est mono-thread
et une inférence lente bloque les requêtes suivantes. Les seuils de monitoring
ci-dessous ne sont pas un test de capacité. Avant l'exposition, le décideur
doit accepter explicitement la charge initiale attendue ou lancer le GO
CONCURRENCE; ne pas annoncer une capacité non mesurée.

Les limites mémoire actuelles sont : après 5 échecs de `/login` par IP en
5 minutes, la tentative suivante est bloquée 15 minutes; les POST d'inférence
chat 30 par minute; `/api/admin/*` et les API de configuration admin modèle
10 par minute. Les compteurs sont réinitialisés au redémarrage du proxy et ne
limitent pas l'inscription; ils ne constituent pas une protection DDoS.

## Checklist du décideur avant déploiement

- [ ] Décider du FQDN public et vérifier les DNS `A` / `AAAA`.
- [ ] Valider derrière Caddy le cookie `Secure`, le rejet/acceptation CSRF et
      les réponses 429 avant l'ouverture à Internet.
- [ ] Décider si la capacité mono-thread est acceptable ou lancer le GO
      14-CONCURRENCE avant la mise en service.
- [ ] Installer Caddy depuis le site officiel sur l'hôte Windows; choisir un
      compte de service stable et persistant.
- [ ] Remplacer `citadelle.example.com` dans le Caddyfile; créer son dossier
      de logs et accorder au compte Caddy les droits minimaux nécessaires.
- [ ] Ouvrir seulement TCP 80/443 vers Caddy; vérifier que 8080, 8081 et 2019
      ne sont pas accessibles depuis Internet.
- [ ] Choisir un volume de sauvegarde protégé et configurer la tâche
      quotidienne.
- [ ] Configurer la surveillance externe sur `https://<domaine>/login` et
      tester la restauration sur une copie de staging.

## Préparation et validation Caddy

1. Télécharger `caddy.exe` depuis
   [caddyserver.com/download](https://caddyserver.com/download), le placer
   dans un répertoire contrôlé et ajouter ce répertoire au `PATH` du compte
   d'exploitation. Ne pas télécharger un binaire depuis un miroir inconnu.
2. Depuis la racine de l'application, remplacer le domaine d'exemple dans
   `Caddyfile`, puis créer `C:\ProgramData\LaCitadelle\Caddy\`. Vérifier les
   ACL du dossier de logs et du répertoire de données Caddy.
3. Après la configuration DNS et avant tout démarrage, valider la syntaxe :

   ```powershell
   caddy validate --config .\Caddyfile --adapter caddyfile
   ```

4. Caddy obtient et renouvelle automatiquement un certificat public lorsque
   le FQDN, le DNS, les ports et son stockage persistent sont correctement
   configurés. Il redirige également HTTP vers HTTPS. `caddy trust` installe
   la CA locale Caddy; ce n'est pas requis pour Let's Encrypt.
5. Pour une première validation en console :

   ```powershell
   caddy run --config .\Caddyfile --adapter caddyfile
   ```

   `caddy run` reste attaché à la console; Ctrl+C l'arrête. La commande
   `caddy start --config .\Caddyfile --adapter caddyfile` démarre en arrière-
   plan et `caddy stop` l'arrête. La documentation Caddy déconseille `caddy
   start` comme service Windows : son processus enfant reste attaché au
   terminal. Le démarrage automatique après redémarrage nécessite un compte
   de service et un gestionnaire de services Windows, à choisir et configurer
   hors de ce GO.

## Démarrage et arrêt — après autorisation de mise en service

### Démarrer

1. Vérifier que les ports et le DNS ciblent le bon hôte.
2. Lancer `lancer.bat`; attendre les messages de disponibilité de llamafile
   et du proxy.
3. Vérifier localement `http://127.0.0.1:8081/login` et
   `http://127.0.0.1:8080/v1/models`.
4. Démarrer Caddy avec le mode d'exploitation approuvé.
5. Depuis un client externe, vérifier `https://<domaine>/login`, le
   certificat et la redirection HTTP vers HTTPS. Ne pas publier les ports
   internes pour faciliter le diagnostic.

### Arrêter

1. Arrêter Caddy (`caddy stop` en mode arrière-plan, ou Ctrl+C en mode
   console) afin de fermer l'entrée publique.
2. Fermer les fenêtres `Lacitadelle Server` et `Lacitadelle Proxy` de
   `lancer.bat`.
3. Confirmer que les ports 8080 et 8081 ne sont plus à l'écoute. Ne pas tuer
   un processus inconnu pour libérer un port.

## Sauvegarde SQLite quotidienne

La commande `VACUUM INTO` crée une copie cohérente de la base ouverte. La
destination doit être nouvelle ou vide. Le marqueur `.current_model` est
copié dans le même jeu; éviter un changement de modèle pendant cette
opération afin que le marqueur et le réglage SQLite correspondent.

Enregistrer le script ci-dessous, lors du déploiement, sous
`C:\ProgramData\LaCitadelle\backup.ps1`, puis remplacer `$appRoot` et
`$backupRoot` par les chemins réels. Le volume de sauvegarde doit être
protégé par ACL, chiffré et distinct du volume de l'application.

```powershell
$ErrorActionPreference = 'Stop'
$appRoot = 'C:\LaCitadelle'
$backupRoot = 'D:\LaCitadelleBackups'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupSet = Join-Path $backupRoot $stamp

if (Test-Path -LiteralPath $backupSet) {
    throw "Le jeu de sauvegarde existe déjà : $backupSet"
}
New-Item -ItemType Directory -Path $backupSet -Force | Out-Null

$dbSource = Join-Path $appRoot 'citadelle_data\memory.db'
$dbTarget = Join-Path $backupSet 'memory.db'
$modelSource = Join-Path $appRoot 'dist\.current_model'
if (-not (Test-Path -LiteralPath $dbSource -PathType Leaf)) {
    throw "Base SQLite introuvable : $dbSource"
}
if (-not (Test-Path -LiteralPath $modelSource -PathType Leaf)) {
    throw "Marqueur de modèle introuvable : $modelSource"
}

$env:CITADELLE_DB_SOURCE = $dbSource
$env:CITADELLE_DB_TARGET = $dbTarget
try {
    python -c 'import os, sqlite3; src=sqlite3.connect(os.environ["CITADELLE_DB_SOURCE"], timeout=10); src.execute("VACUUM INTO ?", (os.environ["CITADELLE_DB_TARGET"],)); src.close(); check=sqlite3.connect(os.environ["CITADELLE_DB_TARGET"]); result=check.execute("PRAGMA integrity_check").fetchone()[0]; check.close(); print("integrity_check:", result); assert result == "ok"'
    if ($LASTEXITCODE -ne 0) { throw 'Échec de VACUUM INTO ou du contrôle SQLite.' }
}
finally {
    Remove-Item Env:CITADELLE_DB_SOURCE, Env:CITADELLE_DB_TARGET `
        -ErrorAction SilentlyContinue
}

Copy-Item -LiteralPath $modelSource `
    -Destination (Join-Path $backupSet '.current_model')
Set-Content -LiteralPath (Join-Path $backupSet 'SUCCESS.txt') `
    -Value "Vérifié le $(Get-Date -Format o)" -Encoding UTF8

$cutoff = (Get-Date).AddDays(-7)
$expiredSets = Get-ChildItem -LiteralPath $backupRoot -Directory |
    Where-Object {
        $_.Name -match '^\d{8}-\d{6}$' -and
        $_.LastWriteTime -lt $cutoff -and
        (Test-Path -LiteralPath (Join-Path $_.FullName 'SUCCESS.txt'))
    }
$expiredSets | Remove-Item -Recurse -Force
```

Dans le Planificateur de tâches Windows, exécuter ce fichier chaque jour à
heure creuse avec un compte dédié disposant uniquement des droits de lecture
sur l'application et d'écriture sur le volume de sauvegarde. L'action du
Planificateur peut lancer `powershell.exe -NoProfile -File
"C:\ProgramData\LaCitadelle\backup.ps1"` chaque jour à 02:00. Vérifier que
Python est dans le `PATH` de ce compte; sinon, remplacer `python` dans le
script par le chemin complet de `python.exe`.

Le script ne supprime que les jeux réussis, horodatés et âgés de plus de sept
jours sous le répertoire dédié; les jeux incomplets restent pour inspection.
Vérifier cette sélection sur l'hôte cible avant d'activer la tâche. Stocker
une copie chiffrée hors de l'hôte pour couvrir une panne du disque.

### Test mensuel de restauration

1. Choisir un jeu contenant `SUCCESS.txt`; vérifier également
   `PRAGMA integrity_check` sur sa base.
2. Restaurer dans une copie de staging isolée, jamais sur la base de
   production pendant le test.
3. Vérifier le login, les données attendues, le chargement du modèle et un
   échange de chat. Noter la durée et les erreurs sans copier de contenu de
   conversation dans un ticket.
4. Supprimer la copie de staging selon la procédure de l'organisation;
   conserver le jeu de sauvegarde valide.

### Copie à froid et restauration d'incident

Si `VACUUM INTO` est indisponible : fermer Caddy, arrêter proprement les deux
fenêtres de `lancer.bat`, puis copier `citadelle_data\memory.db` et
`dist\.current_model`. Ne pas copier la base pendant que le proxy tourne.

Pour restaurer un jeu validé, fermer d'abord l'entrée Caddy et arrêter les
deux fenêtres de `lancer.bat`. Adapter ensuite et exécuter ces commandes
depuis PowerShell. La base sauvegardée est vérifiée avant tout remplacement;
le répertoire `before-restore-*` conserve l'état courant :

```powershell
$ErrorActionPreference = 'Stop'
$appRoot = 'C:\LaCitadelle'
$backupSet = 'D:\LaCitadelleBackups\20261030-020000'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$before = Join-Path $appRoot "before-restore-$stamp"
$database = Join-Path $appRoot 'citadelle_data\memory.db'
$modelMarker = Join-Path $appRoot 'dist\.current_model'
$walFile = Join-Path $appRoot 'citadelle_data\memory.db-wal'
$shmFile = Join-Path $appRoot 'citadelle_data\memory.db-shm'
$backupDatabase = Join-Path $backupSet 'memory.db'
$backupMarker = Join-Path $backupSet '.current_model'

if (-not (Test-Path -LiteralPath (Join-Path $backupSet 'SUCCESS.txt'))) {
    throw "Jeu de sauvegarde non validé : $backupSet"
}
if (-not (Test-Path -LiteralPath $backupDatabase -PathType Leaf) -or
    -not (Test-Path -LiteralPath $backupMarker -PathType Leaf)) {
    throw "Base ou marqueur absent du jeu : $backupSet"
}

$env:CITADELLE_DB_TO_VERIFY = $backupDatabase
try {
    python -c 'import os, sqlite3; db=sqlite3.connect(os.environ["CITADELLE_DB_TO_VERIFY"]); result=db.execute("PRAGMA integrity_check").fetchone()[0]; db.close(); print("integrity_check:", result); assert result == "ok"'
    if ($LASTEXITCODE -ne 0) { throw 'La base de sauvegarde est invalide.' }
}
finally {
    Remove-Item Env:CITADELLE_DB_TO_VERIFY -ErrorAction SilentlyContinue
}

New-Item -ItemType Directory -Path $before -Force | Out-Null
Copy-Item -LiteralPath $database -Destination (Join-Path $before 'memory.db')
Copy-Item -LiteralPath $modelMarker -Destination (Join-Path $before '.current_model')
if (Test-Path -LiteralPath $walFile) {
    Copy-Item -LiteralPath $walFile -Destination (Join-Path $before 'memory.db-wal')
    Remove-Item -LiteralPath $walFile -Force
}
if (Test-Path -LiteralPath $shmFile) {
    Copy-Item -LiteralPath $shmFile -Destination (Join-Path $before 'memory.db-shm')
    Remove-Item -LiteralPath $shmFile -Force
}
Copy-Item -LiteralPath $backupDatabase -Destination $database
Copy-Item -LiteralPath $backupMarker -Destination $modelMarker
```

Après la copie, vérifier que le chemin du GGUF indiqué par `.current_model`
existe et reste autorisé par la whitelist. Démarrer `lancer.bat`, vérifier le
login et le chat en local, puis redémarrer Caddy et tester HTTPS. En cas
d'échec, arrêter les services et revenir aux copies `before-restore`; préserver
le jeu de sauvegarde source pour diagnostic.

## Monitoring et seuils d'alerte

- **Proxy** : surveiller `dist\proxy.log`; contrôler les erreurs de démarrage,
  les 5xx et les erreurs de connexion à llamafile.
- **Caddy** : surveiller les journaux JSON et leurs rotations sous
  `C:\ProgramData\LaCitadelle\Caddy\lacitadelle.log`.
- **Disponibilité externe** : configurer UptimeRobot ou Pingdom sur
  `https://<domaine>/login`, sans identifiants. Alerter après trois délais
  d'attente consécutifs.
- **HTTP** : alerte si les réponses 5xx dépassent 1 % sur une fenêtre de cinq
  minutes, avec un volume minimal de requêtes pour éviter les faux positifs.
- **Disque** : alerte si l'espace libre descend sous 10 %; vérifier en
  priorité les journaux et les jeux de sauvegarde, sans supprimer une
  sauvegarde valide automatiquement.
- **Métriques** : consulter le tableau admin et les métriques SQLite
  `inference_metrics`; ne pas exposer l'interface d'administration sans
  authentification.

Les logs et sauvegardes peuvent révéler des métadonnées d'accès ou contenir
des données personnelles; limiter leur accès et leur rétention.

## Incidents

### Port occupé ou erreur 502

Vérifier le propriétaire des ports 80, 443, 8080, 8081 et 2019 avec
`Get-NetTCPConnection`. Ne pas terminer un PID inconnu. Tester les deux
services loopback; Caddy doit cibler uniquement `127.0.0.1:8081`.

### Certificat manquant ou expiré

Vérifier l'heure système, les enregistrements DNS, les règles entrantes 80/443,
la connectivité sortante ACME, les droits sur le répertoire de données Caddy
et ses logs. Les certificats publics sont gérés automatiquement; ne pas
installer la CA locale avec `caddy trust` pour corriger un certificat public.

### Base SQLite corrompue

Arrêter Caddy et l'application, conserver la base endommagée et ses éventuels
fichiers `-wal`/`-shm`, puis restaurer le dernier jeu vérifié. Ne pas lancer
une restauration sur la base active et ne pas supprimer l'original avant le
contrôle du login et des données.

## Retour arrière

La distribution utilisateur ne contient pas Git : un retour arrière se fait
vers la précédente archive ZIP ou release connue comme bonne, pas par
`git checkout` sur le serveur. Conserver le Caddyfile précédent et une
sauvegarde SQLite vérifiée; ne restaurer les données que si nécessaire.

## Références

- [HTTPS automatique Caddy](https://caddyserver.com/docs/automatic-https)
- [Commandes `run`, `start` et `stop`](https://caddyserver.com/docs/command-line)
- [Sauvegarde SQLite `VACUUM INTO`](https://www.sqlite.org/lang_vacuum.html#vacuuminto)

## Notes de maintenance — Pièges connus

Ces pièges ont été révélés par le test réel Linux de la Phase
13-CROSS-PLATFORM-BIS. Ne pas les réintroduire.

### Fins de ligne des wrappers Unix

Les fichiers `.sh` et `.command` doivent utiliser LF, jamais CRLF.
`.gitattributes` impose `*.sh text eol=lf` et `*.command text eol=lf`;
ne pas retirer ces règles.

Le générateur `creer_archive.py` normalise aussi les fins de ligne au build.
Ces deux protections sont redondantes volontairement.

### Llamafile est un APE

llamafile est un Actually Portable Executable (APE) basé sur Cosmopolitan
Libc. Sur Unix, le lanceur utilise `sh -c` et les arguments shell échappés
par `shlex.join`; un `subprocess.Popen([binary, ...])` direct peut échouer
avec `Exec format error`. Sous Windows, le lanceur appelle le binaire
directement.

### macOS/Linux : exécution APE via exec et isolation

Sur macOS et Linux, llamafile doit être démarré par `sh -c "exec …"` avec
`start_new_session=True` (voir `dev/tools/lancer.py::start_llamafile`).
`exec` remplace le shell par llamafile; la nouvelle session isole le runtime
du groupe de processus du terminal et de ses signaux.

Sans `exec`, le shell peut se terminer après le fork interne de llamafile;
le superviseur peut alors considérer le runtime arrêté et arrêter aussi le
proxy. Sans session isolée, un SIGHUP du terminal peut tuer le runtime.
Symptôme observé : le premier message fonctionne, puis le chat signale que le
modèle est indisponible. Ces deux protections sont non négociables.

### Windows + PyInstaller : terminal llamafile vide

Combiner `CREATE_NEW_CONSOLE` et une redirection de stdout/stderr peut produire
une console vide et faire échouer llamafile sous PyInstaller. Ne rediriger
aucun de ces flux : llamafile écrit directement dans sa console dédiée, comme
lors d'un lancement manuel.

Le nettoyage du lanceur arrête le proxy, mais ne termine pas llamafile. Le
runtime survit à la fermeture du proxy et garde sa console dédiée ouverte;
l'utilisateur peut la fermer manuellement après usage. Sous Unix, identifier
le processus llamafile avant de l'arrêter. Le port 8080 reste occupé tant que
le runtime tourne. Ne pas réintroduire `_stop_process(runtime_process)` dans
le bloc `finally`.

### Windows + PyInstaller : affichage mot de passe admin

En mode EXE, lancer le proxy avec `stdout=None` pour que sa sortie (dont le
mot de passe admin initial) soit visible dans la console héritée de l'EXE.
Rediriger son `stderr` vers `proxy.log`, sans thread de forwarding.
En mode développement, garder `stdout=PIPE`, le thread de forwarding et la
redirection de `stderr` vers `proxy.log`.

### Ordre des arguments llamafile

Toujours passer `-m <GGUF>` avant `--server`; l'ordre inverse peut afficher
l'aide puis quitter sans charger le modèle.

### Rendu Markdown du chat

Les réponses de l'assistant sont rendues avec Marked 18.1.2, puis assainies
avec DOMPurify 3.4.17 avant insertion dans le DOM. Les scripts sont chargés
depuis jsDelivr avec versions et empreintes SRI épinglées. L'assainisseur
n'autorise que les balises de formatage, listes, liens, blocs de code et
tableaux nécessaires; les attributs sont limités à `href` et `title`.
N'ajoutez jamais d'insertion directe du HTML non assaini produit par Marked.
Si les scripts CDN ne sont pas disponibles, les réponses restent affichées en
texte brut; une connexion Internet est donc nécessaire pour le rendu Markdown.

### Validation multi-OS

Les tests unitaires simulent certains OS et mockent les processus; ils ne
garantissent pas le lancement réel sous Linux ou macOS. Valider manuellement
l'installation et le chat sur chaque OS avant une release majeure.

## Tests E2E (Playwright) — Plan

Les tests Playwright ne sont pas encore implémentés; ils sont reportés et
l'implémentation est à planifier dans un GO dédié 14-PLAYWRIGHT-E2E.

### Objectif

Couvrir les parcours utilisateur critiques (login, chat, réglages et
administration) dans un navigateur réel, en complément des tests unitaires.

### Scénarios à tester

1. **Login réussi** : compte de test valide, cookie posé et redirection vers
   le chat.
2. **Login échoué** : cinq échecs invalides, puis la sixième tentative reçoit
   HTTP 429.
3. **Chat simple** : envoyer un message et recevoir une réponse du modèle.
4. **CSRF** : POST authentifié sans jeton CSRF refusé avec HTTP 403.
5. **Cookie Secure** : connexion en HTTPS et présence de l'attribut `Secure`.
6. **Changement du mot de passe admin** : parcours complet avec un compte et
   une base de test.

### Prérequis

- Node.js 18+.
- Installer Playwright dans le projet de test avec
  `npm install -D @playwright/test`.
- Installer Chromium avec `npx playwright install chromium`.
- Serveur de test joignable sur `127.0.0.1:8081`; démarrer aussi llamafile
  pour le scénario de chat.
- Pour le scénario HTTPS/cookie `Secure`, environnement de test HTTPS dédié.
- Base et comptes jetables; ne jamais utiliser la base ni les identifiants
  de production.

### Commandes

```bash
npx playwright test
npx playwright test --headed
npx playwright show-report
```

### Fichiers attendus

```text
dev/tests/e2e/
├── playwright.config.ts
├── login.spec.ts
├── chat.spec.ts
├── csrf.spec.ts
└── admin.spec.ts
```

### Quand activer

Planifier le GO `14-PLAYWRIGHT-E2E` après validation macOS et publication de
la version stable v3.0.0.

## Limitation — Concurrence mono-thread

Le proxy utilise `HTTPServer` et traite les requêtes séquentiellement, dans un
seul thread.

### Impact

- Une requête lente, notamment une longue inférence LLM, bloque les requêtes
  suivantes jusqu'à sa fin.
- Les utilisateurs simultanés attendent leur tour; aucun débit multi-utilisateur
  n'est certifié.

### Cas d'usage et limites connues

- L'usage visé est local et mono-utilisateur.
- Aucune charge simultanée ni aucun seuil, y compris « moins de trois
  utilisateurs », n'a été validé. Ne pas annoncer de capacité collective sans
  mesure.
- Éviter les charges de production critiques, les API publiques et l'exposition
  directe du proxy.

### Suite possible — GO 14-CONCURRENCE

Un GO futur devra d'abord fixer la charge cible et la mesurer, puis évaluer
`ThreadingHTTPServer` ou une autre stratégie, la sûreté des états de session,
SQLite WAL et les tests de charge concurrents. Aucun choix d'architecture ni
estimation d'effort n'est acté ici.

## Pré-déploiement — Vérification des ports serveur

Avant de démarrer Caddy sur un serveur public, vérifier que les ports TCP 80
(HTTP) et 443 (HTTPS) sont disponibles. Après déploiement, seuls ces ports
doivent être accessibles de l'extérieur; 8080, 8081 et 2019 doivent rester
fermés depuis Internet.

### Risques courants

- IIS ou un autre service web Windows.
- Un service déjà installé, comme nginx ou Apache sous Linux.
- Un conteneur Docker publiant les ports 80 ou 443.
- Tout autre service lié explicitement à ces ports.

### Vérification Windows

```powershell
Get-NetTCPConnection -State Listen -LocalPort 80,443 |
  Select-Object LocalPort, OwningProcess
Get-Process -Id <PID>
```

### Vérification Linux

```bash
sudo ss -ltnp '( sport = :80 or sport = :443 )'
sudo lsof -nP -iTCP:80 -sTCP:LISTEN
sudo lsof -nP -iTCP:443 -sTCP:LISTEN
```

### Vérification macOS

```bash
sudo lsof -nP -iTCP:80 -sTCP:LISTEN
sudo lsof -nP -iTCP:443 -sTCP:LISTEN
```

### Si un port est occupé

Identifier le processus et son service avant toute action. Arrêter uniquement
un service identifié et si son arrêt est autorisé; ne pas terminer un PID
inconnu. Sous Linux, utiliser le gestionnaire de services de la distribution
après avoir identifié le service. Sous macOS, arrêter le service via son
gestionnaire prévu; ne pas exécuter une commande `launchctl` générique.

### Vérification après libération

Relancer la commande de vérification propre à l'OS : aucune écoute locale ne
doit rester sur 80/443 avant le démarrage de Caddy. Vérifier également les
règles du pare-feu de l'hôte et du fournisseur; un port libre localement ne
prouve pas que le pare-feu externe est configuré correctement.

## Vérification des ports réseau

Llamafile écoute sur 127.0.0.1:8080 et le proxy Python sur 127.0.0.1:8081,
tous deux sur loopback uniquement (non exposés au réseau). Le port 9931,
annoncé par llamafile comme futur défaut, n'est pas écouté à ce jour.
Vérifier périodiquement avec :

    netstat -ano | Select-String ":8080|:8081|:9931"

Aucune ligne 9931 ne doit apparaître. Les lignes 8080/8081 doivent être
sur 127.0.0.1 (loopback), jamais sur 0.0.0.0.

## Logs de sécurité

### Journal dédié : `security.log`

Les événements `[security]` sont écrits dans un fichier dédié,
`security.log`, situé dans le dossier de données utilisateur de l'OS :

- Windows : `%APPDATA%\LaCitadelle\security.log`
- macOS : `~/Library/Application Support/LaCitadelle/security.log`
- Linux : `~/.local/share/LaCitadelle/security.log` (ou `$XDG_DATA_HOME/LaCitadelle/security.log`)

Le fichier est créé automatiquement à la première écriture et ouvert en
ajout (append) ; il n'est jamais écrasé. Chaque ligne a le format :

```
[AAAA-MM-JJTHH:MM:SS.ffffffZ] [security] <événement>: <détail>
```

### Événements journalisés

Les 8 événements `[security]` existants sont maintenant écrits à la fois sur
`stderr` (relayé dans `dist/proxy.log`) et dans `security.log` :

- `Changement modele` (`admin.py`) : changement de modèle sélectionné par un administrateur.
- `Allowed model list could not be read` / `Allowed model list is invalid` (`model_health.py`) : erreur de lecture ou de parse de la whitelist.
- `Rollback modele` (`model_health.py`) : restauration du modèle précédent.
- `Initialisation whitelist refusée` (`model_health.py`) : échec de l'initialisation de la whitelist au démarrage.
- `Modèle absent de la whitelist` (`model_health.py`) : tentative de chargement d'un modèle non autorisé.
- `rollback refusé : aucun modèle antérieur valide` (`model_health.py`) : rollback demandé sans précédent valide.

Aucun mot de passe, cookie, jeton de session ou contenu de conversation n'est
jamais journalisé.

### Recherche des événements

Sous Linux/macOS :

```bash
grep '\[security\]' ~/.local/share/LaCitadelle/security.log
```

Sous Windows PowerShell :

```powershell
Select-String -Path "$env:APPDATA\LaCitadelle\security.log" -Pattern '\[security\]'
```

### Comportement en cas d'erreur d'écriture

Si le dossier de données est inaccessible (droits, disque plein), l'écriture
dans `security.log` est absorbée silencieusement ; l'événement reste néanmoins
sur `stderr` et donc dans `dist/proxy.log`. Le journal de sécurité est un bonus
d'audit, jamais une cause de panne fonctionnelle.

## Persona Nexxus

L'assistant de La Citadelle s'appelle Nexxus. Son prompt système se trouve
dans `dev/tools/prompts/system.txt`; son historique de versions est dans
`dev/tools/prompts/CHANGELOG.md`.

À chaque requête de chat, `login_server.py` injecte dans le prompt :

- `{date}` : date et heure locales au format `AAAA-MM-JJ HH:MM`;
- `{username}` : nom du compte authentifié;
- `{model_name}` : nom de fichier du modèle actif, ou du GGUF intégré par défaut;
- `{session_id}` : identifiant de session conversationnelle.

Pour modifier le persona, éditer `system.txt` puis ajouter une entrée au
`CHANGELOG.md` des prompts. Si le prompt manque, le proxy utilise un repli
minimal pour éviter de bloquer le chat.

## Politique préparatoire de sécurité des fichiers

`dev/tools/security_files.py` classe les fichiers en trois niveaux : public,
sensible (admin uniquement, journalisé) et critique (refusé, même à l'admin).
La classification combine extension et signatures de contenu pour reconnaître
notamment les exécutables, bases SQLite et archives; les fichiers inconnus ou
illisibles sont sensibles.

Cette V1 n'implémente aucun outil de lecture et ne transmet aucun contenu de
fichier à Nexxus. Avant toute ouverture future, il faudra aussi confiner les
chemins à une racine autorisée et protéger contre les liens symboliques et les
changements de fichier entre validation et lecture.

## Packaging one-click (PyInstaller)

### Build Windows local

Le build produit `dist/release/LaCitadelle.exe` en mode one-file avec console.
PyInstaller est une dépendance de build; depuis la racine du dépôt :

```powershell
python -m pip install -r dev/tools/packaging/requirements.txt
python dev/tools/packaging/build.py
```

Le script écrit ses fichiers de travail dans un répertoire temporaire dédié.
Il n'efface ni `dist/` ni les autres builds. L'exécutable est produit pour
l'OS du build; PyInstaller ne réalise pas de cross-compilation.

### Premier lancement

L'exécutable n'embarque ni runtime ni GGUF. Au premier lancement, La Citadelle
télécharge ces deux composants depuis leurs sources configurées et vérifie
leurs SHA-256. Internet est requis pendant ce premier téléchargement; Python
n'a pas à être installé sur le poste utilisateur.

Sous Windows, runtime et modèle sont conservés dans
`%APPDATA%\LaCitadelle\assets\`; la base SQLite est dans
`%APPDATA%\LaCitadelle\citadelle_data\` et le log proxy dans
`%APPDATA%\LaCitadelle\proxy.log`. Les ressources en lecture seule de
l'application sont extraites par PyInstaller dans son répertoire temporaire
privé.

### SmartScreen

L'exécutable de développement n'est pas signé numériquement. SmartScreen peut
donc avertir l'utilisateur. Ne conseiller **Informations complémentaires** →
**Exécuter quand même** qu'après téléchargement depuis la release officielle
et vérification du SHA-256 publié. Une signature de code est nécessaire pour
supprimer durablement cet avertissement de confiance; ne pas prétendre que le
contournement équivaut à une signature.
