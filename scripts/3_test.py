# -*- coding: utf-8 -*-
import sys
import json
import time
import urllib2

print "=== DEBUT : VALIDATION DU DEPLOIEMENT (HEALTH CHECK) ==="
print "Application : %s" % APP_NAME
print "Environnement : %s" % TARGET_ENVIRONMENT

# Résolution de l'URL de l'application selon l'environnement
# Dans un cas réel, ces URLs de healthcheck peuvent être des variables de dossier (Folder Variables)
# du type: ${folder.STAGING_APP_URL} ou ${folder.PROD_APP_URL}
# Ici, nous construisons une URL d'exemple basée sur le nom de l'application
health_check_url = "https://%s.%s.internal/health" % (APP_NAME, TARGET_ENVIRONMENT)
print "Vérification de la santé sur l'URL : %s" % health_check_url

max_retries = 10
wait_seconds = 15
success = False

print "Démarrage de la boucle de validation : %s essais toutes les %s secondes." % (max_retries, wait_seconds)

for attempt in range(1, max_retries + 1):
    print "Essai %s/%s..." % (attempt, max_retries)
    try:
        req = urllib2.Request(health_check_url)
        req.add_header("Accept", "application/json")
        
        response = urllib2.urlopen(req, timeout=5)
        response_code = response.getcode()
        content = json.loads(response.read())
        
        status = content.get("status", "unknown")
        print " -> Code HTTP : %s | Statut applicatif : %s" % (response_code, status.upper())
        
        if response_code == 200 and status in ["up", "healthy", "ok"]:
            print "SUCCES : L'application est en ligne et saine (HEALTHY) !"
            success = True
            break
        else:
            print " -> L'application n'est pas encore prête. Statut : %s" % status
            
    except urllib2.HTTPError as e:
        print " -> Erreur HTTP %s (L'application démarre peut-être encore...)" % e.code
    except urllib2.URLError as e:
        print " -> Erreur de connexion : %s (Le conteneur ou la route DNS n'est pas encore disponible)" % e.reason
    except Exception as e:
        print " -> Erreur inattendue : %s" % str(e)
        
    time.sleep(wait_seconds)

if not success:
    print "ERREUR : Le déploiement a échoué à se stabiliser dans le délai imparti (%s secondes)." % (max_retries * wait_seconds)
    print "Veuillez vérifier les logs de l'application (pods Kubernetes, etc.)."
    sys.exit(1)

print "=== FIN : VALIDATION DU DEPLOIEMENT ==="
