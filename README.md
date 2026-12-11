# La Baguette

**Votre IA SIG interne, open source et hors ligne, dans QGIS.**

Vous décrivez votre besoin en français, Lambert 93 propose un plan, vous validez, QGIS exécute.

Lambert 93 est une IA qui tourne sur votre poste, avec [Ollama](https://ollama.com) : sans connexion, sans compte, sans qu'aucune donnée ne quitte votre machine. Il ne peut utiliser que les commandes du catalogue de La Baguette, et rien ne s'exécute sans votre accord.

La Baguette se construit en atelier avec la communauté des Géomagiciens, en trois parties. Ce dépôt en est à la **partie 1 : les fondations**.

## Ce que fait la version 0.1

- Un panneau dans QGIS : vous écrivez votre demande, par exemple « une zone tampon de 500 m autour des écoles ».
- Lambert 93 lit la liste des couches du projet et propose un plan, étape par étape.
- Le plan est vérifié avant d'être affiché : commande au catalogue, couche existante, distance plausible.
- Vous cliquez sur « Exécuter le plan », ou sur « Abandonner ».
- Première commande du catalogue : **la zone tampon**. Une couche en degrés (WGS 84 par exemple) est d'abord reprojetée en Lambert 93 (EPSG:2154), pour que la distance soit en mètres.

## Les garde-fous

- **Hors ligne.** La Baguette n'accepte qu'une adresse locale pour Ollama (`localhost`, `127.0.0.1` ou `::1`) et ignore les proxys du système. Les modèles « cloud » d'Ollama (nom en `:cloud`) sont refusés. Une fois le modèle téléchargé, La Baguette fonctionne même sans réseau.
- **Pas de calcul à l'aveugle.** Une couche sans système de coordonnées défini est refusée : La Baguette ne devine pas l'unité.
- **Un catalogue fermé.** Ollama reçoit un schéma JSON qui ne permet d'écrire que les commandes du catalogue. La réponse est ensuite revérifiée en Python. Lambert 93 ne produit jamais de code exécuté tel quel.
- **Votre accord d'abord.** Le plan s'affiche, puis attend votre clic.
- **Auditable.** Le code est court, en Python, sous licence GPL 2 ou ultérieure. Votre DSI peut le lire en entier.

## Installer (partie 1 de l'atelier)

Il vous faut QGIS 3.30 ou plus récent, et 16 Go de mémoire vive conseillés.

1. Installez Ollama depuis [ollama.com/download](https://ollama.com/download) (Windows, macOS ou Linux).
2. Téléchargez le modèle de Lambert 93, une seule fois, avec la connexion :

   ```bash
   ollama pull qwen2.5:7b
   ```

3. Testez-le (hors visio, vous pouvez le faire sans réseau pour vous en convaincre) :

   ```bash
   ollama run qwen2.5:7b "Qu'est-ce qu'une zone tampon dans les SIG ?"
   ```

4. Téléchargez le zip du plugin sur la [page des versions](https://github.com/EmmanuelNdo/la-baguette/releases) (fichier `la_baguette-<version>.zip`). Vous pouvez aussi le fabriquer depuis ce dépôt avec `python scripts/empaqueter.py`.

   **Sur Mac**, Safari décompresse parfois le fichier tout seul. Ne le recompressez pas avec le Finder : il ajoute un dossier caché `__MACOSX` que QGIS prend pour l'extension. Recompressez plutôt dans le terminal :

   ```bash
   cd ~/Downloads && zip -r -X la_baguette.zip la_baguette -x "*.DS_Store"
   ```

5. Dans QGIS : **Extensions > Installer/Gérer les extensions > Installer depuis un ZIP**, choisissez le zip, puis acceptez l'avertissement sur les extensions hors dépôt officiel.
6. Cliquez sur l'icône La Baguette dans la barre d'outils : le panneau s'ouvre à droite.

Un autre modèle se règle dans le panneau, sous « Réglages de Lambert 93 ». Sur un poste plus modeste, essayez `qwen2.5:3b`. Les modèles de Mistral (`mistral`, `mistral-nemo`) fonctionnent aussi.

## Pour plus tard

Voir [docs/pistes.md](docs/pistes.md).

## Le scénario de démonstration

Voir [docs/demo-partie-1.md](docs/demo-partie-1.md).

## Pour la partie 2

Écrivez 10 demandes que vous aimeriez faire à La Baguette, avec vos mots. Elles serviront à choisir les commandes du catalogue (sélection, intersection, style, export PDF) et à tester l'outil.

## Organisation du code

```
la_baguette/
  catalogue.py   les commandes autorisées, leurs paramètres, le schéma JSON imposé à Lambert 93
  plan.py        la vérification du plan proposé, avant tout affichage
  lambert93.py   le dialogue avec Ollama, limité aux adresses locales
  execution.py   l'exécution dans QGIS, par les algorithmes de traitement natifs
  panneau.py     le panneau : demande, plan, accord
  plugin.py      le bouton et le menu
tests/           les tests, dont un parcours complet dans un vrai QGIS sans fenêtre
```

`catalogue.py`, `plan.py` et `lambert93.py` ne dépendent pas de QGIS. Pour ajouter une commande : déclarez-la dans `CATALOGUE`, puis écrivez son exécutant dans `execution.py`.

## Lancer les tests

Avec le Python de QGIS (sous Linux, `python3-qgis` et `python3-pytest`) :

```bash
QT_QPA_PLATFORM=offscreen python3 -m pytest
```

Sans QGIS, les tests du catalogue, du plan et de Lambert 93 tournent seuls ; ceux qui ont besoin de QGIS sont ignorés.

## Licence

GPL 2 ou ultérieure, comme QGIS. Voir [LICENSE](LICENSE).
