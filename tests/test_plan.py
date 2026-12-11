import pytest

from la_baguette.catalogue import CoucheDisponible, formater_distance, schema_json
from la_baguette.plan import PlanInvalide, construire_plan

COUCHES = [
    CoucheDisponible("écoles", geometrie="point", crs="EPSG:2154"),
    CoucheDisponible("Routes", geometrie="ligne", crs="EPSG:4326", unite_metrique=False),
    CoucheDisponible("MNT", vecteur=False, crs="EPSG:2154"),
    CoucheDisponible("gares", geometrie="point", crs="", crs_valide=False),
]


def plan(etapes, **autres):
    return {"comprehension": "Vous voulez une zone tampon.", "etapes": etapes, **autres}


def tampon(couche="écoles", distance=500):
    return {"commande": "tampon", "parametres": {"couche": couche, "distance_m": distance}}


def test_un_plan_valide():
    p = construire_plan("tampon de 500 m autour des écoles", plan([tampon()]), COUCHES)
    assert p.comprehension == "Vous voulez une zone tampon."
    assert len(p.etapes) == 1
    assert p.etapes[0].parametres == {"couche": "écoles", "distance_m": 500.0}
    assert p.etapes[0].description() == "Zone tampon de 500 m autour de la couche « écoles »"


def test_nom_de_couche_sans_accent_ni_majuscule():
    p = construire_plan("", plan([tampon(couche="ECOLES"), tampon(couche="routes", distance="1,5")]), COUCHES)
    assert [e.parametres["couche"] for e in p.etapes] == ["écoles", "Routes"]
    assert p.etapes[1].parametres["distance_m"] == 1.5


@pytest.mark.parametrize(
    "reponse, attendu",
    [
        (plan([{"commande": "supprimer", "parametres": {}}]), "n'est pas au catalogue"),
        (plan([tampon(couche="hôpitaux")]), "n'existe pas dans le projet"),
        (plan([tampon(couche="MNT")]), "n'est pas une couche vecteur"),
        (plan([tampon(couche="gares")]), "pas de système de coordonnées défini"),
        (plan([tampon(distance=0)]), "strictement positive"),
        (plan([tampon(distance=-20)]), "strictement positive"),
        (plan([tampon(distance="beaucoup")]), "n'est pas un nombre"),
        (plan([tampon(distance=5_000_000)]), "dépasse la limite"),
        (plan([{"commande": "tampon", "parametres": {"couche": "écoles"}}]), "Il manque le paramètre « distance_m »"),
        (plan([{"commande": "tampon", "parametres": {"couche": "écoles", "distance_m": 5, "rm": "-rf"}}]), "ne connaît pas"),
        (plan([], impossible="il n'y a pas de couche de rivières."), "catalogue actuel : il n'y a pas de couche"),
        (plan([]), "aucune commande"),
        (plan([tampon()] * 11), "10 au plus"),
        ("du texte", "format inattendu"),
        ({"comprehension": "x"}, "pas proposé d'étapes"),
    ],
)
def test_les_plans_refuses(reponse, attendu):
    with pytest.raises(PlanInvalide, match=attendu):
        construire_plan("demande", reponse, COUCHES)


def test_projet_vide():
    with pytest.raises(PlanInvalide, match="aucune couche"):
        construire_plan("demande", plan([tampon()]), [])


def test_comprehension_absente():
    p = construire_plan("demande", {"etapes": [tampon()]}, COUCHES)
    assert p.comprehension == "Voici le plan proposé."


@pytest.mark.parametrize("metres, texte", [(500, "500 m"), (12.5, "12,5 m"), (1500, "1,5 km"), (12000, "12 km")])
def test_formater_distance(metres, texte):
    assert formater_distance(metres) == texte


def test_le_schema_limite_les_commandes_au_catalogue():
    etape = schema_json()["properties"]["etapes"]["items"]
    assert etape["properties"]["commande"]["enum"] == ["tampon"]
    assert etape["properties"]["parametres"]["required"] == ["couche", "distance_m"]
