"""L'exécution dans un vrai QGIS, sans interface. Ignoré si QGIS n'est pas installé."""

import math

import pytest

qgis_core = pytest.importorskip("qgis.core")

from qgis.core import QgsApplication, QgsFeature, QgsGeometry, QgsPointXY, QgsProject, QgsVectorLayer  # noqa: E402


@pytest.fixture
def projet(qgis):
    projet = QgsProject.instance()
    projet.clear()
    yield projet
    projet.clear()


def couche_points(nom, crs, points):
    couche = QgsVectorLayer(f"Point?crs={crs}" if crs else "Point", nom, "memory")
    if not crs:  # comme un shapefile sans .prj : système de coordonnées inconnu
        from qgis.core import QgsCoordinateReferenceSystem

        couche.setCrs(QgsCoordinateReferenceSystem())
    entites = []
    for x, y in points:
        f = QgsFeature()
        f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(x, y)))
        entites.append(f)
    couche.dataProvider().addFeatures(entites)
    couche.updateExtents()
    return couche


def test_couches_du_projet(projet):
    from la_baguette.execution import couches_du_projet

    projet.addMapLayer(couche_points("écoles", "EPSG:2154", [(650000, 6860000)]))
    projet.addMapLayer(couche_points("Arbres", "EPSG:4326", [(2.35, 48.85)]))
    couches = couches_du_projet(projet)
    assert [(c.nom, c.geometrie, c.crs, c.unite_metrique) for c in couches] == [
        ("Arbres", "point", "EPSG:4326", False),
        ("écoles", "point", "EPSG:2154", True),
    ]


@pytest.mark.parametrize(
    "crs, points",
    [
        ("EPSG:2154", [(650000, 6860000), (652000, 6861000)]),
        ("EPSG:4326", [(2.35, 48.85), (2.30, 48.86)]),  # en degrés : reprojeté en Lambert 93 avant le tampon
    ],
)
def test_le_tampon_de_bout_en_bout(projet, crs, points):
    from la_baguette.execution import couches_du_projet, executer_plan
    from la_baguette.plan import construire_plan

    projet.addMapLayer(couche_points("écoles", crs, points))
    reponse = {"comprehension": "ok", "etapes": [{"commande": "tampon", "parametres": {"couche": "Ecoles", "distance_m": 500}}]}
    plan = construire_plan("tampon", reponse, couches_du_projet(projet))
    [resultat] = executer_plan(plan, projet)

    assert resultat.name() == "Tampon 500 m (écoles)"
    assert projet.mapLayersByName(resultat.name())
    assert resultat.featureCount() == 2
    assert resultat.crs().authid() == "EPSG:2154"
    for entite in resultat.getFeatures():
        assert entite.geometry().area() == pytest.approx(math.pi * 500**2, rel=0.01)


def test_couche_retiree_entre_plan_et_execution(projet):
    from la_baguette.execution import ExecutionImpossible, couches_du_projet, executer_plan
    from la_baguette.plan import construire_plan

    couche = couche_points("écoles", "EPSG:2154", [(650000, 6860000)])
    projet.addMapLayer(couche)
    reponse = {"comprehension": "ok", "etapes": [{"commande": "tampon", "parametres": {"couche": "écoles", "distance_m": 10}}]}
    plan = construire_plan("tampon", reponse, couches_du_projet(projet))
    projet.removeMapLayer(couche.id())
    with pytest.raises(ExecutionImpossible, match="n'est plus dans le projet"):
        executer_plan(plan, projet)


def test_couche_sans_systeme_de_coordonnees(projet):
    from la_baguette.execution import couches_du_projet
    from la_baguette.plan import PlanInvalide, construire_plan

    projet.addMapLayer(couche_points("gares", "", [(650000, 6860000)]))
    [gares] = couches_du_projet(projet)
    assert gares.crs_valide is False
    reponse = {"comprehension": "ok", "etapes": [{"commande": "tampon", "parametres": {"couche": "gares", "distance_m": 500}}]}
    with pytest.raises(PlanInvalide, match="pas de système de coordonnées défini"):
        construire_plan("tampon", reponse, couches_du_projet(projet))
