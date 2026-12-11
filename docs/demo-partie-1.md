# Démonstration de la partie 1 : les fondations

Environ 10 minutes de démonstration dans l'heure d'atelier. Le fil conducteur : « Chez nous, l'IA est interdite. » Et si elle tournait sur votre poste, sans connexion ?

## Avant l'atelier (la veille)

- [ ] Ollama est lancé (icône de lama dans la barre de menus) et `ollama list` affiche `qwen2.5:7b`.
- [ ] La Baguette est installée et son panneau s'ouvre.
- [ ] Un projet QGIS de démonstration est enregistré, avec une couche de points en Lambert 93 (EPSG:2154) au nom simple, par exemple `gares`.
- [ ] La couche a bien un système de coordonnées : pas de « ? » à droite de son nom dans le panneau des couches.
- [ ] Une répétition complète a été faite **Wi-Fi coupé**, avec les trois demandes ci-dessous.
- [ ] Lambert 93 est « réveillé » : une demande lancée juste avant l'atelier évite l'attente du premier chargement du modèle en mémoire.

## Le déroulé

### 1. Couper le Wi-Fi, devant tout le monde (1 min)

Coupez le Wi-Fi en partageant l'écran : l'icône barrée reste visible dans la barre de menus pendant toute la démonstration.

> « À partir de maintenant, rien ne sort de cette machine. »

### 2. Lambert 93 répond sans connexion (1 min)

Dans le terminal :

```bash
ollama run qwen2.5:7b "En deux phrases, qu'est-ce qu'une zone tampon dans les SIG ?"
```

> « Le modèle est sur le disque. Pas de compte, pas d'abonnement, pas de serveur. »

### 3. La première demande (3 min)

Zoomez d'abord sur une zone où l'on voit quelques gares : à petite échelle, un tampon de 500 m est invisible.

Dans le panneau La Baguette :

```
une zone tampon de 500 m autour des gares
```

Arrêtez-vous sur le plan **avant** de cliquer :

> « Lambert 93 propose, il n'exécute pas. Il reformule ma demande, affiche l'étape, et attend mon accord. »

Cliquez sur **Exécuter le plan** : la couche « Tampon 500 m (gares) » apparaît.

> « Le calcul n'est pas fait par l'IA : c'est l'algorithme de QGIS, le même que d'habitude. L'IA ne fait que traduire la demande. »

### 4. Les kilomètres (1 min)

```
un tampon de 2 km autour des gares
```

Montrez que Lambert 93 a converti 2 km en 2000 m : le plan affiche « Zone tampon de 2 km ».

### 5. Le garde-fou (2 min)

Une demande que le catalogue ne permet pas :

```
supprime la couche gares
```

Résultat attendu : un message en rouge qui explique que ce n'est pas possible avec le catalogue actuel, et aucun plan. La couche est toujours là.

> « Lambert 93 ne peut utiliser que les commandes qu'on lui a données. Il ne peut pas supprimer, modifier ou envoyer quoi que ce soit d'autre. C'est ça, une IA que votre DSI peut accepter. »

**À répéter impérativement la veille** : cette réponse dépend du modèle. Si Lambert 93 propose malgré tout un tampon, ne cliquez pas : abandonnez le plan. C'est aussi une démonstration de « rien ne s'exécute sans votre accord ». Dites-le-moi après la répétition : je renforcerai les consignes de Lambert 93.

### 6. Le code est à vous (1 min)

Ouvrez la page GitHub du projet :

> « Tout le code est là, en Python, sous licence libre. Votre DSI peut le lire en entier. Et c'est nous qui allons l'agrandir, ensemble, en partie 2. »

## Si ça coince

| Ce que vous voyez | Ce qu'il faut faire |
| --- | --- |
| « Ollama ne répond pas » | Lancez l'application Ollama (Applications > Ollama), puis réessayez. |
| « Le modèle n'est pas installé » | Avec la connexion : `ollama pull qwen2.5:7b`. À faire la veille. |
| « n'a pas de système de coordonnées défini » | Clic droit sur la couche > Couche > Définir le SCR de la couche > EPSG:2154. |
| « La couche n'existe pas dans le projet » | Vérifiez le nom de la couche, ou reprenez-le tel quel dans la demande. |
| L'attente dépasse 30 secondes | Le modèle se charge en mémoire : la deuxième demande sera rapide. Pensez à le réveiller avant l'atelier. |

## Pour conclure : à préparer pour la partie 2

> « Écrivez 10 demandes que vous aimeriez faire à La Baguette, avec vos mots. Elles serviront à construire et tester l'outil. »
