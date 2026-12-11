"""Le point d'entrée du plugin : un bouton dans la barre d'outils et le menu Extensions."""

from __future__ import annotations

import os

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction


class LaBaguette:
    def __init__(self, iface):
        self.iface = iface
        self.action: QAction | None = None
        self.panneau = None

    def initGui(self) -> None:
        icone = QIcon(os.path.join(os.path.dirname(__file__), "icon.svg"))
        self.action = QAction(icone, "La Baguette", self.iface.mainWindow())
        self.action.setCheckable(True)
        self.action.setToolTip("La Baguette : décrivez votre besoin en français, Lambert 93 propose un plan")
        self.action.toggled.connect(self._basculer)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("La Baguette", self.action)

    def _basculer(self, visible: bool) -> None:
        if self.panneau is None:
            from .panneau import PanneauBaguette

            self.panneau = PanneauBaguette(self.iface, self.iface.mainWindow())
            self.panneau.visibilityChanged.connect(self.action.setChecked)
            self.iface.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.panneau)
        self.panneau.setVisible(visible)

    def unload(self) -> None:
        if self.panneau is not None:
            self.iface.removeDockWidget(self.panneau)
            self.panneau.deleteLater()
            self.panneau = None
        if self.action is not None:
            self.iface.removePluginMenu("La Baguette", self.action)
            self.iface.removeToolBarIcon(self.action)
            self.action = None
