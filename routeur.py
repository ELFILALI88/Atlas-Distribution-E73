"""Niveau 3 : configuration du routeur IOS XE (RESTCONF et NETCONF)."""
import sys
from xml.dom import minidom

import requests

from commun import (DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer,
                    numero_etudiant, param, planb)

INTERFACES = "ietf-interfaces:interfaces"
ENTETES = {"Accept": "application/yang-data+json",
           "Content-Type": "application/yang-data+json"}


def numero():
    n = numero_etudiant()
    if not 1 <= n <= 99:
        raise SystemExit("ETUDIANT doit valoir E01 à E99 dans le fichier .env")
    return n


def nom_loopback():
    return f"Loopback{100 + numero()}"


def adresse_loopback():
    return f"10.100.{numero()}.1"


def requete(methode, chemin, **options):
    """Envoie une requête RESTCONF au routeur."""
    url = (f"https://{param('XE_HOST')}:{param('XE_RESTCONF_PORT', '443')}"
           f"/restconf/data/{chemin}")
    return requests.request(methode, url, headers=ENTETES,
                            auth=(param("XE_USER"), param("XE_PASSWORD")),
                            verify=VERIFIER_TLS, timeout=DELAI, **options)


def interfaces():
    if PLAN_B:
        donnees = planb("restconf_interfaces.json")
    else:
        r = requete("GET", INTERFACES)
        r.raise_for_status()
        donnees = r.json()
    return donnees[INTERFACES]["interface"]


def adresses(interface):
    return interface.get("ietf-ip:ipv4", {}).get("address", [])


def lire():
    if PLAN_B:
        nom = planb("restconf_hostname.json")
    else:
        r = requete("GET", "Cisco-IOS-XE-native:native/hostname")
        r.raise_for_status()
        nom = r.json()
    print(f"Routeur : {nom['Cisco-IOS-XE-native:hostname']}")
    modele = "{:<20} {:<32} {:<7} {}"
    print(modele.format("Interface", "Adresse", "Active", "Description"))
    for i in interfaces():
        ip = ", ".join(f"{a['ip']}/{a.get('netmask', '')}" for a in adresses(i)) or "-"
        print(modele.format(i["name"], ip, str(i.get("enabled", "")),
                            i.get("description", "")))


def cible():
    """Interface à vérifier. Les réponses du plan B sont celles de l'étudiant E07."""
    if PLAN_B:
        return "Loopback107", "10.100.7.1"
    return nom_loopback(), adresse_loopback()


def existe():
    """Vrai si la Loopback existe avec la bonne adresse."""
    nom, ip = cible()
    return any(i["name"] == nom and any(a["ip"] == ip for a in adresses(i))
               for i in interfaces())


def creer():
    nom = nom_loopback()
    corps = {"ietf-interfaces:interface": {
        "name": nom,
        "description": f"Projet Atlas - etudiant {ETUDIANT}",
        "type": "iana-if-type:softwareLoopback",
        "enabled": True,
        "ietf-ip:ipv4": {"address": [
            {"ip": adresse_loopback(), "netmask": "255.255.255.255"}]}}}
    if PLAN_B:
        print(f"{nom} : création simulée (plan B, aucune requête envoyée)")
        return
    r = requete("PUT", f"{INTERFACES}/interface={nom}", json=corps)
    r.raise_for_status()
    action = "créée" if r.status_code == 201 else "mise à jour"
    print(f"{nom} : {action} (HTTP {r.status_code})")


def verifier():
    nom, ip = cible()
    if PLAN_B:
        print("Plan B : vérification sur les données enregistrées de E07")
    for i in interfaces():
        if i["name"] == nom and any(a["ip"] == ip for a in adresses(i)):
            masque = adresses(i)[0].get("netmask", "")
            print(f"Vérification : {nom} {ip}/{masque} « {i.get('description', '')} »")
            return True
    print(f"Vérification : {nom} avec l'adresse {ip} est absente")
    return False


def netconf():
    nom = cible()[0]
    if PLAN_B:
        xml = planb("netconf_loopback.xml")
    else:
        from ncclient import manager  # importé ici : inutile pour le reste
        filtre = ('<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">'
                  f'<interface><name>{nom}</name></interface></interfaces>')
        try:
            with manager.connect(host=param("XE_HOST"),
                                 port=int(param("XE_NETCONF_PORT", "830")),
                                 username=param("XE_USER"),
                                 password=param("XE_PASSWORD"),
                                 hostkey_verify=False,  # sandbox uniquement
                                 look_for_keys=False, allow_agent=False,
                                 device_params={"name": "iosxe"},
                                 timeout=DELAI) as m:
                xml = m.get_config(source="running", filter=("subtree", filtre)).xml
        except Exception as e:
            raise SystemExit(f"NETCONF impossible ({type(e).__name__}) : {e}")
    jolie = minidom.parseString(xml.encode("utf-8")).toprettyxml(indent="  ")
    print("\n".join(l for l in jolie.splitlines() if l.strip()))


def supprimer():
    nom = nom_loopback()
    if PLAN_B:
        print(f"{nom} : suppression simulée (plan B, aucune requête envoyée)")
        return
    r = requete("DELETE", f"{INTERFACES}/interface={nom}")
    if r.status_code == 404:
        print(f"{nom} : déjà absente (HTTP 404)")
        return
    r.raise_for_status()
    print(f"{nom} : supprimée (HTTP {r.status_code})")


ACTIONS = {"lire": lire, "creer": creer, "verifier": verifier,
           "netconf": netconf, "supprimer": supprimer}


def main():
    demandees = sys.argv[1:] or ["lire", "creer", "verifier", "netconf"]
    for action in demandees:
        if action not in ACTIONS:
            raise SystemExit("Actions possibles : " + ", ".join(ACTIONS))
    for action in demandees:
        ACTIONS[action]()


if __name__ == "__main__":
    executer(main)
