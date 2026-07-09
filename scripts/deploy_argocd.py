# -*- coding: utf-8 -*-
import sys
import json
import time
import urllib2

print "=== DEBUT : DEPLOIEMENT & SYNC VIA ARGOCD ==="
print "Application dans ArgoCD : %s" % ARGOCD_APP_NAME
print "Serveur ArgoCD : %s" % ARGOCD_URL

# Validation des paramètres obligatoires
if not ARGOCD_URL:
    print "ERREUR : L'URL du serveur ArgoCD (ARGOCD_URL) n'est pas configurée."
    sys.exit(1)

# Nettoyage de l'URL d'ArgoCD
argocd_api_base = ARGOCD_URL.rstrip('/') + "/api/v1"

# Étape 1 : Authentification et Obtention du Token
token = None

if 'ARGOCD_TOKEN' in globals() and ARGOCD_TOKEN:
    print "[*] Utilisation du token d'API ArgoCD fourni."
    token = ARGOCD_TOKEN
elif ('ARGOCD_USER' in globals() and ARGOCD_USER) and ('ARGOCD_PASS' in globals() and ARGOCD_PASS):
    print "[*] Authentification par couple Username/Password..."
    login_url = "%s/session" % argocd_api_base
    login_payload = json.dumps({
        "username": ARGOCD_USER,
        "password": ARGOCD_PASS
    })
    try:
        req = urllib2.Request(login_url, data=login_payload)
        req.add_header("Content-Type", "application/json")
        response = urllib2.urlopen(req, timeout=15)
        res_data = json.loads(response.read())
        token = res_data.get("token")
        print "[+] Connexion réussie, jeton de session obtenu."
    except urllib2.HTTPError as e:
        print "ERREUR : Échec de l'authentification sur ArgoCD. Code : %s" % e.code
        print e.read()
        sys.exit(1)
    except Exception as e:
        print "ERREUR : Impossible de se connecter à la session ArgoCD : %s" % str(e)
        sys.exit(1)
else:
    print "ERREUR : Aucun moyen d'authentification configuré (ARGOCD_TOKEN ou ARGOCD_USER/ARGOCD_PASS manquants)."
    sys.exit(1)


# Étape 2 : Déclenchement de la Synchronisation (Sync)
sync_url = "%s/applications/%s/sync" % (argocd_api_base, ARGOCD_APP_NAME)
sync_payload = json.dumps({
    "revision": "HEAD", # Ou spécifier un tag/branche si besoin
    "prune": True,
    "dryRun": False,
    "strategy": {
        "apply": {
            "force": False
        }
    }
})

print "[*] Envoi de la demande de Sync à ArgoCD..."
try:
    req = urllib2.Request(sync_url, data=sync_payload)
    req.add_header("Authorization", "Bearer %s" % token)
    req.add_header("Content-Type", "application/json")
    
    response = urllib2.urlopen(req, timeout=20)
    print "[+] Demande de Sync reçue et acceptée par ArgoCD (HTTP %s)." % response.getcode()
except urllib2.HTTPError as e:
    # Si l'application est déjà en cours de synchronisation, ArgoCD peut renvoyer une erreur 400.
    # Nous gérons ce cas gracieusement en passant à la phase de surveillance.
    if e.code == 400:
        print "[!] ArgoCD signale qu'une synchronisation est déjà en cours ou requise. Passage au suivi de l'état."
    else:
        print "ERREUR : Échec du déclenchement du Sync. Code : %s" % e.code
        print e.read()
        sys.exit(1)
except Exception as e:
    print "ERREUR : Exception lors de l'appel au Sync ArgoCD : %s" % str(e)
    sys.exit(1)


# Étape 3 : Boucle de surveillance (Wait & Poll) du Sync et du Health Status
app_url = "%s/applications/%s" % (argocd_api_base, ARGOCD_APP_NAME)
max_polls = 15
poll_interval = 20
success = False

print "[*] Début de la surveillance de l'état d'ArgoCD (%s cycles de %s secondes)..." % (max_polls, poll_interval)

for i in range(1, max_polls + 1):
    print "Suivi %s/%s..." % (i, max_polls)
    try:
        req = urllib2.Request(app_url)
        req.add_header("Authorization", "Bearer %s" % token)
        req.add_header("Accept", "application/json")
        
        response = urllib2.urlopen(req, timeout=10)
        app_data = json.loads(response.read())
        
        # Extraction du statut de synchro et de santé
        status_info = app_data.get("status", {})
        sync_status = status_info.get("sync", {}).get("status", "Unknown")
        health_status = status_info.get("health", {}).get("status", "Unknown")
        
        print " -> Sync Status : %s | Health Status : %s" % (sync_status.upper(), health_status.upper())
        
        # Conditions de succès
        if sync_status == "Synced" and health_status == "Healthy":
            print "[+] SUCCÈS : L'application ArgoCD est parfaitement synchronisée et saine (Healthy) !"
            success = True
            break
        # Conditions d'échec critique immédiat
        elif health_status == "Degraded":
            print "[!] ERREUR CRITIQUE : L'application est passée au statut 'Degraded' sur ArgoCD."
            sys.exit(1)
        elif sync_status == "Unknown" or health_status == "Unknown":
            print "[?] Statuts inconnus retournés par l'API, poursuite de la surveillance..."
            
    except urllib2.HTTPError as e:
        print "[!] Erreur de communication HTTP (code %s), nouvel essai..." % e.code
    except Exception as e:
        print "[!] Erreur inattendue de surveillance : %s" % str(e)
        
    time.sleep(poll_interval)

if not success:
    print "ERREUR : Le déploiement ArgoCD n'est pas arrivé à un état stable (Synced + Healthy) à temps."
    sys.exit(1)

print "=== FIN : DEPLOIEMENT & SYNC VIA ARGOCD ==="
