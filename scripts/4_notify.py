# -*- coding: utf-8 -*-
import sys
import json
import urllib2

print "=== DEBUT : NOTIFICATION DU RESULTAT ==="
print "Application : %s" % APP_NAME
print "Version : %s" % APP_VERSION
print "Environnement : %s" % TARGET_ENVIRONMENT

# Si le webhook n'est pas défini, on saute l'étape gracieusement au lieu d'échouer la tâche
if not SLACK_WEBHOOK_URL:
    print "ATTENTION : SLACK_WEBHOOK_URL n'est pas configuré. Notification ignorée."
    sys.exit(0)

# Récupération de l'identifiant de la release pour créer un lien cliquable dans la console Digital.ai
release_id = "N/A"
release_link = "#"
if 'release' in globals():
    release_id = release.id
    # On reconstruit un lien direct vers l'UI si on connaît l'URL de base du serveur
    # (par exemple via une variable globale ou de dossier)
    release_link = "/#/releases/%s" % release_id

# Construction d'un message Slack riche et professionnel
slack_payload = {
    "username": "Digital.ai Release Bot",
    "icon_emoji": ":rocket:",
    "text": "*Déploiement Automatisé Terminé avec Succès !*",
    "attachments": [
        {
            "color": "#36a64f",  # Vert
            "title": "Application: %s" % APP_NAME,
            "fields": [
                {
                    "title": "Version",
                    "value": APP_VERSION,
                    "short": True
                },
                {
                    "title": "Environnement Cible",
                    "value": TARGET_ENVIRONMENT.upper(),
                    "short": True
                },
                {
                    "title": "ID de la Release",
                    "value": release_id,
                    "short": False
                }
            ],
            "footer": "Digital.ai Release Automatisé",
            "ts": 123456789  # Dans un environnement réel, on peut générer un vrai timestamp Unix
        }
    ]
}

# Envoi de la notification Slack
json_payload = json.dumps(slack_payload)
print "Envoi de la notification à : %s" % SLACK_WEBHOOK_URL

try:
    req = urllib2.Request(SLACK_WEBHOOK_URL, data=json_payload)
    req.add_header("Content-Type", "application/json")
    
    response = urllib2.urlopen(req, timeout=10)
    response_code = response.getcode()
    
    print "Notification Slack envoyée avec succès (Code : %s)." % response_code

except urllib2.HTTPError as e:
    print "ERREUR : Impossible d'envoyer la notification Slack. Code HTTP : %s" % e.code
    print "Détails : %s" % e.read()
    # Nous ne faisons pas échouer la release entière pour une simple notification Slack échouée,
    # c'est une bonne pratique de résilience de pipeline.
except Exception as e:
    print "ERREUR : Erreur inattendue lors de la notification : %s" % str(e)

print "=== FIN : NOTIFICATION DU RESULTAT ==="
