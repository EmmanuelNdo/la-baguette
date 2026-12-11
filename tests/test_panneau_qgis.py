"""Le panneau de bout en bout : demande, plan de Lambert 93 (faux Ollama), accord, exécution."""

import json
import os
import threading
import time
from http.server import HTTPServer

import pytest

pytest.importorskip("qgis.core")

from qgis.core import QgsApplication, QgsProject  # noqa: E402

from tests.test_execution_qgis import couche_points  # noqa: E402
from tests.test_lambert93 import FauxOllama  # noqa: E402


class FausseBarre:
    def __init__(self):
        self.messages = []

    def pushMessage(self, *args, **kwargs):
        self.messages.append(args)


class FausseIface:
    def __init__(self):
        self.barre = FausseBarre()

    def messageBar(self):
        return self.barre


@pytest.fixture
def ollama():
    FauxOllama.requetes = []
    FauxOllama.reponse_chat = {
        "comprehension": "Vous voulez une zone tampon de 1 km autour des écoles.",
        "etapes": [{"commande": "tampon", "parametres": {"couche": "écoles", "distance_m": 1000}}],
    }
    serveur = HTTPServer(("127.0.0.1", 0), FauxOllama)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{serveur.server_port}"
    serveur.shutdown()


def attendre(condition, delai=10):
    fin = time.time() + delai
    while time.time() < fin:
        QgsApplication.processEvents()
        if condition():
            return
        time.sleep(0.02)
    raise AssertionError("délai dépassé")


def test_parcours_du_panneau(qgis, ollama):
    from la_baguette.panneau import PanneauBaguette

    projet = QgsProject.instance()
    projet.clear()
    projet.addMapLayer(couche_points("écoles", "EPSG:2154", [(650000, 6860000)]))

    panneau = PanneauBaguette(FausseIface())
    panneau.url.setText(ollama)
    panneau.modele.setText("qwen2.5:7b")
    panneau.resize(380, 620)
    panneau.show()

    assert not panneau.bouton_executer.isEnabled()
    panneau.demande.setPlainText("une zone tampon de 1 km autour des écoles")
    panneau.demander_plan()
    attendre(lambda: panneau.plan is not None or "rror" in panneau.etat.text())

    assert panneau.etapes.count() == 1
    assert panneau.etapes.item(0).text() == "1. Zone tampon de 1 km autour de la couche « écoles »"
    assert panneau.bouton_executer.isEnabled()
    assert projet.mapLayersByName("Tampon 1 km (écoles)") == []  # rien sans votre accord

    capture = os.environ.get("CAPTURE_PANNEAU")
    if capture:
        for _ in range(5):
            QgsApplication.processEvents()
        panneau.grab().save(capture)

    panneau.executer()
    assert len(projet.mapLayersByName("Tampon 1 km (écoles)")) == 1
    assert "Plan exécuté" in panneau.etat.text()
    assert panneau.plan is None
    projet.clear()


def test_ollama_eteint_dans_le_panneau(qgis):
    from la_baguette.panneau import PanneauBaguette

    panneau = PanneauBaguette(FausseIface())
    panneau.url.setText("http://127.0.0.1:9")
    panneau.demande.setPlainText("un tampon")
    panneau.demander_plan()
    attendre(lambda: "Lancez Ollama" in panneau.etat.text())
    assert panneau.bouton_plan.isEnabled()
    assert panneau.plan is None


def test_adresse_distante_refusee_dans_le_panneau(qgis):
    from la_baguette.panneau import PanneauBaguette

    panneau = PanneauBaguette(FausseIface())
    panneau.url.setText("https://api.exemple.com")
    panneau.demande.setPlainText("un tampon")
    panneau.demander_plan()
    assert "aucune donnée ne quitte votre machine" in panneau.etat.text()


def test_chargement_et_dechargement_du_plugin(qgis):
    from qgis.PyQt.QtWidgets import QMainWindow, QMenu

    import la_baguette

    class IfaceQgis(FausseIface):
        """Reproduit le menu Extensions de QGIS : un sous-menu par nom passé à addPluginToMenu."""

        def __init__(self):
            super().__init__()
            self.fenetre = QMainWindow()
            self.extensions = QMenu("Extensions")
            self.appels = []

        def mainWindow(self):
            return self.fenetre

        def pluginMenu(self):
            return self.extensions

        def _sous_menu(self, nom):
            for action in self.extensions.actions():
                if action.menu() is not None and action.text() == nom:
                    return action.menu()
            return None

        def addPluginToMenu(self, nom, action):
            self.appels.append("addPluginToMenu")
            (self._sous_menu(nom) or self.extensions.addMenu(nom)).addAction(action)

        def removePluginMenu(self, nom, action):
            self.appels.append("removePluginMenu")
            sous_menu = self._sous_menu(nom)
            sous_menu.removeAction(action)
            if not sous_menu.actions():
                self.extensions.removeAction(sous_menu.menuAction())

        def __getattr__(self, nom):  # addToolBarIcon, addDockWidget...
            return lambda *args: self.appels.append(nom)

    iface = IfaceQgis()
    plugin = la_baguette.classFactory(iface)
    plugin.initGui()

    [entree] = iface.extensions.actions()
    assert entree.text() == "Géomagiciens"
    assert not entree.icon().isNull()  # le logo des Géomagiciens
    assert [a.text() for a in entree.menu().actions()] == ["La Baguette"]

    plugin.action.setChecked(True)
    assert plugin.panneau is not None
    plugin.unload()
    assert iface.appels == ["addToolBarIcon", "addPluginToMenu", "addDockWidget", "removeDockWidget", "removePluginMenu", "removeToolBarIcon"]
    assert plugin.action is None and plugin.panneau is None
    assert iface.extensions.actions() == []
