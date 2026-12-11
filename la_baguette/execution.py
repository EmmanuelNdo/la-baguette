"""L'exécution d'un plan validé dans QGIS, par les algorithmes de traitement natifs.

N'est appelé qu'après le clic « Exécuter le plan » : rien ne s'exécute sans votre accord.
"""

from __future__ import annotations

from typing import Callable

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsMapLayer,
    QgsProject,
    QgsVectorLayer,
    QgsWkbTypes,
)

from .catalogue import CoucheDisponible, formater_distance
from .plan import Etape, Plan

LAMBERT_93 = "EPSG:2154"


class ExecutionImpossible(RuntimeError):
    """Une étape a échoué dans QGIS. Le message s'adresse à l'utilisateur."""


def _unite_metrique(crs: QgsCoordinateReferenceSystem) -> bool:
    try:  # QGIS 3.30 et plus
        from qgis.core import Qgis

        return crs.mapUnits() == Qgis.DistanceUnit.Meters
    except AttributeError:  # pragma: no cover : versions plus anciennes
        from qgis.core import QgsUnitTypes

        return crs.mapUnits() == QgsUnitTypes.DistanceMeters


_GEOMETRIES = {0: "point", 1: "ligne", 2: "polygone"}


def couches_du_projet(projet: QgsProject | None = None) -> list[CoucheDisponible]:
    """La liste des couches, lue dans le fil principal avant d'interroger Lambert 93."""
    projet = projet or QgsProject.instance()
    couches = []
    for couche in projet.mapLayers().values():
        vecteur = couche.type() == QgsMapLayer.VectorLayer
        geometrie = ""
        if vecteur:
            geometrie = _GEOMETRIES.get(int(QgsWkbTypes.geometryType(couche.wkbType())), "")
        couches.append(
            CoucheDisponible(
                nom=couche.name(),
                vecteur=vecteur,
                geometrie=geometrie,
                crs=couche.crs().authid(),
                unite_metrique=_unite_metrique(couche.crs()),
                crs_valide=couche.crs().isValid(),
            )
        )
    return sorted(couches, key=lambda c: c.nom.casefold())


def _couche(projet: QgsProject, nom: str) -> QgsVectorLayer:
    trouvees = [c for c in projet.mapLayersByName(nom) if isinstance(c, QgsVectorLayer)]
    if not trouvees:
        raise ExecutionImpossible(f"La couche « {nom} » n'est plus dans le projet.")
    return trouvees[0]


def _traitement(algorithme: str, parametres: dict) -> dict:
    import processing  # disponible dans QGIS une fois le cadre de traitement chargé

    try:
        return processing.run(algorithme, parametres)
    except Exception as erreur:  # QgsProcessingException et consorts
        raise ExecutionImpossible(f"QGIS n'a pas pu exécuter « {algorithme} » : {erreur}") from None


def _tampon(projet: QgsProject, couche: str, distance_m: float) -> QgsVectorLayer:
    source = _couche(projet, couche)
    if not source.crs().isValid():  # le SCR a pu être retiré entre le plan et l'exécution
        raise ExecutionImpossible(f"La couche « {couche} » n'a pas de système de coordonnées défini.")
    entree: QgsVectorLayer | str = source
    if not _unite_metrique(source.crs()):
        # Une couche en degrés (WGS 84 par exemple) : on passe en Lambert 93 pour parler en mètres.
        entree = _traitement(
            "native:reprojectlayer",
            {"INPUT": source, "TARGET_CRS": QgsCoordinateReferenceSystem(LAMBERT_93), "OUTPUT": "memory:"},
        )["OUTPUT"]
    sortie = _traitement(
        "native:buffer",
        {
            "INPUT": entree,
            "DISTANCE": distance_m,
            "SEGMENTS": 16,
            "END_CAP_STYLE": 0,
            "JOIN_STYLE": 0,
            "MITER_LIMIT": 2,
            "DISSOLVE": False,
            "OUTPUT": "memory:",
        },
    )["OUTPUT"]
    sortie.setName(f"Tampon {formater_distance(distance_m)} ({couche})")
    return sortie


_EXECUTANTS: dict[str, Callable[..., QgsVectorLayer]] = {"tampon": _tampon}


def executer_etape(etape: Etape, projet: QgsProject | None = None) -> QgsVectorLayer:
    projet = projet or QgsProject.instance()
    executant = _EXECUTANTS.get(etape.commande)
    if executant is None:
        raise ExecutionImpossible(f"La commande « {etape.commande} » n'a pas d'exécutant.")
    resultat = executant(projet, **etape.parametres)
    projet.addMapLayer(resultat)
    return resultat


def executer_plan(plan: Plan, projet: QgsProject | None = None) -> list[QgsVectorLayer]:
    """Exécute les étapes dans l'ordre et ajoute chaque résultat au projet. S'arrête à la première erreur."""
    return [executer_etape(etape, projet) for etape in plan.etapes]
