"""Le plan proposé par Lambert 93, vérifié contre le catalogue avant d'être montré.

Rien ne s'exécute sans passer par ici : une commande hors catalogue, une couche absente ou
une distance farfelue arrêtent le plan, avec un message clair pour l'utilisateur.
Ce module ne dépend pas de QGIS.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .catalogue import CATALOGUE, CoucheDisponible, ParametreInvalide, valider_parametres

NB_ETAPES_MAX = 10


class PlanInvalide(ValueError):
    """Le plan ne peut pas être exécuté. Le message s'adresse à l'utilisateur."""


@dataclass(frozen=True)
class Etape:
    commande: str
    parametres: dict[str, Any]

    def description(self) -> str:
        return CATALOGUE[self.commande].decrire(self.parametres)


@dataclass(frozen=True)
class Plan:
    demande: str
    comprehension: str
    etapes: tuple[Etape, ...]


def construire_plan(demande: str, reponse: Any, couches: list[CoucheDisponible]) -> Plan:
    """Transforme la réponse brute de Lambert 93 en plan vérifié. Lève PlanInvalide."""
    if not isinstance(reponse, dict):
        raise PlanInvalide("Lambert 93 a répondu dans un format inattendu. Reformulez votre demande.")

    impossible = reponse.get("impossible")
    etapes_brutes = reponse.get("etapes")
    if not isinstance(etapes_brutes, list):
        raise PlanInvalide("Lambert 93 n'a pas proposé d'étapes. Reformulez votre demande.")
    if not etapes_brutes:
        if isinstance(impossible, str) and impossible.strip():
            raise PlanInvalide(f"Lambert 93 ne peut pas le faire avec le catalogue actuel : {impossible.strip()}")
        raise PlanInvalide("Lambert 93 n'a trouvé aucune commande du catalogue pour cette demande.")
    if len(etapes_brutes) > NB_ETAPES_MAX:
        raise PlanInvalide(f"Le plan compte {len(etapes_brutes)} étapes : {NB_ETAPES_MAX} au plus. Découpez votre demande.")

    etapes = []
    for numero, brute in enumerate(etapes_brutes, start=1):
        if not isinstance(brute, dict):
            raise PlanInvalide(f"L'étape {numero} est illisible.")
        nom = brute.get("commande")
        commande = CATALOGUE.get(nom) if isinstance(nom, str) else None
        if commande is None:
            disponibles = ", ".join(f"« {n} »" for n in CATALOGUE)
            raise PlanInvalide(f"L'étape {numero} demande la commande « {nom} », qui n'est pas au catalogue ({disponibles}).")
        try:
            parametres = valider_parametres(commande, brute.get("parametres"), couches)
        except ParametreInvalide as erreur:
            raise PlanInvalide(f"Étape {numero} : {erreur}") from None
        etapes.append(Etape(commande.nom, parametres))

    comprehension = reponse.get("comprehension")
    if not isinstance(comprehension, str) or not comprehension.strip():
        comprehension = "Voici le plan proposé."
    return Plan(demande=demande, comprehension=comprehension.strip(), etapes=tuple(etapes))
