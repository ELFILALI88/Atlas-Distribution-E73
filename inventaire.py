"""Niveau 1 : inventaire des équipements du campus (Catalyst Center)."""
import csv

import requests

from commun import DELAI, DOSSIER, PLAN_B, VERIFIER_TLS, executer, param, planb

FICHIER_CSV = DOSSIER / "inventaire.csv"


def url_base():
    return param("DNAC_URL").rstrip("/")


def jeton():
    """Demande un jeton d'authentification à Catalyst Center."""
    if PLAN_B:
        return planb("dnac_token.json")["Token"]
    r = requests.post(f"{url_base()}/dna/system/api/v1/auth/token",
                      auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
                      verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.json()["Token"]


def lire(chemin, token, fichier_planb):
    """GET sur Catalyst Center ; renvoie la liste rangée dans « response »."""
    if PLAN_B:
        return planb(fichier_planb)["response"]
    r = requests.get(f"{url_base()}{chemin}",
                     headers={"X-Auth-Token": token, "Accept": "application/json"},
                     verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.json()["response"]


def equipements(token):
    return lire("/dna/intent/api/v1/network-device", token, "dnac_network_device.json")


def ligne(e):
    """Les cinq informations demandées pour un équipement."""
    return [e.get("hostname") or "-", e.get("managementIpAddress") or "-",
            e.get("platformId") or "-", e.get("softwareVersion") or "-",
            e.get("reachabilityStatus") or "-"]


def afficher(lignes):
    modele = "{:<28} {:<16} {:<22} {:<12} {}"
    print(modele.format("Nom", "Adresse IP", "Modèle", "Version", "État"))
    for valeurs in lignes:
        print(modele.format(*valeurs))


def exporter(lignes):
    with open(FICHIER_CSV, "w", newline="", encoding="utf-8-sig") as f:
        ecrivain = csv.writer(f, delimiter=";")
        ecrivain.writerow(["Nom", "Adresse IP", "Modèle", "Version", "État"])
        ecrivain.writerows(lignes)


def main():
    if PLAN_B:
        print("[PLAN B : réponses enregistrées]")
    lignes = [ligne(e) for e in equipements(jeton())]
    afficher(lignes)
    exporter(lignes)
    print(f"{len(lignes)} équipements · fichier : {FICHIER_CSV.name}")


if __name__ == "__main__":
    executer(main)
