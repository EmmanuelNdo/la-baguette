# Démonstration de la partie 1 : les fondations

Environ 10 minutes de démonstration dans l'heure d'atelier, en visio et en partage d'écran. Le fil conducteur : « Chez nous, l'IA est interdite. » Et si elle tournait sur votre poste, sans qu'aucune donnée ne le quitte ?

La visio a besoin de la connexion : la preuve du « local » se fait donc autrement qu'en coupant le réseau, par les réglages, par un refus en direct et par le code.

## Avant l'atelier (la veille)

- [ ] Ollama est lancé (icône de lama dans la barre de menus) et `ollama list` affiche `qwen2.5:7b`.
- [ ] La Baguette est installée et son panneau s'ouvre.
- [ ] Un projet QGIS de démonstration est enregistré, avec une couche de points en Lambert 93 (EPSG:2154) au nom simple, par exemple `gares`.
- [ ] La couche a bien un système de coordonnées : pas de « ? » à droite de son nom dans le panneau des couches.
- [ ] Une répétition complète a été faite, avec les demandes ci-dessous.
- [ ] Lambert 93 est « réveillé » : une demande lancée juste avant l'atelier évite l'attente du premier chargement du modèle en mémoire.

## Le déroulé

### 1. Où tourne Lambert 93 ? (2 min)

Dans le terminal :

```bash
ollama list
```

> « Le modèle est là, sur mon disque : 4,7 Go. Pas de compte, pas d'abonnement, pas de serveur. »

Puis, dans le panneau La Baguette, dépliez **Réglages de Lambert 93** : l'adresse est `http://localhost:11434`, c'est-à-dire cette machine.

> « La Baguette ne parle qu'à une IA installée sur le poste. »

### 2. La preuve par le refus (1 min)

Toujours dans les réglages, essayez de tricher en direct :
- remplacez l'adresse par `https://api.exemple.com`, puis lancez une demande : La Baguette refuse, car l'adresse n'est pas sur ce poste ;
- remettez `http://localhost:11434`, et remplacez le modèle par `gemma4:cloud` : La Baguette refuse aussi, car ce modèle tourne sur les serveurs d'Ollama.

Remettez enfin `qwen2.5:7b`.

> « Même en le voulant, on ne peut pas envoyer les données ailleurs. »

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
