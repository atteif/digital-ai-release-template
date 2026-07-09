# -*- coding: utf-8 -*-
# ==============================================================================
# MODULE DE FONCTIONS COMMUNES (common.py)
# Stocké sur GitLab — Fournit les outils transverses aux scripts
# ==============================================================================
import urllib2
import json

def notify_slack(config, message, is_success=True):
    """
    Envoie une notification formatée et riche sur Slack en utilisant un webhook.
    Si l'URL du webhook n'est pas définie, la fonction ignore l'étape de façon silencieuse.
    """
    slack_url = config.get("SLACK_WEBHOOK_URL")
    if not slack_url:
        print "[*] SLACK : Webhook non configuré. Notification Slack ignorée."
        return
        
    color = "#36a64f" if is_success else "#ff0000"
    emoji = ":rocket:" if is_success else ":warning:"
    
    slack_payload = {
        "username": "Digital.ai Release Bot",
        "icon_emoji": emoji,
        "text": message,
        "attachments": [
            {
                "color": color,
                "fields": [
                    {
                        "title": "Application",
                        "value": config.get("APP_NAME"),
                        "short": True
                    },
                    {
                        "title": "Version",
                        "value": config.get("APP_VERSION"),
                        "short": True
                    },
                    {
                        "title": "Environnement",
                        "value": config.get("TARGET_ENVIRONMENT").upper(),
                        "short": True
                    },
                    {
                        "title": "ID de la Release Digital.ai",
                        "value": config.get("RELEASE_ID"),
                        "short": False
                    }
                ],
                "footer": "Déploiement Continu Automatisé",
            }
        ]
    }
    
    try:
        req = urllib2.Request(slack_url, data=json.dumps(slack_payload))
        req.add_header("Content-Type", "application/json")
        response = urllib2.urlopen(req, timeout=10)
        print "[+] SLACK : Notification envoyée avec succès (Code : %s)." % response.getcode()
    except Exception as e:
        print "[!] SLACK : Impossible d'envoyer la notification : %s" % str(e)
