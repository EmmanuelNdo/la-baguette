"""La Baguette : votre IA SIG interne, open source et hors ligne, dans QGIS."""


def classFactory(iface):  # appelé par QGIS au chargement du plugin
    from .plugin import LaBaguette

    return LaBaguette(iface)
