"""Fabrique le zip à installer dans QGIS : dist/la_baguette-<version>.zip.

Usage : python scripts/empaqueter.py
Puis, dans QGIS : Extensions > Installer/Gérer les extensions > Installer depuis un ZIP.
"""

import configparser
import pathlib
import zipfile

RACINE = pathlib.Path(__file__).resolve().parent.parent
PLUGIN = RACINE / "la_baguette"


def main() -> pathlib.Path:
    meta = configparser.ConfigParser()
    meta.read(PLUGIN / "metadata.txt", encoding="utf-8")
    version = meta["general"]["version"]
    sortie = RACINE / "dist" / f"la_baguette-{version}.zip"
    sortie.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as zip_:
        for fichier in sorted(PLUGIN.rglob("*")):
            if fichier.is_file() and "__pycache__" not in fichier.parts:
                zip_.write(fichier, fichier.relative_to(RACINE))
        zip_.write(RACINE / "LICENSE", "la_baguette/LICENSE")
    print(sortie)
    return sortie


if __name__ == "__main__":
    main()
