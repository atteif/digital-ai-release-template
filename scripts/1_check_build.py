# -*- coding: utf-8 -*-
import sys
import json
import urllib2

print "=== DEBUT : VERIFICATION DU BUILD GITLAB ==="
print "Application : %s" % APP_NAME
print "Version/Tag : %s" % APP_VERSION
print "Serveur GitLab : %s" % GITLAB_URL

# Validation des variables obligatoires
if not GITLAB_URL or not GITLAB_TOKEN:
    print "ERREUR : Les variables de connexion GitLab (GITLAB_URL, GITLAB_TOKEN) ne sont pas configurées."
    sys.exit(1)

# Nettoyage de l'URL pour s'assurer qu'elle n'a pas de slash final
gitlab_api_base = GITLAB_URL.rstrip('/') + "/api/v4"

# Exemple d'appel API GitLab : Vérifier l'état du projet et des commits/pipelines
# On encode le nom du projet ( namespace / nom-projet ) pour l'API GitLab
project_encoded = urllib2.quote(APP_NAME)
url = "%s/projects/%s/pipelines?ref=%s" % (gitlab_api_base, project_encoded, APP_VERSION)

print "Requête API GitLab : %s" % url

try:
    req = urllib2.Request(url)
    req.add_header("PRIVATE-TOKEN", GITLAB_TOKEN)
    req.add_header("Accept", "application/json")
    
    # Exécution de la requête HTTP
    response = urllib2.urlopen(req, timeout=15)
    data = json.loads(response.read())
    
    if not data:
        print "ERREUR : Aucun pipeline trouvé sur GitLab pour la référence '%s'." % APP_VERSION
        sys.exit(1)
        
    # Analyse du dernier pipeline trouvé
    latest_pipeline = data[0]
    pipeline_id = latest_pipeline.get("id")
    status = latest_pipeline.get("status")
    web_url = latest_pipeline.get("web_url")
    
    print "Dernier pipeline GitLab trouve : ID #%s" % pipeline_id
    print "Statut du pipeline : %s" % status.upper()
    print "Lien vers le pipeline : %s" % web_url
    
    if status == "success":
        print "SUCCES : Le pipeline GitLab est au statut 'success'. Validation OK pour le déploiement !"
    elif status in ["running", "pending"]:
        print "ATTENTION : Le pipeline GitLab est toujours en cours d'exécution (%s)." % status
        print "Veuillez patienter ou relancer la tâche ultérieurement."
        sys.exit(1)
    else:
        print "ERREUR : Le pipeline GitLab a échoué ou a été annulé (Statut: %s)." % status
        sys.exit(1)

except urllib2.HTTPError as e:
    print "ERREUR : Erreur HTTP lors de l'appel à GitLab API. Code : %s" % e.code
    print "Détails de l'erreur : %s" % e.read()
    sys.exit(1)
except Exception as e:
    print "ERREUR : Une erreur inattendue est survenue : %s" % str(e)
    sys.exit(1)

print "=== FIN : VERIFICATION DU BUILD GITLAB ==="
