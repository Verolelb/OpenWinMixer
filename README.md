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
  <a href="https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Setup-1.6.4.exe">
    <img src="https://img.shields.io/badge/Download-Installer-2f6df6?logo=windows&logoColor=white" alt="Télécharger l'installateur OpenWinMixer">
  </a>
  <a href="https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Portable-1.6.4.exe">
    <img src="https://img.shields.io/badge/Download-Portable%20.exe-4b5563?logo=windows&logoColor=white" alt="Télécharger OpenWinMixer-Portable-1.6.4.exe">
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

**Bienvenue !** OpenWinMixer est un tout jeune projet open source : une petite
table de mixage pour Windows qui donne **un curseur de volume et un bouton
muet à chaque application**, sur toutes les sorties audio de l'ordinateur —
casque, enceintes, écran — et aussi sur les micros.

Pas de compte, pas de cloud, pas de publicité : tout se passe sur votre
ordinateur.

### En deux minutes : à quoi ça sert ?

Windows sait régler le son application par application, mais son mélangeur est
caché dans les Paramètres et ne montre que les programmes qui jouent un son au
moment où on regarde. OpenWinMixer affiche tout dans une seule fenêtre :

- **Chaque application qui fait du son** a sa ligne avec un curseur (0 à 100 %),
  un bouton muet et un petit vu-mètre qui montre le niveau réel.
- **Les applications silencieuses restent visibles** : une application ouverte
  apparaît tout de suite, même avant de jouer le moindre son. On peut régler
  son volume à l'avance.
- **On épingle une application** pour la garder dans la table en permanence,
  avec son volume, même quand elle est fermée ou muette.
- **On choisit la sortie de chaque application** : envoyer Spotify dans le
  casque et le jeu dans les enceintes, par exemple.
- **Mode Entrées** : le même principe pour les micros — volume général, mute
  et volume par application qui utilise le micro (Discord, jeu, etc.).
- **Un mini mixer flottant** : une petite fenêtre toujours à portée de main,
  avec juste les icônes, les curseurs, les boutons muet et un vu-mètre sous
  chaque curseur. Tout en haut, le curseur **Général** règle le volume
  principal du périphérique choisi. Redimensionnez-la
  librement (ou tirez la poignée en bas à droite) : icônes, curseurs et
  boutons grandissent ou rétrécissent tous proportionnellement.
- **Boutons en clair** : **Démarrer avec Windows** (lance l'application à
  l'ouverture de votre session) et **Premier plan** (garde la fenêtre au-dessus
  des autres), directement dans la fenêtre.
- **Dix langues** : français, anglais, espagnol, italien, polonais, russe,
  chinois, allemand, portugais et japonais, avec le bouton **Langue**.
- **Barre de titre sombre** : la fenêtre principale, le mini mixer et les
  dialogues ont une barre de titre foncée, assortie au thème de l'application.
- **Mise à jour intégrée** : l'application vérifie elle-même si une version
  plus récente existe sur GitHub.

<p align="center">
  <img src="assets/screenshots/mini.png" width="520" alt="Mini mixer flottant">
</p>

### Comment ça marche ?

Pour bien comprendre l'application, il suffit de connaître trois idées.

1. **La session audio.** Quand un programme joue un son (ou utilise un micro),
   Windows crée pour lui une « session audio ». OpenWinMixer lit ces sessions
   et les regroupe par application : une application = une ligne dans la table.
   Une application sans session n'apparaît pas toute seule, car Windows ne
   donne rien à régler pour elle.
2. **Les états d'une ligne.** Une ligne peut être :
   - **en lecture** : l'application émet du son en ce moment ;
   - **silencieux** : elle a une session audio, mais ne joue rien pour l'instant ;
   - **en attente d'audio** (ou **en attente de micro** en mode Entrées) :
     l'application est ouverte mais n'a pas encore de session. Le curseur reste
     actif : le volume choisi sera appliqué dès que le son démarre ;
   - **épinglée** (icône marque-page bleue) : la ligne reste dans la table même
     quand l'application se ferme, et retrouve son volume quand elle revient.
3. **Le périphérique.** En haut, le menu **Sortie** (ou **Entrée**) choisit le
   périphérique affiché. « Toutes les sorties » regroupe les applications de
   tous les périphériques dans une seule table.

Rien n'est magique : OpenWinMixer ne crée pas de son, il règle celui des
autres, avec les outils audio officiels de Windows.

### Premier démarrage, pas à pas

#### Étape 1 — Télécharger et lancer

Deux choix, pour le même résultat :

- **L'installateur (recommandé)** :
  [télécharger `OpenWinMixer-Setup-1.6.4.exe`](https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Setup-1.6.4.exe),
  puis double-cliquer dessus. Il installe OpenWinMixer pour votre compte
  (aucun droit administrateur demandé), ajoute un raccourci dans le menu
  Démarrer et un désinstalleur dans **Paramètres > Applications**.
- **La version portable** :
  [télécharger `OpenWinMixer-Portable-1.6.4.exe`](https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Portable-1.6.4.exe)
  (ou passer par la page [Releases](https://github.com/Verolelb/OpenWinMixer/releases)),
  puis double-cliquer dessus. Rien à installer.

Dans les deux cas, Python n'est pas nécessaire. Au premier lancement, Windows
peut afficher un avertissement bleu **SmartScreen** : l'exécutable n'est pas
signé (cela coûte cher et le projet est tout jeune). Cliquez sur
**« Informations complémentaires »** puis **« Exécuter quand même »**.

> **Depuis les sources** (pour les curieux ou les développeurs) : Windows 10/11
> et Python 3.10 ou plus récent. Double-cliquez sur **`OpenWinMixer.cmd`** : au
> premier lancement, `setup.cmd` crée l'environnement `.venv` et installe
> `pycaw`, `comtypes` et `pillow` (connexion Internet nécessaire une seule
> fois).

#### Étape 2 — Découvrir la fenêtre

À l'ouverture, vous voyez la table de mixage :

- en haut à gauche, les onglets **Sorties** et **Entrées**, et le numéro de
  version à droite du nom **OpenWinMixer** ;
- en haut, le menu du périphérique, le bouton **Définir par défaut**, le
  curseur **Général** (volume du périphérique choisi) et le bouton
  **Actualiser** ;
- en dessous, la liste **APPLICATIONS** : une ligne par application ;
- sous ces contrôles, les boutons **Démarrer avec Windows** et
  **Premier plan**, puis le bouton **Langue** à droite ;
- tout en bas, la barre d'état et le bouton **Mise à jour**.

Au tout premier lancement, la liste peut être presque vide ou ne montrer que
les « Sons système Windows » : c'est normal, seules les applications qui
émettent un son apparaissent. La suite montre comment ajouter les autres.

#### Étape 3 — Régler le volume d'une application qui joue déjà

1. Lancez de la musique dans votre application habituelle (navigateur, lecteur,
   jeu…).
2. Revenez sur OpenWinMixer : la ligne de l'application apparaît toute seule,
   avec son icône et le texte « en lecture ».
3. Déplacez son curseur : le volume change immédiatement.
4. Cliquez sur l'icône **haut-parleur** pour couper / rétablir le son de cette
   application seulement.

Le vu-mètre sous le curseur bouge quand l'application émet du son : vert pour
un niveau normal, ambre puis rouge quand ça monte fort.

#### Étape 4 — Ajouter une application qui ne fait pas encore de son

C'est le cas de Discord au repos, ou d'une application qu'on veut préparer
avant de l'utiliser.

1. Cliquez sur **+ Ajouter une application** (bouton bleu en haut à droite).
2. Tapez son nom dans la recherche, par exemple « Discord ».
3. Sélectionnez la ligne puis cliquez sur **Épingler** (ou double-cliquez
   dessus).

La ligne apparaît tout de suite dans la table, avec la mention **« en attente
d'audio »**. Réglez son volume maintenant : quand l'application créera sa
session audio, le volume choisi sera appliqué automatiquement. L'icône
**marque-page** de la ligne la garde dans la table même quand elle se ferme.

#### Étape 5 — Régler le son du micro (mode Entrées)

1. Cliquez sur l'onglet **Entrées**, en haut à gauche.
2. Choisissez le micro dans le menu **Entrée**.
3. Le curseur **Général** règle le gain du micro ; chaque application qui
   utilise le micro a sa propre ligne, avec son curseur et son bouton muet.
4. Comme en Sorties, **+ Ajouter une application** épingle une application
   ouverte avant même qu'elle utilise le micro (« en attente de micro »).

#### Étape 6 — Utiliser le mini mixer

Cliquez sur **Mini mixer** en haut à droite (ou faites un clic droit sur
l'icône d'OpenWinMixer dans la zone de notification, puis **Mini mixer
flottant**). Une petite fenêtre flottante affiche uniquement les icônes, les
curseurs, les boutons muet et un vu-mètre sous chaque curseur (vert → ambre →
rouge). Tout en haut, le curseur **Général** (et son bouton muet) règle le
volume principal du périphérique choisi, comme dans la fenêtre principale.
Elle reste au premier plan si vous le souhaitez
(icône épingle) et garde sa taille et sa position.

**Elle se redimensionne vraiment comme vous voulez** : tirez ses bords ou ses
coins. Tout le contenu suit proportionnellement, comme un zoom : les icônes,
les curseurs (piste et poignée), les boutons muet, l'épingle et le bouton ↻
grandissent ou rétrécissent ensemble. Les applications se répartissent
automatiquement en colonnes et en lignes pour remplir au mieux la fenêtre ;
si elle devient vraiment trop petite, des barres de défilement apparaissent.
Le bouton **↻** relit les sessions immédiatement.

#### Étape 7 — Fermer, rouvrir, quitter

- La **croix** de la fenêtre **ne quitte pas** OpenWinMixer : l'application
  continue de tourner et son icône reste dans la zone de notification (en bas à
  droite, éventuellement dans le tiroir `^`). Un **clic** sur l'icône rouvre la
  fenêtre.
- Un **clic droit** sur l'icône ouvre le menu **Ouvrir OpenWinMixer** /
  **Mini mixer flottant** / **Quitter OpenWinMixer**.
- Le bouton **réduire** classique envoie la fenêtre dans la barre des tâches.
- Vos réglages et vos applications épinglées sont enregistrés à la fermeture et
  à la sortie par le menu **Quitter**.
- **Démarrer avec Windows** : cliquez sur ce bouton (il devient bleu) pour
  lancer OpenWinMixer automatiquement à chaque ouverture de votre session
  Windows. Cliquez à nouveau pour désactiver.
- **Premier plan** : cliquez sur ce bouton (il devient bleu) pour garder la
  fenêtre principale au-dessus des autres fenêtres. Le mini mixer a sa propre
  épingle, active par défaut.
- **Langue** : cliquez sur le bouton **Langue** puis choisissez parmi français,
  anglais, espagnol, italien, polonais, russe, chinois, allemand, portugais et
  japonais. Toute l'interface change immédiatement et le choix est enregistré.

### Comprendre chaque bouton de la fenêtre

| Élément | À quoi ça sert |
| --- | --- |
| **Sorties / Entrées** | Bascule entre la table des sorties audio (casque, enceintes) et celle des entrées (micros, interfaces). |
| **Sortie / Entrée** (menu) | Choisit le périphérique affiché, ou « Toutes les sorties / entrées » pour mélanger les applications de tous les périphériques. |
| **Définir par défaut** | Fait du périphérique affiché la sortie (ou l'entrée) par défaut de Windows. |
| **Général** (curseur + mute) | Volume principal du périphérique affiché — ou gain du micro. Avec « Toutes les sorties / entrées », il règle le périphérique par défaut de Windows. |
| **Actualiser** | Relit immédiatement les sessions. L'application réagit déjà d'elle-même dès qu'un logiciel ouvre une fenêtre ou une session audio (rafraîchissement de secours toutes les 1,2 s). |
| **+ Ajouter une application** | Liste les applications ouvertes pour les épingler, en Sorties comme en Entrées. |
| **Curseur d'une application** | Règle son volume en direct (0 à 100 %). Toujours actif, même sans son. |
| **Vu-mètre** | Niveau réel du flux : vert → ambre → rouge. Le mini mixer en affiche un sous chaque curseur. |
| **Icône haut-parleur** | Coupe / rétablit le son de l'application. |
| **Icône marque-page** | Épingle l'application : elle reste affichée sans session audio et retrouve son volume dès qu'elle en ouvre une. Cliquer à nouveau pour la retirer. |
| **× sur une ligne** | Retire la ligne de la table **sans effacer ses réglages**. Elle reste disponible dans **+ Ajouter une application** pour la remettre. |
| **Sortie · Par défaut ▾** (sous chaque application) | Choisit la sortie — ou l'entrée en mode Entrées — vers laquelle Windows envoie le son de cette application. « Par défaut » suit la sortie par défaut de Windows, dont le nom est affiché entre parenthèses. Demande Windows 10 1803 ou plus récent. |
| **Démarrer avec Windows** | Lance OpenWinMixer automatiquement à l'ouverture de votre session Windows (bouton bleu = activé). Cliquer à nouveau pour désactiver. |
| **Premier plan** | Garde la fenêtre principale au-dessus des autres fenêtres (bouton bleu = activé). Le mini mixer a sa propre épingle, active par défaut. |
| **Langue** | Choisit la langue de l'interface : français, anglais, espagnol, italien, polonais, russe, chinois, allemand, portugais ou japonais. Le changement est immédiat et enregistré. |
| **Mini mixer** | Ouvre ou ferme la petite fenêtre flottante. Redimensionnez-la librement : tout son contenu (icônes, curseurs, boutons) s'adapte proportionnellement. Le curseur **Général** du mini mixer règle le volume principal du périphérique choisi. |
| **Mise à jour** | Vérifie sur GitHub s'il existe une version plus récente. Au démarrage, une vérification silencieuse et rapide a lieu : si l'application est à jour, rien ne s'affiche ; sinon le bouton indique la nouvelle version et un message apparaît dans la barre d'état. Avec l'installateur, elle télécharge et lance le nouveau setup ; avec l'exe portable, elle remplace `OpenWinMixer.exe` puis relance l'application. Rien n'est installé sans confirmation. |

Dès qu'une application ouvre une fenêtre, sa ligne apparaît tout de suite en
« en attente d'audio » : le volume réglé avant qu'elle joue est appliqué dès le
début de sa session. Les applications fermées disparaissent d'elles-mêmes ;
les applications épinglées restent affichées.

### Trois usages concrets

- **Discord trop fort pendant un jeu** : dans **Sorties**, repérez la ligne
  Discord, baissez son curseur, ou coupez-la avec le haut-parleur. Le jeu n'est
  pas touché.
- **Spotify dans le casque, le jeu dans les enceintes** : sous la ligne
  Spotify, ouvrez le menu **Sortie · Par défaut ▾** et choisissez le casque.
  Sous le jeu, choisissez les enceintes (ou laissez « Par défaut »).
- **Baisser votre micro uniquement pour Discord** : passez en **Entrées**,
  cliquez sur **+ Ajouter une application**, épinglez Discord, puis réglez son
  curseur. Les autres applications gardent le gain **Général**.

### Questions fréquentes

**Pourquoi mon application n'apparaît-elle pas dans la liste ?**
Elle n'a probablement pas encore de session audio (elle ne joue rien et
n'utilise pas le micro). Cliquez sur **+ Ajouter une application** et épinglez-la
pour la garder dans la table.

**Pourquoi la liste est-elle vide au premier lancement ?**
Parce qu'aucune application n'émet de son pour l'instant. Lancez une musique ou
une vidéo, la ligne apparaît aussitôt. Le bouton **Actualiser** force une
relecture.

**Le curseur Général est-il grisé ?**
Non, il reste toujours actif : avec « Toutes les sorties » ou « Toutes les
entrées », il règle le périphérique par défaut de Windows.

**Reddit n'apparaît pas sous son nom.**
Une application installée depuis Edge (PWA) utilise le moteur de Microsoft
Edge : Windows la compte comme « Microsoft Edge ». Cliquez sur **+ Ajouter une
application** : les fenêtres du navigateur apparaissent sous le nom de la page
(par exemple « Reddit »), avec le nom du navigateur à côté. La ligne règle
alors l'audio de ce navigateur, car Windows ne permet pas de séparer ses onglets.

**L'application est-elle un virus ? Pourquoi cet avertissement Windows ?**
Non. Le code est ouvert et public, et l'exécutable n'est pas signé : Windows
affiche donc un avertissement SmartScreen pour tout logiciel non signé. La
seule connexion réseau d'OpenWinMixer sert à vérifier les mises à jour sur
GitHub (au démarrage, sur clic sur **Mise à jour**, et pour télécharger une
release après confirmation). Aucune autre donnée ne quitte la machine.

**Où sont mes réglages ? Comment désinstaller ?**
Les réglages sont dans `%APPDATA%\OpenWinMixer\config.json` (voir
[Fichiers de configuration](#fichiers-de-configuration)). Pour désinstaller
l'installateur : **Paramètres > Applications > OpenWinMixer > Désinstaller**.
Pour la version portable : supprimez simplement le fichier `.exe`.

**J'ai retiré une ligne avec ×, ai-je perdu mes réglages ?**
Non : la ligne disparaît de la table mais reste disponible dans **+ Ajouter
une application** pour être remise. Seules les applications épinglées gardent
leur volume d'une session à l'autre.

### Un projet tout jeune : vos retours comptent

OpenWinMixer débute. Si quelque chose ne marche pas comme prévu, si une
application est mal reconnue ou si une idée vous manque, ouvrez un ticket sur
la page [Issues](https://github.com/Verolelb/OpenWinMixer/issues) : décrivez ce
que vous faisiez, le résultat obtenu et, si possible, joignez le journal
`%LOCALAPPDATA%\OpenWinMixer\openwinmixer.log`. Les propositions de code
(pull requests) sont aussi bienvenues.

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
d'égaliseur ni d'effets, et l'exécutable n'est pas signé. Pour ces usages,
EarTrumpet reste le meilleur choix ; les deux peuvent cohabiter.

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

### Fichiers de configuration

- Préférences (dont la langue de l'interface), sortie/entrée choisies et
  applications épinglées : `%APPDATA%\OpenWinMixer\config.json`
- Journal en cas d'erreur :
  `%LOCALAPPDATA%\OpenWinMixer\openwinmixer.log`
- Démarrage automatique (seulement si l'option est cochée) : valeur
  `OpenWinMixer` dans `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`,
  supprimée à la désinstallation.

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
- Mini mixer mis à l'échelle proportionnellement à sa fenêtre ; icônes lissées
  avec Pillow.
- Interface traduite en dix langues (`mixer/locales/`), langue choisie par le
  bouton **Langue** et enregistrée dans `config.json`.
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

**Welcome!** OpenWinMixer is a brand-new open source project: a small Windows
volume mixer that gives **every application its own volume slider and mute
button**, across all audio outputs of the computer — headphones, speakers,
monitor — and also on microphones.

No account, no cloud, no ads: everything stays on your computer.

### In two minutes: what is it for?

Windows can adjust sound app by app, but its mixer is buried in Settings and
only shows programs that are playing sound at the moment you look. OpenWinMixer
shows everything in one window:

- **Every app that makes sound** gets a row with a slider (0 to 100%), a mute
  button and a small VU meter showing the real level.
- **Silent apps stay visible**: an open app appears right away, even before it
  plays a single sound. You can set its volume in advance.
- **You can pin an app** to keep it in the mixer permanently, with its volume,
  even when it is closed or silent.
- **You choose each app's output**: send Spotify to your headphones and the
  game to your speakers, for example.
- **Inputs mode**: the same idea for microphones — master gain, mute and
  per-app volume for apps using the mic (Discord, games, etc.).
- **A floating mini mixer**: a small always-within-reach window with just app
  icons, sliders, mute buttons and a VU meter under each slider. At the very
  top, the **Master** slider sets the main volume of the selected device.
  Resize it freely (or drag the grip in the
  bottom-right corner): icons, sliders and buttons all grow or shrink
  proportionally.
- **Plain-text buttons**: **Start with Windows** (launches the app when you sign
  in) and **Always on top** (keeps the window above others), right in the main
  window.
- **Ten languages**: French, English, Spanish, Italian, Polish, Russian,
  Chinese, German, Portuguese and Japanese, with the **Language** button.
- **Dark title bar**: the main window, the mini mixer and dialogs use a dark
  title bar that matches the app theme.
- **Built-in update**: the app checks by itself whether a newer version exists
  on GitHub.

<p align="center">
  <img src="assets/screenshots/mini.png" width="520" alt="Floating mini mixer">
</p>

### How it works

Three ideas are enough to understand the app.

1. **The audio session.** When a program plays sound (or uses a microphone),
   Windows creates an "audio session" for it. OpenWinMixer reads these sessions
   and groups them by application: one app = one row in the mixer. An app
   without a session does not show up on its own, because Windows gives
   nothing to adjust for it.
2. **Row states.** A row can be:
   - **playing**: the app is emitting sound right now;
   - **silent**: it has an audio session, but plays nothing for now;
   - **waiting for audio** (or **waiting for microphone** in Inputs mode): the
     app is open but has no session yet. The slider stays active: the chosen
     volume is applied as soon as sound starts;
   - **pinned** (blue bookmark icon): the row stays in the mixer even when the
     app closes, and gets its volume back when it returns.
3. **The device.** At the top, the **Output** (or **Input**) menu chooses the
   displayed device. "All outputs" gathers apps from every device in a single
   mixer.

There is no trick: OpenWinMixer does not create sound, it only adjusts other
apps' sound through the official Windows audio interfaces.

### First launch, step by step

#### Step 1 — Download and launch

Two choices, same result:

- **Installer (recommended)**:
  [download `OpenWinMixer-Setup-1.6.4.exe`](https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Setup-1.6.4.exe)
  and double-click it. It installs OpenWinMixer for your account (no admin
  rights needed), adds a Start Menu shortcut and an uninstaller in
  **Settings > Apps**.
- **Portable build**:
  [download `OpenWinMixer-Portable-1.6.4.exe`](https://github.com/Verolelb/OpenWinMixer/releases/latest/download/OpenWinMixer-Portable-1.6.4.exe)
  (or use the [Releases](https://github.com/Verolelb/OpenWinMixer/releases) page),
  then double-click it. Nothing to install.

In both cases, Python is not needed. On first launch, Windows may show a blue
**SmartScreen** warning: the executable is not signed (code signing is
expensive and the project is brand new). Click **"More info"** then
**"Run anyway"**.

> **From source** (for the curious or developers): Windows 10/11 and Python
> 3.10 or newer. Double-click **`OpenWinMixer.cmd`**: on first launch,
> `setup.cmd` creates the `.venv` environment and installs `pycaw`,
> `comtypes` and `pillow` (an Internet connection is needed once).

#### Step 2 — Discover the window

When it opens, you see the mixer:

- top left, the **Outputs** and **Inputs** tabs, and the version number to
  the right of the **OpenWinMixer** name;
- at the top, the device menu, the **Set as default** button, the **Master**
  slider (volume of the selected device) and the **Refresh** button;
- below, the **APPLICATIONS** list: one row per app;
- below these controls, the **Start with Windows** and **Always on top**
  buttons, then the **Language** button on the right;
- at the bottom, the status bar and the **Update** button.

On the very first launch, the list may be almost empty or only show "Windows
system sounds": this is normal, only apps that make sound appear on their own.
The next steps show how to add the others.

#### Step 3 — Adjust the volume of an app that is already playing

1. Play music in your usual app (browser, player, game…).
2. Go back to OpenWinMixer: the app's row appears on its own, with its icon
   and the word "playing".
3. Drag its slider: the volume changes immediately.
4. Click the **speaker** icon to mute / unmute that app only.

The VU meter under the slider moves when the app emits sound: green for a
normal level, amber then red when it gets loud.

#### Step 4 — Add an app that is not playing sound yet

This is the case for Discord at rest, or an app you want to prepare before
using it.

1. Click **+ Add an application** (blue button at the top right).
2. Type its name in the search box, for example "Discord".
3. Select the row then click **Pin** (or double-click it).

The row appears right away in the mixer, marked **"waiting for audio"**. Set
its volume now: when the app creates its audio session, the chosen volume is
applied automatically. The **bookmark** icon on the row keeps it in the mixer
even when the app closes.

#### Step 5 — Adjust microphone sound (Inputs mode)

1. Click the **Inputs** tab, top left.
2. Choose the microphone in the **Input** menu.
3. The **Master** slider sets microphone gain; every app using the microphone
   has its own row, with its slider and mute button.
4. As in Outputs, **+ Add an application** pins an open app even before it
   uses the microphone ("waiting for microphone").

#### Step 6 — Use the mini mixer

Click **Mini mixer** at the top right (or right-click the OpenWinMixer icon in
the notification area, then **Mini mixer flottant**). A small floating window
shows only icons, sliders, mute buttons and a VU meter under each slider
(green → amber → red). At the very top, the **Master** slider (and its mute
button) sets the main volume of the selected device, as in the main window.
It stays on top if you want (pin
icon) and keeps its size and position.

**Resize it exactly as you like**: drag its edges or corners. Everything inside
follows proportionally, like a zoom: icons, sliders (track and knob), mute
buttons, the pin and the ↻ button grow or shrink together. Apps are laid out
automatically in columns and rows to fill the window as best as possible; if
it gets really too small, scrollbars appear. The **↻** button re-reads sessions
immediately.

#### Step 7 — Close, reopen, quit

- The window **X does not quit** OpenWinMixer: the app keeps running and its
  icon stays in the notification area (bottom right, possibly in the `^`
  overflow). A **click** on the icon reopens the window.
- A **right-click** on the icon opens the **Open OpenWinMixer** / **Mini mixer
  flottant** / **Quit OpenWinMixer** menu.
- The regular **minimize** button sends the window to the taskbar.
- Your settings and pinned apps are saved when closing and when quitting from
  the menu.
- **Start with Windows**: click this button (it turns blue) to launch
  OpenWinMixer automatically whenever you sign in to Windows. Click again to
  turn it off.
- **Always on top**: click this button (it turns blue) to keep the main window
  above other windows. The mini mixer has its own pin, enabled by default.
- **Language**: click the **Language** button and pick French, English,
  Spanish, Italian, Polish, Russian, Chinese, German, Portuguese or Japanese.
  The whole interface changes immediately and the choice is saved.

### What every button in the window does

| Element | What it does |
| --- | --- |
| **Outputs / Inputs** | Switches between the playback mixer (headphones, speakers) and the recording mixer (microphones, interfaces). |
| **Output / Input** (menu) | Chooses the displayed device, or "All outputs / inputs" to mix apps across every device. |
| **Set as default** | Makes the displayed device the Windows default output (or input). |
| **Master** (slider + mute) | Main volume of the selected device — or microphone gain. With "All outputs / inputs", it adjusts the Windows default device. |
| **Refresh** | Re-reads sessions immediately. The app already reacts on its own as soon as a program opens a window or an audio session (fallback refresh every 1.2 s). |
| **+ Add an application** | Lists running apps so you can pin them, in both Outputs and Inputs modes. |
| **App slider** | Adjusts its volume live (0 to 100%). Always active, even without sound. |
| **VU meter** | Real stream level: green → amber → red. The mini mixer shows one under each slider. |
| **Speaker icon** | Mutes / unmutes the app. |
| **Bookmark icon** | Pins the app: it stays visible without an audio session and gets its volume back as soon as it opens one. Click again to unpin. |
| **× on a row** | Removes the row from the mixer **without erasing its settings**. It stays available in **+ Add an application** to put it back. |
| **Output · Default ▾** (under each app) | Chooses the output — or input in Inputs mode — that Windows sends this app's sound to. "Default" follows the Windows default output, whose name is shown in parentheses. Needs Windows 10 1803 or newer. |
| **Start with Windows** | Launches OpenWinMixer automatically when you sign in to Windows (blue button = on). Click again to turn it off. |
| **Always on top** | Keeps the main window above other windows (blue button = on). The mini mixer has its own pin, enabled by default. |
| **Language** | Chooses the interface language: French, English, Spanish, Italian, Polish, Russian, Chinese, German, Portuguese or Japanese. The change is immediate and saved. |
| **Mini mixer** | Opens or closes the small floating window. Resize it freely: all its content (icons, sliders, buttons) scales proportionally. The mini mixer's **Master** slider sets the main volume of the selected device. |
| **Update** | Checks GitHub for a newer version. At startup a quick silent check runs: if the app is up to date, nothing appears; otherwise the button shows the new version and a message appears in the status bar. With the installer, it downloads and runs the new setup; with the portable exe, it replaces `OpenWinMixer.exe` and restarts the app. Nothing is installed without confirmation. |

As soon as an app opens a window, its row appears right away as "waiting for
audio": the volume you set before it plays is applied when its session starts.
Closed apps disappear on their own; pinned apps remain visible.

### Three real-life examples

- **Discord too loud during a game**: in **Outputs**, find the Discord row,
  lower its slider or mute it with the speaker icon. The game is untouched.
- **Spotify in headphones, game on speakers**: under the Spotify row, open the
  **Output · Default ▾** menu and choose the headphones. Under the game, choose
  the speakers (or leave "Default").
- **Lower your microphone for Discord only**: switch to **Inputs**, click
  **+ Add an application**, pin Discord, then set its slider. Other apps keep
  the **Master** gain.

### Frequently asked questions

**Why doesn't my app show up in the list?**
It probably has no audio session yet (it plays nothing and does not use the
microphone). Click **+ Add an application** and pin it to keep it in the mixer.

**Why is the list empty on first launch?**
Because no app is emitting sound for now. Play music or a video and the row
appears at once. The **Refresh** button forces a re-read.

**Is the Master slider greyed out?**
No, it is always active: with "All outputs" or "All inputs", it adjusts the
Windows default device.

**Reddit does not appear under its own name.**
An app installed from Edge (PWA) uses the Microsoft Edge engine: Windows counts
it as "Microsoft Edge". Click **+ Add an application**: browser windows appear
under the page title (for example "Reddit"), with the browser name next to it.
The row then controls that browser's audio, because Windows cannot split its
tabs.

**Is the app a virus? Why does Windows warn me?**
No. The code is open and public, and the executable is not signed: Windows
shows a SmartScreen warning for any unsigned software. The only network
connection OpenWinMixer makes is to check for updates on GitHub (at startup, on
the **Update** click, and to download a release after confirmation). No other
data leaves the machine.

**Where are my settings? How do I uninstall?**
Settings are in `%APPDATA%\OpenWinMixer\config.json` (see
[Configuration files](#configuration-files)). To uninstall the installed
version: **Settings > Apps > OpenWinMixer > Uninstall**. For the portable
build: just delete the `.exe` file.

**I removed a row with ×, did I lose my settings?**
No: the row disappears from the mixer but stays available in **+ Add an
application** to put it back. Only pinned apps keep their volume from one
session to the next.

### A brand-new project: your feedback matters

OpenWinMixer is just getting started. If something does not work as expected,
if an app is misidentified or if you miss a feature, open a ticket on the
[Issues](https://github.com/Verolelb/OpenWinMixer/issues) page: describe what
you were doing, the result you got and, if possible, attach the log
`%LOCALAPPDATA%\OpenWinMixer\openwinmixer.log`. Code contributions (pull
requests) are welcome too.

### Why some apps are missing from Windows

The Windows mixer only lists applications that own an **active audio session**.
That is why Discord, Reddit or a freshly launched app may be missing: until it
plays a sound, there is nothing to adjust. In addition:

- **Reddit installed as an app (PWA)** runs on the Microsoft Edge engine, so
  Windows reports it as "Microsoft Edge", not "Reddit".
- Tabs or PWAs of the same browser often share a single audio session: Windows
  cannot split it tab by tab.

OpenWinMixer works around the first problem: it lists **every** audio session on
**every** output (even inactive ones), and lets you **pin** a running app so it
stays in the mixer with its volume, before it plays a single sound.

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
or effects, and its executable is not signed. For those uses, EarTrumpet remains
the best pick; both can run together.

### Icon, taskbar and notification area

The `assets/logo.ico` logo is used for the window, the taskbar and the
notification area. When run from source, the app uses its own Windows
AppUserModelID (`Verolelb.OpenWinMixer.Source`) so the taskbar does not show
the Python icon; the installable exe uses the icon embedded in the file.

If an old Python icon remains pinned to the taskbar, unpin that old shortcut and
relaunch `OpenWinMixer.cmd`: the running app's button now uses the logo, and you
can pin it again.

### Configuration files

- Preferences (including the interface language), selected output/input and
  pinned apps: `%APPDATA%\OpenWinMixer\config.json`
- Error log:
  `%LOCALAPPDATA%\OpenWinMixer\openwinmixer.log`
- Automatic startup (only when the option is ticked): value `OpenWinMixer` in
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, removed on
  uninstall.

These files stay on the computer and are not versioned.

### Known limitations

- **Tabs and PWAs of the same browser**: they share the browser's audio session;
  Windows does not allow separate volumes. To get Reddit into the mixer, click
  **+ Add an application**, choose the **Reddit · Microsoft Edge** row and click
  **Pin**: the "Reddit" strip controls the Reddit window's audio (and other Edge
  tabs, since they share the same sound).
- **Routing to another output**: choosing a device per app needs Windows 10
  1803 or newer. Some apps refuse to change device while playing: restart
  playback or the app.
- **Elevated apps (administrator)**: their volume can still be adjusted, but
  their name may appear as "Process N" if Windows refuses to read the executable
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
- Mini mixer scaled proportionally to its window; icons smoothed with Pillow.
- Interface translated into ten languages (`mixer/locales/`), chosen with the
  **Language** button and saved in `config.json`.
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
