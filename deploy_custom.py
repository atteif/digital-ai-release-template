# -*- coding: utf-8 -*-
# ==============================================================================
# MOTEUR DE DÉPLOIEMENT CUSTOM API (deploy_custom.py)
# Stocké sur GitLab — Exemple de déploiement via un webhook API générique
# ==============================================================================
import sys
import json
import urllib2

def deploy(config):
    deploy_url = config.get("DEPLOY_API_URL")
    deploy_token = config.get("DEPLOY_API_TOKEN")
    app_name = config.get("APP_NAME")
    app_version = config.get("APP_VERSION")
    env = config.get("TARGET_ENVIRONMENT")
    
    print "\n=== DÉBUT DU MOTEUR CUSTOM API ==="
    print "API URL : %s" % deploy_url
    print "App     : %s" % app_name
    print "Version : %s" % app_version
    print "Env     : %s" % env
    
    if not deploy_url or not deploy_token:
        print "ERREUR : Les variables DEPLOY_API_URL ou DEPLOY_API_TOKEN sont absentes."
        sys.exit(1)
        
    payload = {
        "application": app_name,
        "version": app_version,
        "environment": env,
        "requested_by": "Digital.ai Release Bootstrapper"
    }
    
    try:
        req = urllib2.Request(deploy_url, data=json.dumps(payload))
        req.add_header("Authorization", "Bearer %s" % deploy_token)
        req.add_header("Content-Type", "application/json")
        
        response = urllib2.urlopen(req, timeout=15)
        print "[+] Requête acceptée par l'API de déploiement (Code %s)." % response.getcode()
        print "Détails réponse : %s" % response.read()
    except urllib2.HTTPError as e:
        print "ERREUR HTTP sur le déclenchement : %s" % e.code
        print e.read()
        sys.exit(1)
    except Exception as e:
        print "ERREUR lors du déploiement : %s" % str(e)
        sys.exit(1)
        
    print "=== FIN DU MOTEUR CUSTOM API ===\n"
