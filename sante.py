"""Niveau 2 : rapport de santé du campus, avec alertes."""
from datetime import datetime

from commun import DOSSIER, PLAN_B, executer
from inventaire import equipements, jeton, lire

SEUIL_SANTE = 80  # alerte si le score du réseau est inférieur
FICHIER_RAPPORT = DOSSIER / "rapport_sante.md"


def clients_par_type(reponse):
    """Transforme la réponse client-health en liste (type, nombre, score)."""
    resultat = []
    for site in reponse:
        for detail in site.get("scoreDetail", []):
            type_client = detail.get("scoreCategory", {}).get("value", "?")
            resultat.append((type_client, detail.get("clientCount", 0),
                             detail.get("scoreValue", -1)))
    return resultat


def generer_rapport():
    token = jeton()
    liste = equipements(token)
    reseau = lire("/dna/intent/api/v1/network-health", token, "dnac_network_health.json")
    clients = lire("/dna/intent/api/v1/client-health", token, "dnac_client_health.json")
    incidents = lire("/dna/intent/api/v1/issues", token, "dnac_issues.json")

    sante = reseau[0] if reseau else {}
    score = sante.get("healthScore")
    injoignables = [e.get("hostname") or "?" for e in liste
                    if e.get("reachabilityStatus") != "Reachable"]
    ouverts = [i for i in incidents if str(i.get("status", "")).lower() == "active"]
    ouverts.sort(key=lambda i: i.get("priority") or "P9")
    graves = [i for i in ouverts if i.get("priority") in ("P1", "P2")]

    alertes = []
    if score is None:
        alertes.append("Score de santé du réseau non disponible")
    elif score < SEUIL_SANTE:
        alertes.append(f"Santé du réseau à {score}, sous le seuil de {SEUIL_SANTE}")
    if injoignables:
        alertes.append("Équipements injoignables : " + ", ".join(injoignables))
    if graves:
        alertes.append(f"{len(graves)} incident(s) actif(s) de priorité P1 ou P2")

    texte = [f"# État du campus Atlas · {datetime.now():%d/%m/%Y %H:%M}", ""]
    if PLAN_B:
        texte += ["*Rapport produit en mode plan B (réponses enregistrées).*", ""]
    texte += ["## Alertes", ""]
    texte += [f"- {a}" for a in alertes] or ["- Aucune alerte"]

    texte += ["", "## Équipements", "",
              f"- Score global : {score}",
              f"- Équipements inventoriés : {len(liste)}",
              f"- En bonne santé : {sante.get('goodCount', '?')}",
              f"- En santé moyenne : {sante.get('fairCount', '?')}",
              f"- En mauvaise santé : {sante.get('badCount', '?')}"]

    texte += ["", "## Clients", "", "| Type | Nombre | Score |", "|---|---|---|"]
    for type_client, nombre, note in clients_par_type(clients):
        note = "aucun client" if note == -1 else note
        texte.append(f"| {type_client} | {nombre} | {note} |")

    texte += ["", "## Incidents ouverts", ""]
    texte += [f"- {i.get('priority', '?')} · {i.get('name', '?')}" for i in ouverts] \
        or ["- Aucun incident ouvert"]
    return "\n".join(texte) + "\n"


def main():
    rapport = generer_rapport()
    FICHIER_RAPPORT.write_text(rapport, encoding="utf-8")
    print(rapport)
    print(f"Fichier écrit : {FICHIER_RAPPORT.name}")


if __name__ == "__main__":
    executer(main)
