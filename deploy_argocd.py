# -*- coding: utf-8 -*-
# ==============================================================================
# MOTEUR DE DÉPLOIEMENT ARGO CD (deploy_argocd.py)
# Stocké sur GitLab — Interagit avec l'API REST d'ArgoCD (Sync & Poll)
# ==============================================================================
import sys
import json
import time
import urllib2

def deploy(config):
    argocd_url = config.get("ARGOCD_URL")
    argocd_token = config.get("ARGOCD_TOKEN")
    argocd_user = config.get("ARGOCD_USER")
    argocd_pass = config.get("ARGOCD_PASS")
    argocd_app_name = config.get("ARGOCD_APP_NAME")
    
    print "\n=== DÉBUT DU MOTEUR ARGO CD ==="
    print "Serveur ArgoCD : %s" % argocd_url
    print "Application    : %s" % argocd_app_name
    
    argocd_api_base = argocd_url.rstrip('/') + "/api/v1"
    token = None
    
    # 1. Gestion de l'authentification
    if argocd_token:
        print "[*] Authentification via Token d'API ArgoCD fourni."
        token = argocd_token
    elif argocd_user and argocd_pass:
        print "[*] Authentification par couple Username/Password..."
        login_url = "%s/session" % argocd_api_base
        login_payload = json.dumps({
            "username": argocd_user,
            "password": argocd_pass
        })
        try:
            req = urllib2.Request(login_url, data=login_payload)
            req.add_header("Content-Type", "application/json")
            response = urllib2.urlopen(req, timeout=15)
            res_data = json.loads(response.read())
            token = res_data.get("token")
            print "[+] Connexion réussie, jeton de session temporaire obtenu."
        except urllib2.HTTPError as e:
            print "ERREUR : Échec d'authentification sur ArgoCD (HTTP %s)" % e.code
            print e.read()
            sys.exit(1)
        except Exception as e:
            print "ERREUR : Impossible de joindre l'API ArgoCD session : %s" % str(e)
            sys.exit(1)
    else:
        print "ERREUR : Aucune méthode de connexion à ArgoCD n'est fournie (Token ou User/Pass)."
        sys.exit(1)
        
    # 2. Déclenchement du Sync de l'Application ArgoCD
    sync_url = "%s/applications/%s/sync" % (argocd_api_base, argocd_app_name)
    sync_payload = json.dumps({
        "revision": "HEAD",
        "prune": True,
        "dryRun": False,
        "strategy": {
            "apply": {
                "force": False
            }
        }
    })
    
    print "[*] Envoi de la commande de Sync à ArgoCD..."
    try:
        req = urllib2.Request(sync_url, data=sync_payload)
        req.add_header("Authorization", "Bearer %s" % token)
        req.add_header("Content-Type", "application/json")
        response = urllib2.urlopen(req, timeout=20)
        print "[+] Synchronisation initiée avec succès par ArgoCD."
    except urllib2.HTTPError as e:
        if e.code == 400:
            print "[!] ArgoCD signale qu'une synchronisation est déjà en cours ou en attente. Suivi d'état direct."
        else:
            print "ERREUR lors du déclenchement du Sync : HTTP %s" % e.code
            print e.read()
            sys.exit(1)
    except Exception as e:
        print "ERREUR lors de la connexion au Sync : %s" % str(e)
        sys.exit(1)
        
    # 3. Boucle de surveillance active (Wait & Poll) du Sync et du Health Status
    app_url = "%s/applications/%s" % (argocd_api_base, argocd_app_name)
    max_polls = 15
    poll_interval = 20
    success = False
    
    print "[*] Début de la surveillance active (%s cycles de %s secondes)..." % (max_polls, poll_interval)
    
    for i in range(1, max_polls + 1):
        print "Suivi %s/%s..." % (i, max_polls)
        try:
            req = urllib2.Request(app_url)
            req.add_header("Authorization", "Bearer %s" % token)
            req.add_header("Accept", "application/json")
            
            response = urllib2.urlopen(req, timeout=10)
            app_data = json.loads(response.read())
            
            status_info = app_data.get("status", {})
            sync_status = status_info.get("sync", {}).get("status", "Unknown")
            health_status = status_info.get("health", {}).get("status", "Unknown")
            
            print " -> État Synchro : %s | État Santé Pods : %s" % (sync_status.upper(), health_status.upper())
            
            if sync_status == "Synced" and health_status == "Healthy":
                print "[+] SUCCÈS : L'application ArgoCD est de nouveau synchrone et Healthy !"
                success = True
                break
            elif health_status == "Degraded":
                print "ERREUR : L'application est passée au statut 'Degraded' sur ArgoCD. Échec immédiat."
                sys.exit(1)
                
        except urllib2.HTTPError as e:
            print "[!] Erreur de communication avec l'API ArgoCD (HTTP %s), nouvel essai..." % e.code
        except Exception as e:
            print "[!] Erreur inattendue de surveillance : %s" % str(e)
            
        time.sleep(poll_interval)
        
    if not success:
        print "ERREUR : L'application ArgoCD n'a pas réussi à se synchroniser et se stabiliser à temps."
        sys.exit(1)
        
    print "=== FIN DU MOTEUR ARGO CD ===\n"
