# -*- coding: utf-8 -*-
import sys
import json
import urllib2

print "=== DEBUT : DECLENCHEMENT DU DEPLOIEMENT ==="
print "Application : %s" % APP_NAME
print "Version : %s" % APP_VERSION
print "Environnement cible : %s" % TARGET_ENVIRONMENT
print "API de déploiement : %s" % DEPLOY_API_URL

# Validation des variables obligatoires
if not DEPLOY_API_URL or not DEPLOY_API_TOKEN:
    print "ERREUR : Les variables de connexion à l'API de déploiement (DEPLOY_API_URL, DEPLOY_API_TOKEN) sont absentes."
    sys.exit(1)

# Préparation du payload de déploiement
# Ce payload s'adapte à l'API cible (K8s, AWX, webhook de déploiement interne, etc.)
payload = {
    "application": APP_NAME,
    "version": APP_VERSION,
    "environment": TARGET_ENVIRONMENT,
    "requested_by": "Digital.ai Release",
    "release_id": release.id if 'release' in globals() else "local-test"
}

json_payload = json.dumps(payload)
print "Données envoyées à l'API : %s" % json_payload

try:
    req = urllib2.Request(DEPLOY_API_URL, data=json_payload)
    req.add_header("Authorization", "Bearer %s" % DEPLOY_API_TOKEN)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    
    # Exécution de la requête POST pour lancer le déploiement
    response = urllib2.urlopen(req, timeout=30)
    response_code = response.getcode()
    response_content = response.read()
    
    print "Statut de la réponse de l'API de déploiement : %s" % response_code
    print "Corps de la réponse : %s" % response_content
    
    if response_code in [200, 201, 202]:
        data = json.loads(response_content)
        deployment_id = data.get("deployment_id", "N/A")
        print "SUCCES : Déploiement initié avec succès ! ID de déploiement généré : %s" % deployment_id
    else:
        print "ERREUR : Le déploiement a été rejeté par l'API (Code : %s)" % response_code
        sys.exit(1)

except urllib2.HTTPError as e:
    print "ERREUR : Erreur HTTP lors du déclenchement du déploiement. Code : %s" % e.code
    print "Détails de l'erreur : %s" % e.read()
    sys.exit(1)
except Exception as e:
    print "ERREUR : Une erreur inattendue est survenue : %s" % str(e)
    sys.exit(1)

print "=== FIN : DECLENCHEMENT DU DEPLOIEMENT ==="
