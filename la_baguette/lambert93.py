"""Lambert 93 : l'IA locale qui transforme une demande en français en plan.

Lambert 93 parle à Ollama, installé sur le poste. Deux garde-fous :
- seule une adresse locale (localhost, 127.0.0.1, ::1) est acceptée : la demande et la liste
  des couches ne quittent jamais la machine ;
- les proxys du système sont ignorés, pour qu'aucun intermédiaire ne voie passer la requête.

Ce module n'utilise que la bibliothèque standard de Python, et ne dépend pas de QGIS.
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlsplit

from .catalogue import CATALOGUE, CoucheDisponible, schema_json

URL_PAR_DEFAUT = "http://localhost:11434"
MODELE_PAR_DEFAUT = "qwen2.5:7b"
HOTES_LOCAUX = {"localhost", "127.0.0.1", "::1"}


class Lambert93Indisponible(RuntimeError):
    """Ollama ne répond pas, ou le modèle n'est pas installé. Le message s'adresse à l'utilisateur."""


def verifier_url_locale(url: str) -> str:
    """Refuse toute adresse qui ferait sortir la demande du poste."""
    morceaux = urlsplit(url.strip())
    if morceaux.scheme not in {"http", "https"} or not morceaux.hostname:
        raise Lambert93Indisponible(f"L'adresse « {url} » n'est pas valide. Exemple : {URL_PAR_DEFAUT}")
    if morceaux.hostname.lower() not in HOTES_LOCAUX:
        raise Lambert93Indisponible(
            f"L'adresse « {url} » n'est pas sur ce poste. La Baguette ne parle qu'à une IA locale "
            "(localhost, 127.0.0.1 ou ::1), pour qu'aucune donnée ne quitte votre machine."
        )
    return url.strip().rstrip("/")


def verifier_modele_local(modele: str) -> str:
    """Refuse les modèles « cloud » d'Ollama : ils passent par Ollama local, mais tournent sur ses serveurs."""
    nom = modele.strip() or MODELE_PAR_DEFAUT
    etiquette = nom.rsplit(":", 1)[1] if ":" in nom else ""
    if etiquette.casefold() == "cloud" or etiquette.casefold().endswith("-cloud"):
        raise Lambert93Indisponible(
            f"Le modèle « {nom} » tourne sur les serveurs d'Ollama, pas sur votre poste. "
            "La Baguette n'utilise que des modèles locaux, pour qu'aucune donnée ne quitte votre machine."
        )
    return nom


def consignes(couches: list[CoucheDisponible]) -> str:
    """Les consignes système envoyées à Lambert 93, avec le catalogue et les couches du projet."""
    lignes = [
        "Vous êtes Lambert 93, l'assistant SIG du plugin QGIS La Baguette. Vous tournez en local, hors ligne.",
        "Votre rôle : transformer la demande de l'utilisateur, écrite en français, en un plan d'étapes.",
        "Vous ne pouvez utiliser QUE les commandes du catalogue ci-dessous, avec exactement leurs paramètres.",
        "",
        "Catalogue :",
    ]
    for c in CATALOGUE.values():
        lignes.append(f"- {c.nom} : {c.description}")
        for p in c.parametres:
            lignes.append(f"    - {p.nom} : {p.description}")
    lignes += ["", "Couches du projet QGIS :"]
    if couches:
        for c in couches:
            nature = f"vecteur, {c.geometrie}" if c.vecteur and c.geometrie else ("vecteur" if c.vecteur else "raster")
            crs = c.crs if c.crs_valide and c.crs else "système de coordonnées non défini"
            lignes.append(f"- « {c.nom} » ({nature}, {crs})")
    else:
        lignes.append("- aucune couche")
    lignes += [
        "",
        "Règles :",
        "- Utilisez le nom exact d'une couche de la liste. N'inventez jamais de couche.",
        "- Les distances sont en mètres : convertissez les kilomètres (2 km = 2000).",
        "- Dans « comprehension », reformulez la demande en une phrase, en vouvoyant l'utilisateur.",
        "- Si la demande est impossible avec le catalogue ou les couches disponibles, renvoyez une liste "
        "« etapes » vide et expliquez pourquoi dans « impossible », en une phrase.",
        "- Répondez uniquement par le JSON demandé.",
    ]
    return "\n".join(lignes)


class Lambert93:
    def __init__(self, url: str = URL_PAR_DEFAUT, modele: str = MODELE_PAR_DEFAUT, delai_s: float = 180.0):
        self.url = verifier_url_locale(url)
        self.modele = verifier_modele_local(modele)
        self.delai_s = delai_s
        # Un ouvreur sans proxy : même si le poste en déclare un, la requête reste locale.
        self._ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _requete(self, chemin: str, corps: dict[str, Any] | None = None) -> Any:
        donnees = json.dumps(corps).encode("utf-8") if corps is not None else None
        requete = urllib.request.Request(
            self.url + chemin,
            data=donnees,
            headers={"Content-Type": "application/json"} if donnees else {},
            method="POST" if donnees else "GET",
        )
        try:
            with self._ouvreur.open(requete, timeout=self.delai_s) as reponse:
                return json.loads(reponse.read().decode("utf-8"))
        except urllib.error.HTTPError as erreur:
            detail = ""
            try:
                detail = json.loads(erreur.read().decode("utf-8")).get("error", "")
            except Exception:
                pass
            if erreur.code == 404 and "not found" in detail:
                raise Lambert93Indisponible(self._message_modele_absent()) from None
            raise Lambert93Indisponible(f"Ollama a répondu par une erreur {erreur.code}. {detail}".strip()) from None
        except (urllib.error.URLError, ConnectionError, socket.timeout, TimeoutError) as erreur:
            raison = getattr(erreur, "reason", erreur)
            if isinstance(raison, (socket.timeout, TimeoutError)):
                raise Lambert93Indisponible(
                    f"Lambert 93 n'a pas répondu en {int(self.delai_s)} secondes. Essayez un modèle plus léger."
                ) from None
            raise Lambert93Indisponible(
                f"Ollama ne répond pas sur {self.url}. Lancez Ollama sur votre poste, puis réessayez."
            ) from None
        except json.JSONDecodeError:
            raise Lambert93Indisponible("Ollama a renvoyé une réponse illisible.") from None

    def _message_modele_absent(self) -> str:
        return (
            f"Le modèle « {self.modele} » n'est pas installé. "
            f"Dans un terminal, lancez : ollama pull {self.modele}"
        )

    def modeles_installes(self) -> list[dict[str, Any]]:
        reponse = self._requete("/api/tags")
        return [m for m in reponse.get("models", []) if isinstance(m, dict)]

    def verifier(self) -> None:
        """Vérifie qu'Ollama répond, que le modèle est installé, et qu'il tourne bien sur ce poste."""
        voulu = self.modele if ":" in self.modele else self.modele + ":latest"
        trouve = next((m for m in self.modeles_installes() if m.get("name") in {voulu, self.modele}), None)
        if trouve is None:
            raise Lambert93Indisponible(self._message_modele_absent())
        # Ollama signale un modèle déporté sur ses serveurs par « remote_host » ou « remote_model ».
        if trouve.get("remote_host") or trouve.get("remote_model"):
            raise Lambert93Indisponible(
                f"Le modèle « {self.modele} » tourne sur les serveurs d'Ollama, pas sur votre poste. "
                "La Baguette n'utilise que des modèles locaux, pour qu'aucune donnée ne quitte votre machine."
            )

    def proposer_plan(self, demande: str, couches: list[CoucheDisponible]) -> dict[str, Any]:
        """Demande un plan à Lambert 93. Renvoie le JSON brut, à vérifier avec plan.construire_plan."""
        corps = {
            "model": self.modele,
            "stream": False,
            "format": schema_json(),
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": consignes(couches)},
                {"role": "user", "content": demande.strip()},
            ],
        }
        reponse = self._requete("/api/chat", corps)
        contenu = (reponse.get("message") or {}).get("content", "")
        try:
            return json.loads(contenu)
        except (json.JSONDecodeError, TypeError):
            raise Lambert93Indisponible("Lambert 93 a répondu dans un format inattendu. Reformulez votre demande.") from None
