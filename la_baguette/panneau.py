"""Le panneau La Baguette : la demande, le plan de Lambert 93, puis votre accord."""

from __future__ import annotations

from qgis.core import Qgis, QgsApplication, QgsSettings, QgsTask
from qgis.gui import QgsCollapsibleGroupBox
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (
    QDockWidget,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .execution import ExecutionImpossible, couches_du_projet, executer_plan
from .lambert93 import MODELE_PAR_DEFAUT, URL_PAR_DEFAUT, Lambert93, Lambert93Indisponible
from .plan import Plan, PlanInvalide, construire_plan

CLE_URL = "la_baguette/url_ollama"
CLE_MODELE = "la_baguette/modele"


class PanneauBaguette(QDockWidget):
    def __init__(self, iface, parent=None):
        super().__init__("La Baguette", parent)
        self.setObjectName("PanneauLaBaguette")
        self.iface = iface
        self.plan: Plan | None = None
        self._tache: QgsTask | None = None  # gardée en référence tant qu'elle tourne

        contenu = QWidget(self)
        mise_en_page = QVBoxLayout(contenu)

        mise_en_page.addWidget(QLabel("Décrivez votre besoin en français :"))
        self.demande = QPlainTextEdit()
        self.demande.setPlaceholderText("Par exemple : une zone tampon de 500 m autour des écoles")
        self.demande.setMaximumHeight(90)
        mise_en_page.addWidget(self.demande)

        self.bouton_plan = QPushButton("Demander un plan à Lambert 93")
        self.bouton_plan.clicked.connect(self.demander_plan)
        mise_en_page.addWidget(self.bouton_plan)

        self.etat = QLabel("")
        self.etat.setWordWrap(True)
        mise_en_page.addWidget(self.etat)

        boite_plan = QGroupBox("Le plan")
        plan_page = QVBoxLayout(boite_plan)
        self.comprehension = QLabel("Aucun plan pour l'instant.")
        self.comprehension.setWordWrap(True)
        plan_page.addWidget(self.comprehension)
        self.etapes = QListWidget()
        self.etapes.setWordWrap(True)
        self.etapes.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.etapes.setMaximumHeight(160)
        plan_page.addWidget(self.etapes)
        boutons = QHBoxLayout()
        self.bouton_executer = QPushButton("Exécuter le plan")
        self.bouton_executer.clicked.connect(self.executer)
        self.bouton_abandonner = QPushButton("Abandonner")
        self.bouton_abandonner.clicked.connect(self.abandonner)
        boutons.addWidget(self.bouton_executer)
        boutons.addWidget(self.bouton_abandonner)
        plan_page.addLayout(boutons)
        mise_en_page.addWidget(boite_plan)

        reglages = QgsCollapsibleGroupBox("Réglages de Lambert 93")
        reglages.setCollapsed(True)
        formulaire = QFormLayout(reglages)
        settings = QgsSettings()
        self.url = QLineEdit(settings.value(CLE_URL, URL_PAR_DEFAUT))
        self.url.setToolTip("L'adresse d'Ollama sur ce poste. Seules les adresses locales sont acceptées.")
        self.modele = QLineEdit(settings.value(CLE_MODELE, MODELE_PAR_DEFAUT))
        self.modele.setToolTip("Le modèle installé avec « ollama pull ».")
        formulaire.addRow("Adresse d'Ollama", self.url)
        formulaire.addRow("Modèle", self.modele)
        mise_en_page.addWidget(reglages)

        mise_en_page.addStretch(1)
        self.setWidget(contenu)
        self._afficher_plan(None)

    # --- Demander un plan --------------------------------------------------------------

    def _lambert93(self) -> Lambert93:
        settings = QgsSettings()
        settings.setValue(CLE_URL, self.url.text().strip())
        settings.setValue(CLE_MODELE, self.modele.text().strip())
        return Lambert93(self.url.text(), self.modele.text())

    def demander_plan(self) -> None:
        demande = self.demande.toPlainText().strip()
        if not demande:
            self._dire("Écrivez d'abord votre demande.")
            return
        try:
            lambert = self._lambert93()
        except Lambert93Indisponible as erreur:
            self._dire(str(erreur), erreur=True)
            return

        # Les couches se lisent ici, dans le fil principal : les objets QGIS n'aiment pas les autres fils.
        couches = couches_du_projet()
        self._afficher_plan(None)
        self.bouton_plan.setEnabled(False)
        self._dire("Lambert 93 réfléchit, sur votre poste…")

        def interroger(_tache):
            lambert.verifier()
            return lambert.proposer_plan(demande, couches)

        def termine(exception, reponse=None):
            self._tache = None
            self.bouton_plan.setEnabled(True)
            if exception is not None:
                self._dire(str(exception), erreur=True)
                return
            try:
                plan = construire_plan(demande, reponse, couches)
            except PlanInvalide as erreur:
                self._dire(str(erreur), erreur=True)
                return
            self._dire("Vérifiez le plan. Rien ne s'exécute sans votre accord.")
            self._afficher_plan(plan)

        self._tache = QgsTask.fromFunction("Lambert 93 prépare un plan", interroger, on_finished=termine)
        QgsApplication.taskManager().addTask(self._tache)

    # --- Le plan ---------------------------------------------------------------------------

    def _afficher_plan(self, plan: Plan | None) -> None:
        self.plan = plan
        self.etapes.clear()
        if plan is None:
            self.comprehension.setText("Aucun plan pour l'instant.")
        else:
            self.comprehension.setText(plan.comprehension)
            for numero, etape in enumerate(plan.etapes, start=1):
                self.etapes.addItem(f"{numero}. {etape.description()}")
        self.bouton_executer.setEnabled(plan is not None)
        self.bouton_abandonner.setEnabled(plan is not None)

    def abandonner(self) -> None:
        self._afficher_plan(None)
        self._dire("Plan abandonné. Rien n'a été exécuté.")

    def executer(self) -> None:
        if self.plan is None:
            return
        try:
            couches = executer_plan(self.plan)
        except ExecutionImpossible as erreur:
            self._dire(str(erreur), erreur=True)
            return
        noms = ", ".join(f"« {c.name()} »" for c in couches)
        self._dire(f"Plan exécuté. Nouvelle couche : {noms}.")
        self.iface.messageBar().pushMessage("La Baguette", f"Plan exécuté : {noms}", level=Qgis.Success, duration=6)
        self._afficher_plan(None)

    def _dire(self, texte: str, erreur: bool = False) -> None:
        self.etat.setText(texte)
        self.etat.setStyleSheet("color: #b3261e;" if erreur else "")
        self.etat.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
