"""Niveau 4 : tenant ACI de l'étudiant, par l'API de l'APIC."""
import sys

import requests

from commun import (DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer,
                    numero_etudiant, param, planb)

ATTENDUS = {("fvCtx", "vrf-prod"), ("fvBD", "bd-boutique"),
            ("fvAEPg", "web"), ("fvAEPg", "db"), ("vzBrCP", "web-vers-db")}
LIBELLES = {"fvCtx": "VRF", "fvBD": "Bridge domain",
            "fvAEPg": "EPG", "vzBrCP": "Contrat"}


def nom_tenant():
    if not 1 <= numero_etudiant() <= 99:
        raise SystemExit("ETUDIANT doit valoir E01 à E99 dans le fichier .env")
    return f"Atlas-{ETUDIANT}"


def appel(session, methode, chemin, **options):
    url = param("APIC_URL").rstrip("/") + chemin
    r = session.request(methode, url, verify=VERIFIER_TLS, timeout=DELAI, **options)
    r.raise_for_status()
    return r


def connexion():
    """Ouvre une session ; le cookie APIC-cookie y est conservé."""
    session = requests.Session()
    if not PLAN_B:
        identite = {"aaaUser": {"attributes": {"name": param("APIC_USER"),
                                               "pwd": param("APIC_PASSWORD")}}}
        appel(session, "POST", "/api/aaaLogin.json", json=identite)
    return session


def lister_tenants(s):
    if PLAN_B:
        donnees = planb("aci_tenants.json")
    else:
        donnees = appel(s, "GET", "/api/class/fvTenant.json").json()
    return [o["fvTenant"]["attributes"]["name"] for o in donnees["imdata"]]


def objet(classe, enfants=None, **attributs):
    """Construit un objet ACI : {classe: {attributes, children}}."""
    contenu = {"attributes": attributs}
    if enfants:
        contenu["children"] = enfants
    return {classe: contenu}


def modele_tenant():
    bd = objet("fvBD", name="bd-boutique", enfants=[
        objet("fvRsCtx", tnFvCtxName="vrf-prod"),
        objet("fvSubnet", ip=f"10.{100 + numero_etudiant()}.1.1/24")])
    filtre = objet("vzFilter", name="postgresql", enfants=[
        objet("vzEntry", name="tcp-5432", etherT="ip", prot="tcp",
              dFromPort="5432", dToPort="5432")])
    contrat = objet("vzBrCP", name="web-vers-db", enfants=[
        objet("vzSubj", name="sql", enfants=[
            objet("vzRsSubjFiltAtt", tnVzFilterName="postgresql")])])
    web = objet("fvAEPg", name="web", enfants=[
        objet("fvRsBd", tnFvBDName="bd-boutique"),
        objet("fvRsCons", tnVzBrCPName="web-vers-db")])
    db = objet("fvAEPg", name="db", enfants=[
        objet("fvRsBd", tnFvBDName="bd-boutique"),
        objet("fvRsProv", tnVzBrCPName="web-vers-db")])
    return objet("fvTenant", name=nom_tenant(),
                 descr=f"Projet NetOps, etudiant {ETUDIANT}",
                 enfants=[objet("fvCtx", name="vrf-prod"), bd, filtre, contrat,
                          objet("fvAp", name="boutique", enfants=[web, db])])


def contenu(s):
    """Ensemble des objets (classe, nom) présents dans le tenant."""
    if PLAN_B:
        donnees = planb("aci_tenant_contenu.json")
    else:
        chemin = (f"/api/mo/uni/tn-{nom_tenant()}.json?query-target=subtree"
                  "&target-subtree-class=fvCtx,fvBD,fvAEPg,vzBrCP")
        donnees = appel(s, "GET", chemin).json()
    return {(classe, o[classe]["attributes"]["name"])
            for o in donnees["imdata"] for classe in o}


def conforme(s):
    return ATTENDUS <= contenu(s)


def deployer(s):
    if PLAN_B:
        print(f"{nom_tenant()} : déploiement simulé (plan B, aucune requête envoyée)")
        return
    r = appel(s, "POST", "/api/mo/uni.json", json=modele_tenant())
    print(f"{nom_tenant()} : déployé (HTTP {r.status_code})")


def verifier(s):
    trouves = contenu(s)
    if not trouves:
        print(f"{nom_tenant()} : absent ou vide")
        return False
    for classe, nom in sorted(trouves):
        print(f"  {LIBELLES.get(classe, classe):<14} {nom}")
    manquants = ATTENDUS - trouves
    if manquants:
        print("Objets manquants : " + ", ".join(n for _, n in manquants))
    return not manquants


def existe(s):
    return nom_tenant() in lister_tenants(s) or (PLAN_B and bool(contenu(s)))


def supprimer(s):
    if PLAN_B:
        print(f"{nom_tenant()} : suppression simulée (plan B, aucune requête envoyée)")
    elif not existe(s):
        print(f"{nom_tenant()} : déjà absent")
    else:
        r = appel(s, "DELETE", f"/api/mo/uni/tn-{nom_tenant()}.json")
        print(f"{nom_tenant()} : supprimé (HTTP {r.status_code})")


def lister(s):
    noms = lister_tenants(s)
    print(f"{len(noms)} tenants sur l'APIC : {', '.join(noms)}")


ACTIONS = {"lister": lister, "deployer": deployer,
           "verifier": verifier, "supprimer": supprimer}


def main():
    demandees = sys.argv[1:] or ["lister", "deployer", "verifier"]
    for action in demandees:
        if action not in ACTIONS:
            raise SystemExit("Actions possibles : " + ", ".join(ACTIONS))
    session = connexion()
    for action in demandees:
        ACTIONS[action](session)


if __name__ == "__main__":
    executer(main)
