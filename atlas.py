"""Niveau 5 : l'outil unique d'exploitation du réseau Atlas."""
import argparse

import datacenter
import inventaire
import routeur
import sante
from commun import ETUDIANT, PLAN_B, executer


def deployer():
    print(f"Déploiement de l'application de l'étudiant {ETUDIANT}")
    if routeur.existe():
        print(f"1/3 Routeur : {routeur.cible()[0]} déjà là")
    else:
        routeur.creer()
        print(f"1/3 Routeur : {routeur.cible()[0]} traitée")
    s = datacenter.connexion()
    if datacenter.conforme(s):
        print(f"2/3 Datacenter : {datacenter.nom_tenant()} déjà là")
    else:
        datacenter.deployer(s)
        print(f"2/3 Datacenter : {datacenter.nom_tenant()} créé")
    routeur_ok = routeur.existe()
    aci_ok = datacenter.conforme(s)
    if routeur_ok and aci_ok:
        print(f"3/3 Vérification : conforme ({len(datacenter.ATTENDUS)} objets ACI relus)")
    else:
        raise SystemExit(f"3/3 Vérification : NON conforme (routeur : {routeur_ok}, ACI : {aci_ok})")


def etat():
    s = datacenter.connexion()
    print(f"Loopback : {'présente' if routeur.existe() else 'absente'}")
    print(f"Tenant   : {'présent' if datacenter.existe(s) else 'absent'}")


def nettoyer():
    routeur.supprimer()
    datacenter.supprimer(datacenter.connexion())


COMMANDES = {
    "inventaire": (inventaire.main, "liste les équipements et exporte inventaire.csv"),
    "sante": (sante.main, "produit rapport_sante.md avec les alertes"),
    "deployer": (deployer, "crée la Loopback et le tenant ACI, puis les vérifie"),
    "etat": (etat, "indique si la Loopback et le tenant sont présents"),
    "nettoyer": (nettoyer, "supprime la Loopback et le tenant"),
}


def main():
    analyseur = argparse.ArgumentParser(description="Outil NetOps Atlas Distribution")
    sous = analyseur.add_subparsers(dest="commande", required=True)
    for nom, (_, aide) in COMMANDES.items():
        sous.add_parser(nom, help=aide, description=aide)
    choix = analyseur.parse_args().commande
    if PLAN_B:
        print("[PLAN B : réponses enregistrées, aucune modification réelle]")
    COMMANDES[choix][0]()


if __name__ == "__main__":
    executer(main)
