# Projet NetOps Atlas Distribution
Étudiante : Fatima El Filali · Code : E73 · GSR2, ENSA Tanger

## Installation (macOS)
    python3 -m venv venv
    source venv/bin/activate
    python -m pip install -r requirements.txt
    cp .env.exemple .env      # puis remplir .env

## Utilisation
    python atlas.py inventaire   # liste et CSV
    python atlas.py sante        # rapport avec alertes
    python atlas.py deployer     # Loopback + tenant ACI (relançable)
    python atlas.py etat         # présent ou absent
    python atlas.py nettoyer     # supprime vos objets

PLAN_B=1 dans .env : réponses enregistrées, aucune requête envoyée.

## Sandboxes utilisées
| Sandbox | Date | Mode (réel ou plan B) | Erreur éventuelle |
|---|---|---|---|
| Catalyst Center Always-On | 25-26/12/2026 | réel | aucune erreur API |
| Catalyst 8000 Always-On | 26/12/2026 | plan B | 404 openresty, port 830 injoignable |
| ACI Simulator Always-On | 26/12/2026 | réel | aucune |

## Code généré avec une IA
Les scripts Python ont été générés avec l'assistant Claude, comme autorisé oralement par l'enseignant. Je les ai exécutés et vérifiés.

## Panne du routeur (26/12/2026)
Niveau 3 réalisé en plan B. Sandbox Catalyst 8000 Always-On active, mais RESTCONF répondait « 404 Not Found (openresty) » et NETCONF « Could not open socket » sur le port 830. Les messages d’erreur ci-dessus ont été relevés dans le terminal le 26/12/2026.

## Niveau 5
Le routeur étant en panne, deployer, etat et nettoyer ont été montrés en plan B (aucune modification réelle). La capture 16 vient du plan B. L’idempotence réelle a été vérifiée sur ACI (capture 16b).

Second essai le 26/12/2026 après relance de la sandbox : même erreur 404.
