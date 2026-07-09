# -*- coding: utf-8 -*-
# ==============================================================================
# SCRIPT DE DÉPLOIEMENT CUSTOM API (Sourced from GitLab)
# Ce script sera injecté dynamiquement dans la tâche générée à la volée
# ==============================================================================
import sys
import json
import urllib2

# Ces valeurs seront remplacées à la volée par le générateur lors de l'injection
app_name = "{{APP_NAME}}"
deploy_url = "{{DEPLOY_URL}}"
target_env = "{{TARGET_ENV}}"

print "=== DEPLOIEMENT CUSTOM API : %s ===" % app_name
print "API URL       : %s" % deploy_url
print "Environnement : %s" % target_env

# Lecture du Token depuis l'environnement global Digital.ai
main_dict = sys.modules['__main__'].__dict__
deploy_token = main_dict.get("DEPLOY_API_TOKEN")

payload = {
    "application": app_name,
    "environment": target_env,
    "version": main_dict.get("APP_VERSION", "latest"),
    "triggered_by": "Digital.ai Release Dynamique"
}

try:
    req = urllib2.Request(deploy_url, data=json.dumps(payload))
    req.add_header("Content-Type", "application/json")
    if deploy_token:
        req.add_header("Authorization", "Bearer %s" % deploy_token)
        
    print "[*] Appel du webhook de déploiement..."
    response = urllib2.urlopen(req, timeout=15)
    print "[+] Requête acceptée par l'API (HTTP %s)." % response.getcode()
    print "Détails : %s" % response.read()
except Exception as e:
    print "ERREUR : Échec du déploiement via API : %s" % str(e)
    sys.exit(1)

print "=== FIN DEPLOIEMENT CUSTOM API : %s ===" % app_name
