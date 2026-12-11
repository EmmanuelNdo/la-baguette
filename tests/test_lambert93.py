"""Lambert 93 face à un faux Ollama local : la requête envoyée, les erreurs, le refus des adresses distantes."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from la_baguette.catalogue import CoucheDisponible
from la_baguette.lambert93 import Lambert93, Lambert93Indisponible, consignes, verifier_modele_local, verifier_url_locale

COUCHES = [CoucheDisponible("écoles", geometrie="point", crs="EPSG:2154")]


class FauxOllama(BaseHTTPRequestHandler):
    requetes: list = []
    modeles = ["qwen2.5:7b"]
    reponse_chat = {"comprehension": "Vous voulez un tampon.", "etapes": []}

    def log_message(self, *args):
        pass

    def _repondre(self, code, corps):
        donnees = json.dumps(corps).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(donnees)))
        self.end_headers()
        self.wfile.write(donnees)

    def do_GET(self):
        FauxOllama.requetes.append(("GET", self.path, None))
        modeles = [{"name": m} for m in FauxOllama.modeles]
        # Un modèle cloud au nom anodin : Ollama le signale par remote_host.
        modeles.append({"name": "deguise:7b", "remote_host": "https://ollama.com:443", "remote_model": "deguise"})
        self._repondre(200, {"models": modeles})

    def do_POST(self):
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FauxOllama.requetes.append(("POST", self.path, corps))
        if corps["model"] not in FauxOllama.modeles:
            self._repondre(404, {"error": f"model '{corps['model']}' not found"})
            return
        self._repondre(200, {"message": {"role": "assistant", "content": json.dumps(FauxOllama.reponse_chat)}})


@pytest.fixture
def ollama():
    FauxOllama.requetes = []
    serveur = HTTPServer(("127.0.0.1", 0), FauxOllama)
    fil = threading.Thread(target=serveur.serve_forever, daemon=True)
    fil.start()
    yield f"http://127.0.0.1:{serveur.server_port}"
    serveur.shutdown()


def test_la_requete_envoyee_a_ollama(ollama, monkeypatch):
    # Un proxy déclaré sur le poste ne doit jamais voir passer la demande.
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.invalid:3128")
    monkeypatch.setenv("http_proxy", "http://proxy.invalid:3128")
    lambert = Lambert93(ollama, "qwen2.5:7b")
    lambert.verifier()
    reponse = lambert.proposer_plan("  un tampon de 1 km autour des écoles ", COUCHES)
    assert reponse == FauxOllama.reponse_chat

    _, chemin, corps = FauxOllama.requetes[-1]
    assert chemin == "/api/chat"
    assert corps["stream"] is False
    assert corps["options"] == {"temperature": 0}
    assert corps["format"]["properties"]["etapes"]["items"]["properties"]["commande"]["enum"] == ["tampon"]
    assert corps["messages"][1] == {"role": "user", "content": "un tampon de 1 km autour des écoles"}
    assert "« écoles » (vecteur, point, EPSG:2154)" in corps["messages"][0]["content"]


def test_modele_absent(ollama):
    lambert = Lambert93(ollama, "mistral")
    with pytest.raises(Lambert93Indisponible, match="ollama pull mistral"):
        lambert.verifier()
    with pytest.raises(Lambert93Indisponible, match="ollama pull mistral"):
        lambert.proposer_plan("x", COUCHES)


def test_ollama_eteint():
    lambert = Lambert93("http://127.0.0.1:9", delai_s=2)
    with pytest.raises(Lambert93Indisponible, match="Lancez Ollama"):
        lambert.verifier()


@pytest.mark.parametrize("url", ["https://api.openai.com", "http://192.168.1.20:11434", "http://ollama.example.org", "ftp://localhost", "localhost:11434"])
def test_les_adresses_distantes_sont_refusees(url):
    with pytest.raises(Lambert93Indisponible):
        verifier_url_locale(url)


@pytest.mark.parametrize("url", ["http://localhost:11434", "http://127.0.0.1:11434/", "http://[::1]:11434"])
def test_les_adresses_locales_sont_acceptees(url):
    assert verifier_url_locale(url) == url.rstrip("/")


def test_les_consignes_vouvoient_et_citent_le_catalogue():
    texte = consignes([])
    assert "Vous êtes Lambert 93" in texte
    assert "- tampon :" in texte
    assert "aucune couche" in texte
    sans_scr = consignes([CoucheDisponible("gares", geometrie="point", crs_valide=False)])
    assert "« gares » (vecteur, point, système de coordonnées non défini)" in sans_scr
    assert "\u2014" not in texte  # jamais de tiret cadratin


@pytest.mark.parametrize("modele", ["gemma4:cloud", "gpt-oss:120b-cloud", "qwen3-coder:480B-CLOUD"])
def test_les_modeles_cloud_sont_refuses(modele):
    with pytest.raises(Lambert93Indisponible, match="serveurs d'Ollama"):
        verifier_modele_local(modele)
    with pytest.raises(Lambert93Indisponible, match="serveurs d'Ollama"):
        Lambert93("http://localhost:11434", modele)


@pytest.mark.parametrize("modele", ["qwen2.5:7b", "mistral", "mistral-nemo:latest", "cloudy:7b"])
def test_les_modeles_locaux_sont_acceptes(modele):
    assert verifier_modele_local(modele) == modele


def test_un_modele_deporte_sans_suffixe_est_refuse(ollama):
    with pytest.raises(Lambert93Indisponible, match="serveurs d'Ollama"):
        Lambert93(ollama, "deguise:7b").verifier()
