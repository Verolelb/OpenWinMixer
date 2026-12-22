<p align="center">
  <img src="assets/logo.png" width="150" alt="Logo OpenWinMixer">
</p>

<h1 align="center">OpenWinMixer</h1>

<p align="center">
  Table de mixage Windows par application · Per-application Windows volume mixer
</p>

<p align="center">
  <b>Français</b> · <a href="#english">English</a>
</p>

<p align="center">
  <a href="https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Setup-1.3.0.exe">
    <img src="https://img.shields.io/badge/Download-Installer-2f6df6?logo=windows&logoColor=white" alt="Télécharger l'installateur OpenWinMixer">
  </a>
  <a href="https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Portable-1.3.0.exe">
    <img src="https://img.shields.io/badge/Download-Portable%20.exe-4b5563?logo=windows&logoColor=white" alt="Télécharger OpenWinMixer-Portable-1.3.0.exe">
  </a>
  <a href="https://paypal.me/NicolasDEROUSSEAUX">
    <img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-PayPal-2f6df6?logo=paypal&logoColor=white" alt="Buy me a coffee (PayPal)">
  </a>
</p>

<p align="center">
  <img src="assets/screenshots/main.png" width="720" alt="OpenWinMixer — fenêtre principale">
</p>

---

## Français

Table de mixage Windows **par application** : un curseur et un bouton muet pour
chaque programme qui fait du son, sur **toutes** les sorties audio de la
machine, y compris les applications que le mélangeur de Windows n'affiche pas.
Les **entrées audio** (micros, interfaces) ont leur propre mode : gain général,
mute et volume par application qui capte le son.

OpenWinMixer est une application de bureau en Python, sans compte, sans cloud et
sans publicité. Aucune donnée ne quitte la machine.

### Pourquoi certaines applications manquent dans Windows

Le mélangeur de Windows n'affiche que les applications qui possèdent une
**session audio active**. C'est pour cela que Discord, Reddit ou une application
juste lancée n'apparaît pas : tant qu'aucun son n'est joué, il n'y a rien à
régler. De plus :

- **Reddit installé en application (PWA)** utilise le moteur de Microsoft Edge :
  Windows le compte donc comme « Microsoft Edge », pas comme « Reddit ».
- Un onglet ou une PWA d'un même navigateur partage souvent une seule session
  audio : Windows ne permet pas de la séparer onglet par onglet.

OpenWinMixer contourne le premier problème : il affiche **toutes** les sessions
audio de **toutes les sorties** (même inactives), et permet d'**épingler** une
application ouverte pour la garder dans la table, avec son volume, avant même
qu'elle ne joue le moindre son.

### Prérequis et lancement

**Installateur (recommandé)** :
[télécharge `OpenWinMixer-Setup-1.3.0.exe`](https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Setup-1.3.0.exe),
puis double-clique dessus. Il installe OpenWinMixer pour ton compte (sans droits
administrateur), crée un raccourci dans le menu Démarrer et ajoute un
désinstalleur (Paramètres > Applications). Python n'est pas nécessaire.

**Version portable** :
[télécharge `OpenWinMixer-Portable-1.3.0.exe`](https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Portable-1.3.0.exe)
(ou passe par la page [Releases](https://github.com/Verolelb/OpenWinMixer/releases)),
puis double-clique dessus. Rien à installer, Python n'est pas nécessaire.

Dans les deux cas, Windows peut afficher un avertissement SmartScreen au premier
lancement (l'exécutable n'est pas signé) : clique sur « Informations
complémentaires » puis « Exécuter quand même ».

**Depuis les sources** : Windows 10/11 et Python 3.10 ou plus récent.

1. Double-clique sur **`OpenWinMixer.cmd`**.
2. Au premier lancement, `setup.cmd` crée l'environnement `.venv` et installe
   `pycaw` et `comtypes` (connexion Internet nécessaire une seule fois).

En ligne de commande :

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe openwinmixer.py
```

L'interface est actuellement en **français**.

### Utilisation

- **Sorties / Entrées** : bascule entre la table de mixage des sorties audio et
  celle des entrées (micros, interfaces, casques).
- **Sortie** (ou **Entrée**) : choisit le périphérique affiché, ou « Toutes les
  sorties » / « Toutes les entrées » pour mélanger les applications de tous les
  périphériques.
- **Curseur d'une application** : règle son volume en direct (0 à 100 %).
- **VU-mètre** sous chaque curseur : niveau réel du flux (vert → ambre → rouge).
- **Icône haut-parleur** : coupe / rétablit le son de l'application.
- **Icône marque-page** : épingle l'application. Elle reste affichée même sans
  session audio et retrouve son volume dès qu'elle en ouvre une. Clique à
  nouveau pour la retirer.
- **+ Ajouter une application** : liste les applications ouvertes (Discord,
  Reddit, etc.) et permet de les épingler, en Sorties comme en Entrées. Les
  fenêtres d'un navigateur apparaissent sous le nom de la page (par exemple
  « Reddit »), avec le nom du navigateur à côté : la tranche règle alors l'audio
  de ce navigateur, car Windows ne permet pas de séparer ses onglets.
- **× sur une piste** : retire la piste de la table sans effacer ses réglages.
  Elle reste disponible dans **+ Ajouter une application** pour la remettre.
- **Général** : volume principal de la sortie — ou gain du micro — sélectionné.
  Avec « Toutes les sorties/entrées », il règle la sortie — ou l'entrée — par
  défaut de Windows.
- **Définir par défaut** (à côté de **Sortie**) : fait du périphérique affiché la
  sortie par défaut de Windows. Les applications en **Sortie · Par défaut**
  suivent alors ce périphérique.
- **Mode Entrées** : chaque application qui utilise le micro apparaît avec son
  propre curseur, son mute et son VU-mètre. Les applications ouvertes
  apparaissent tout de suite, même avant d'utiliser le micro (« en attente de
  micro »), et restent réglables.
- **Actualiser** : relit immédiatement les sessions. L'application réagit
  d'elle-même dès qu'un logiciel ouvre une fenêtre ou une session audio
  (rafraîchissement de secours toutes les 1,2 s).
- **Mise à jour** (en bas à droite) : vérifie sur GitHub s'il existe une version
  plus récente. Au démarrage, une vérification silencieuse et rapide a lieu :
  si l'application est à jour, rien ne s'affiche ; sinon le bouton indique la
  nouvelle version et un message apparaît dans la barre d'état. Avec
  l'installateur, elle télécharge et lance le nouveau setup ; avec l'exe
  portable, elle remplace `OpenWinMixer.exe` puis relance l'application. Rien
  n'est installé sans une confirmation.
- **Sortie · Par défaut ▾** (sous chaque application) : choisit la sortie — ou
  l'entrée en mode Entrées — vers laquelle Windows envoie le son de cette
  application. « Par défaut » suit la sortie par défaut de Windows, dont le nom
  est affiché entre parenthèses. Demande Windows 10 1803 ou plus récent.
- **Mini mixer** (bouton de la fenêtre principale ou clic droit sur l'icône de
  la zone de notification, entrée **Mini mixer flottant**) : petite fenêtre
  flottante qui n'affiche que les icônes des applications, leur curseur et leur
  bouton muet. Elle a ses propres barres de défilement horizontale et
  verticale, se redimensionne librement et garde sa taille et sa position. Le
  bouton ↻ relit les sessions immédiatement.
- **Icône épingle de l'en-tête** : garde la fenêtre principale au premier plan
  (l'épingle devient bleue). Le mini mixer a sa propre épingle, active par
  défaut.

<p align="center">
  <img src="assets/screenshots/mini.png" width="520" alt="Mini mixer flottant">
</p>

Dès qu'une application ouvre une fenêtre, sa piste apparaît tout de suite en
« en attente d'audio » : le volume réglé avant qu'elle joue est appliqué dès le
début de sa session. Les applications fermées disparaissent d'elles-mêmes ;
les applications épinglées restent affichées.

### Comparé au mélangeur Windows et à EarTrumpet

Le **mélangeur de Windows** (Paramètres > Son > Mélangeur de volume) règle le
volume et la sortie de chaque application, mais seulement quand elle joue un
son. Il ne propose ni épinglage, ni volume par application sur les entrées, ni
mini mixer.

**EarTrumpet** (Microsoft Store) est la référence : volume et mute par
application, déplacement d'une application vers une autre sortie, changement
de sortie par défaut et raccourcis clavier. Il est plus mature et traduit en
plus de langues.

OpenWinMixer vise un autre usage :

- il affiche **toutes** les sessions, même inactives, et sur **toutes** les
  sorties ;
- il **épingle** une application silencieuse pour garder son volume à portée ;
- il règle le **volume par application sur les entrées** (micros) ;
- il propose un **mini mixer flottant** redimensionnable, toujours au premier
  plan si on le souhaite ;
- il **définit la sortie par défaut de Windows** en un clic ;
- il s'utilise sans rien installer : un seul `.exe`, et l'interface est en
  français.

Limites honnêtes : OpenWinMixer n'a **pas** de raccourcis clavier globaux, pas
d'égaliseur ni d'effets, et l'exécutable n'est pas signé. Pour ces usages, EarTrumpet reste le meilleur
choix ; les deux peuvent cohabiter.

### Icône, barre des tâches et zone de notification

Le logo `assets/logo.ico` sert d'icône à la fenêtre, à la barre des tâches et à
la zone de notification. Lancée depuis les sources, l'application utilise un
identifiant Windows propre (`Verolelb.OpenWinMixer.Source`), pour que la barre
des tâches n'affiche pas l'icône de Python ; l'exe installable utilise l'icône
intégrée à son fichier.

Si une ancienne icône Python reste épinglée dans la barre des tâches, dépingle
cet ancien raccourci puis relance `OpenWinMixer.cmd` : le bouton de
l'application en cours d'exécution utilise le logo, et tu peux l'épingler à
nouveau.

Fermer la fenêtre avec la croix **ne quitte pas** OpenWinMixer : l'application
continue de tourner et son icône reste dans la zone de notification (en bas à
droite, éventuellement dans le tiroir `^`).

- **Clic** (ou double-clic) sur l'icône : rouvre la fenêtre.
- **Clic droit** sur l'icône : menu **Ouvrir OpenWinMixer** / **Mini mixer
  flottant** / **Quitter OpenWinMixer**.
- Le bouton réduire classique envoie la fenêtre dans la barre des tâches ; la
  fermeture, elle, la masque dans la zone de notification.
- La configuration est enregistrée lors de la fermeture et lors de la sortie
  par le menu Quitter.

### Fichiers de configuration

- Préférences, sortie/entrée choisies et applications épinglées :
  `%APPDATA%\OpenWinMixer\config.json`
- Journal en cas d'erreur :
  `%LOCALAPPDATA%\OpenWinMixer\openwinmixer.log`

Ces fichiers restent sur l'ordinateur et ne sont pas versionnés.

### Limites connues

- **Onglets et PWA d'un même navigateur** : ils partagent la session audio du
  navigateur ; Windows ne permet pas de leur donner des volumes séparés. Pour
  retrouver Reddit dans la table, clique sur **+ Ajouter une application**,
  choisis la ligne **Reddit · Microsoft Edge** puis **Épingler** : la tranche
  « Reddit » règle l'audio de la fenêtre Reddit (et des autres onglets Edge,
  puisqu'ils partagent le même son).
- **Routage vers une autre sortie** : le choix du périphérique par application
  demande Windows 10 1803 ou plus récent. Certaines applications refusent de
  changer de périphérique en cours de lecture : relance leur lecture ou
  l'application.
- **Applications élevées (administrateur)** : leur volume reste réglable, mais
  leur nom peut apparaître comme « Processus N » si Windows refuse de lire le
  chemin de l'exécutable.
- Les volumes des applications **non épinglées** ne sont pas mémorisés par
  OpenWinMixer (Windows gère déjà les siens) ; épingle-les pour les conserver.

### Technique

- Python 3.10+ et Tkinter pour l'interface.
- Accès direct à **Core Audio / WASAPI** avec `pycaw` et `comtypes` :
  `IAudioSessionControl2`, `ISimpleAudioVolume`, `IAudioMeterInformation` et
  les endpoints de lecture/capture.
- Regroupement des sessions par exécutable ; les fenêtres de navigateur sont
  nommées par titre pour le sélecteur (Reddit, etc.).
- Icône de notification native via `Shell_NotifyIconW`, sans dépendance
  supplémentaire.
- Exécutables versionnés (`OpenWinMixer-Setup-<version>.exe`,
  `OpenWinMixer-Portable-<version>.exe`) : PyInstaller, Inno Setup
  (`installer.iss`) et `build_release.cmd`, qui met aussi à jour les liens de
  téléchargement du README.
- Accès réseau limité à la vérification de mise à jour (au démarrage et sur
  clic sur **Mise à jour**, requête à l'API GitHub) et au téléchargement de la
  release après confirmation.

### Soutenir le projet

Si OpenWinMixer vous rend service, le bouton **☕ Buy me a coffee** en haut de
ce README, et le même bouton dans la barre du bas de l'application, permettent
de soutenir le projet via PayPal.

### Licence

[MIT](LICENSE) — utilise, modifie et partage librement, en gardant le nom de
l'auteur et la licence.

### Auteur

[Verolelb](https://github.com/Verolelb)

---

## English

A **per-application** Windows volume mixer: one slider and one mute button for
every program that plays sound, across **all** the machine's audio outputs,
including apps that the Windows mixer does not show. **Audio inputs**
(microphones, interfaces) have their own mode: master gain, mute and per-app
volume for apps that capture sound.

OpenWinMixer is a Python desktop app with no account, no cloud and no ads. No
data leaves the machine.

> The user interface is currently in **French**. The code and this documentation
> are bilingual.

### Why some apps are missing from Windows

The Windows mixer only lists applications that own an **active audio session**.
That is why Discord, Reddit or a freshly launched app may be missing: until it
plays a sound, there is nothing to adjust. In addition:

- **Reddit installed as an app (PWA)** runs on the Microsoft Edge engine, so
  Windows reports it as “Microsoft Edge”, not “Reddit”.
- Tabs or PWAs of the same browser often share a single audio session: Windows
  cannot split it tab by tab.

OpenWinMixer works around the first problem: it lists **every** audio session on
**every** output (even inactive ones), and lets you **pin** a running app so it
stays in the mixer with its volume, before it plays a single sound.

### Requirements and launch

**Installer (recommended)**:
[download `OpenWinMixer-Setup-1.3.0.exe`](https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Setup-1.3.0.exe)
and double-click it. It installs OpenWinMixer for your account (no admin
rights), adds a Start Menu shortcut and an uninstaller (Settings > Apps). Python
is not needed.

**Portable build**:
[download `OpenWinMixer-Portable-1.3.0.exe`](https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Portable-1.3.0.exe)
(or use the [Releases](https://github.com/Verolelb/OpenWinMixer/releases) page)
and double-click it. Nothing to install, Python is not needed.

In both cases, Windows may show a SmartScreen warning on the first launch (the
executable is not signed): click “More info” then “Run anyway”.

**From source**: Windows 10/11 and Python 3.10 or newer.

1. Double-click **`OpenWinMixer.cmd`**.
2. On first launch, `setup.cmd` creates the `.venv` environment and installs
   `pycaw` and `comtypes` (an Internet connection is needed once).

From a terminal:

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe openwinmixer.py
```

### Usage

- **Outputs / Inputs**: switch between the playback mixer and the recording
  mixer (microphones, interfaces, headsets).
- **Output** (or **Input**): choose the displayed device, or “All outputs” /
  “All inputs” to mix apps across every device.
- **App slider**: adjusts its volume live (0 to 100%).
- **VU meter** below each slider: real stream level (green → amber → red).
- **Speaker icon**: mutes / unmutes the app.
- **Bookmark icon**: pins the app. It stays visible even without an audio
  session and gets its volume back as soon as it opens one. Click again to
  unpin.
- **+ Add an application**: lists running apps (Discord, Reddit, etc.) so you
  can pin them, in both Outputs and Inputs modes. Browser windows appear under
  the page title (for example “Reddit”), with the browser name next to it: the
  slider then controls that browser's audio, because Windows cannot split its
  tabs.
- **× on a track**: removes the track from the mixer without erasing its
  settings. It stays available in **+ Add an application** to put it back.
- **Master**: main volume of the selected output — or microphone gain. With
  “All outputs/inputs”, it adjusts the Windows default output — or input.
- **Set as default** (next to **Output**): makes the displayed device the
  Windows default output. Apps set to **Output · Default** then follow that
  device.
- **Inputs mode**: every app using the microphone appears with its own slider,
  mute and VU meter. Open apps appear right away, even before they use the
  microphone (“waiting for microphone”), and stay adjustable.
- **Refresh**: re-reads sessions immediately. The app reacts on its own as soon
  as a program opens a window or an audio session (fallback refresh every
  1.2 s).
- **Update** (bottom right): checks GitHub for a newer version. At startup a
  quick silent check runs: if the app is up to date, nothing appears; otherwise
  the button shows the new version and a message appears in the status bar.
  With the installer, it downloads and runs the new setup; with the portable
  exe, it replaces `OpenWinMixer.exe` and restarts the app. Nothing is
  installed without confirmation.
- **Output · Default ▾** (under each app): chooses the output — or the input in
  Inputs mode — that Windows sends this app's sound to. “Default” follows the
  Windows default output, whose name is shown in parentheses. Needs Windows 10
  1803 or newer.
- **Mini mixer** (button in the main window or right-click on the notification
  area icon, **Mini mixer flottant** entry): small floating window that only
  shows app icons, their slider and their mute button. It has its own
  horizontal and vertical scrollbars, resizes freely and keeps its size and
  position. Its ↻ button re-reads sessions immediately.
- **Header pin icon**: keeps the main window always on top (the pin turns
  blue). The mini mixer has its own pin, enabled by default.

<p align="center">
  <img src="assets/screenshots/mini.png" width="520" alt="Floating mini mixer">
</p>

As soon as an app opens a window, its track appears right away as “waiting for
audio”: the volume you set before it plays is applied when its session starts.
Closed apps disappear on their own; pinned apps remain visible.

### Compared with the Windows mixer and EarTrumpet

The **Windows mixer** (Settings > Sound > Volume mixer) adjusts each app's
volume and output device, but only while the app is playing sound. It has no
pinning, no per-app volume on inputs and no mini mixer.

**EarTrumpet** (Microsoft Store) is the reference: per-app volume and mute,
moving an app to another output, default output switching and keyboard
shortcuts. It is more mature and translated into more languages.

OpenWinMixer targets a different use:

- it lists **every** session, even inactive ones, on **every** output;
- it **pins** a silent app to keep its volume within reach;
- it sets **per-app volume on inputs** (microphones);
- it has a resizable **floating mini mixer**, always on top if you want;
- it **sets the Windows default output** in one click;
- nothing to install: a single `.exe`, with a French interface.

Honest limits: OpenWinMixer has **no** global keyboard shortcuts, no equalizer
or effects, and its executable is not signed. For those uses, EarTrumpet remains the best pick; both can run
together.

### Icon, taskbar and notification area

The `assets/logo.ico` logo is used for the window, the taskbar and the
notification area. When run from source, the app uses its own Windows
AppUserModelID (`Verolelb.OpenWinMixer.Source`) so the taskbar does not show
the Python icon; the installable exe uses the icon embedded in the file.

If an old Python icon remains pinned to the taskbar, unpin that old shortcut and
relaunch `OpenWinMixer.cmd`: the running app's button now uses the logo, and you
can pin it again.

Closing the window with the X **does not quit** OpenWinMixer: the app keeps
running and its icon stays in the notification area (bottom right, possibly in
the `^` overflow).

- **Click** (or double-click) the icon: reopen the window.
- **Right-click** the icon: **Open OpenWinMixer** / **Mini mixer flottant** /
  **Quit OpenWinMixer** menu.
- The regular minimize button sends the window to the taskbar; closing hides it
  in the notification area.
- Configuration is saved when closing and when quitting from the menu.

### Configuration files

- Preferences, selected output/input and pinned apps:
  `%APPDATA%\OpenWinMixer\config.json`
- Error log:
  `%LOCALAPPDATA%\OpenWinMixer\openwinmixer.log`

These files stay on the computer and are not versioned.

### Known limitations

- **Tabs and PWAs of the same browser**: they share the browser's audio session;
  Windows does not allow separate volumes. To get Reddit into the mixer, click
  **+ Add an application**, choose the **Reddit · Microsoft Edge** row and click
  **Pin**: the “Reddit” strip controls the Reddit window's audio (and other Edge
  tabs, since they share the same sound).
- **Routing to another output**: choosing a device per app needs Windows 10
  1803 or newer. Some apps refuse to change device while playing: restart
  playback or the app.
- **Elevated apps (administrator)**: their volume can still be adjusted, but
  their name may appear as “Process N” if Windows refuses to read the executable
  path.
- Volumes of **unpinned** apps are not remembered by OpenWinMixer (Windows
  already manages its own); pin them to keep their volume.

### Technical notes

- Python 3.10+ and Tkinter for the UI.
- Direct **Core Audio / WASAPI** access through `pycaw` and `comtypes`:
  `IAudioSessionControl2`, `ISimpleAudioVolume`, `IAudioMeterInformation` and
  render/capture endpoints.
- Sessions are grouped by executable; browser windows are named by title for
  the picker (Reddit, etc.).
- Native notification icon through `Shell_NotifyIconW`, with no extra
  dependency.
- Versioned executables (`OpenWinMixer-Setup-<version>.exe`,
  `OpenWinMixer-Portable-<version>.exe`): PyInstaller, Inno Setup
  (`installer.iss`) and `build_release.cmd`, which also updates the README
  download links.
- Network access limited to the update check (at startup and on an **Update**
  click, GitHub API request) and the release download after confirmation.

### Support the project

If OpenWinMixer is useful to you, the **☕ Buy me a coffee** button at the top of
this README, and the same button in the bottom bar of the app, let you support
the project through PayPal.

### License

[MIT](LICENSE) — use, modify and share freely, keeping the author's name and
the license.

### Author

[Verolelb](https://github.com/Verolelb)
