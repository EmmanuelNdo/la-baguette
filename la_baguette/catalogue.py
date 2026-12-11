"""Le catalogue des commandes de La Baguette.

Lambert 93 ne peut proposer que ces commandes : tout ce qui n'y figure pas est refusé
avant d'arriver dans QGIS. Ce module ne dépend pas de QGIS, pour être testé seul.

Partie 1 de l'atelier : une seule commande, la zone tampon.
La partie 2 ajoutera sélection, intersection, style et export PDF.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable


class ParametreInvalide(ValueError):
    """Un paramètre proposé par Lambert 93 ne convient pas. Le message s'adresse à l'utilisateur."""


@dataclass(frozen=True)
class CoucheDisponible:
    """Ce que La Baguette sait d'une couche du projet, sans objet QGIS."""

    nom: str
    vecteur: bool = True
    geometrie: str = ""  # « point », « ligne », « polygone », ou vide
    crs: str = ""  # par exemple « EPSG:2154 »
    unite_metrique: bool = True
    crs_valide: bool = True  # faux si la couche n'a pas de système de coordonnées défini


@dataclass(frozen=True)
class Parametre:
    nom: str
    type: str  # « couche » ou « distance »
    description: str


@dataclass(frozen=True)
class Commande:
    nom: str
    libelle: str
    description: str
    parametres: tuple[Parametre, ...]
    decrire: Callable[[dict[str, Any]], str] = field(repr=False)


def _decrire_tampon(p: dict[str, Any]) -> str:
    return f"Zone tampon de {formater_distance(p['distance_m'])} autour de la couche « {p['couche']} »"


CATALOGUE: dict[str, Commande] = {
    "tampon": Commande(
        nom="tampon",
        libelle="Zone tampon",
        description="Crée une zone tampon (buffer) à une distance donnée autour des entités d'une couche vecteur.",
        parametres=(
            Parametre("couche", "couche", "Le nom exact d'une couche vecteur du projet."),
            Parametre("distance_m", "distance", "La distance en mètres, strictement positive (1 km = 1000)."),
        ),
        decrire=_decrire_tampon,
    ),
}

# Garde-fou : une zone tampon de plus de 1000 km relève de l'erreur de saisie ou d'unité.
DISTANCE_MAX_M = 1_000_000


def formater_distance(metres: float) -> str:
    """« 500 m », « 1,5 km », « 12 km »."""
    if metres >= 1000:
        km = metres / 1000
        texte = f"{km:.3f}".rstrip("0").rstrip(".")
        return f"{texte.replace('.', ',')} km"
    texte = f"{metres:.2f}".rstrip("0").rstrip(".")
    return f"{texte.replace('.', ',')} m"


def _sans_accents(texte: str) -> str:
    import unicodedata

    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn").casefold().strip()


def trouver_couche(nom: Any, couches: list[CoucheDisponible]) -> CoucheDisponible:
    """Retrouve une couche par son nom exact, puis sans tenir compte de la casse ni des accents."""
    if not isinstance(nom, str) or not nom.strip():
        raise ParametreInvalide("Lambert 93 n'a pas indiqué de couche.")
    for c in couches:
        if c.nom == nom:
            return c
    cible = _sans_accents(nom)
    proches = [c for c in couches if _sans_accents(c.nom) == cible]
    if len(proches) == 1:
        return proches[0]
    if len(proches) > 1:
        raise ParametreInvalide(f"Plusieurs couches s'appellent « {nom} ». Renommez-les pour lever l'ambiguïté.")
    if not couches:
        raise ParametreInvalide("Le projet ne contient aucune couche. Ajoutez une couche vecteur, puis reformulez votre demande.")
    noms = ", ".join(f"« {c.nom} »" for c in couches)
    raise ParametreInvalide(f"La couche « {nom} » n'existe pas dans le projet. Couches disponibles : {noms}.")


def lire_distance(valeur: Any) -> float:
    """Accepte 500, 500.0, « 500 », « 1,5 ». Toujours en mètres."""
    if isinstance(valeur, bool):
        raise ParametreInvalide("La distance doit être un nombre de mètres.")
    if isinstance(valeur, str):
        texte = valeur.strip().replace(" ", "").replace(" ", "").replace(",", ".")
        if texte.endswith("m") and not texte.endswith("km"):
            texte = texte[:-1]
        try:
            valeur = float(texte)
        except ValueError:
            raise ParametreInvalide(f"La distance « {valeur} » n'est pas un nombre de mètres.") from None
    if not isinstance(valeur, (int, float)) or not math.isfinite(valeur):
        raise ParametreInvalide("La distance doit être un nombre de mètres.")
    if valeur <= 0:
        raise ParametreInvalide("La distance doit être strictement positive.")
    if valeur > DISTANCE_MAX_M:
        raise ParametreInvalide(f"Une distance de {formater_distance(valeur)} dépasse la limite de {formater_distance(DISTANCE_MAX_M)}.")
    return float(valeur)


def valider_parametres(commande: Commande, brut: Any, couches: list[CoucheDisponible]) -> dict[str, Any]:
    """Vérifie les paramètres d'une étape et les remet en forme. Lève ParametreInvalide."""
    if not isinstance(brut, dict):
        raise ParametreInvalide(f"Les paramètres de la commande « {commande.nom} » sont illisibles.")
    propres: dict[str, Any] = {}
    for p in commande.parametres:
        if p.nom not in brut:
            raise ParametreInvalide(f"Il manque le paramètre « {p.nom} » pour la commande « {commande.nom} ».")
        valeur = brut[p.nom]
        if p.type == "couche":
            couche = trouver_couche(valeur, couches)
            if not couche.vecteur:
                raise ParametreInvalide(f"La couche « {couche.nom} » n'est pas une couche vecteur.")
            if not couche.crs_valide:
                raise ParametreInvalide(
                    f"La couche « {couche.nom} » n'a pas de système de coordonnées défini : "
                    "impossible de savoir en quelle unité calculer. Définissez-le (clic droit sur la couche, "
                    "Couche, Définir le SCR de la couche), puis refaites votre demande."
                )
            propres[p.nom] = couche.nom
        elif p.type == "distance":
            propres[p.nom] = lire_distance(valeur)
        else:  # pragma: no cover : un type inconnu est une erreur de programmation
            raise AssertionError(p.type)
    inconnus = set(brut) - {p.nom for p in commande.parametres}
    if inconnus:
        noms = ", ".join(sorted(inconnus))
        raise ParametreInvalide(f"La commande « {commande.nom} » ne connaît pas : {noms}.")
    return propres


def schema_json() -> dict[str, Any]:
    """Le schéma JSON imposé à Lambert 93 (sortie structurée d'Ollama) : il ne peut écrire que le catalogue."""
    variantes = []
    for c in CATALOGUE.values():
        proprietes: dict[str, Any] = {}
        for p in c.parametres:
            proprietes[p.nom] = {"type": "string"} if p.type == "couche" else {"type": "number"}
        variantes.append(
            {
                "type": "object",
                "properties": {
                    "commande": {"type": "string", "enum": [c.nom]},
                    "parametres": {"type": "object", "properties": proprietes, "required": [p.nom for p in c.parametres]},
                },
                "required": ["commande", "parametres"],
            }
        )
    etape = variantes[0] if len(variantes) == 1 else {"anyOf": variantes}
    return {
        "type": "object",
        "properties": {
            "comprehension": {"type": "string"},
            "etapes": {"type": "array", "items": etape},
            "impossible": {"type": "string"},
        },
        "required": ["comprehension", "etapes"],
    }
