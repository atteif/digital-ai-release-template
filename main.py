# -*- coding: utf-8 -*-
# ==============================================================================
# ORCHESTRATEUR PRINCIPAL (main.py)
# Stocké sur GitLab — Coordonne les phases du déploiement
# ==============================================================================
import sys
import init
import deploy_argocd
import common

def run():
    print "=== DEBUT DE L'EXÉCUTION DE L'ORCHESTRATEUR ==="
    
    # 1. Chargement et initialisation des variables via le fichier init.py
    config = init.load_config()
    
    print "\n--- RÉSUMÉ DES PARAMÈTRES DE DEPLOY ---"
    print "Application          : %s" % config["APP_NAME"]
    print "Version              : %s" % config["APP_VERSION"]
    print "Environnement Cible  : %s" % config["TARGET_ENVIRONMENT"].upper()
    print "Type de Déploiement  : %s" % config["DEPLOY_TYPE"].upper()
    print "Release ID           : %s" % config["RELEASE_ID"]
    print "----------------------------------------\n"
    
    # Message de notification de début de déploiement (optionnel)
    common.notify_slack(config, "*Début du déploiement orchestré* pour l'application %s en version `%s`." % (config["APP_NAME"], config["APP_VERSION"]), is_success=True)

    # 2. Exécution du moteur de déploiement approprié
    try:
        if config["DEPLOY_TYPE"] == "argocd":
            print "[*] Moteur sélectionné : ARGO CD"
            deploy_argocd.deploy(config)
            
        elif config["DEPLOY_TYPE"] == "custom_api":
            print "[*] Moteur sélectionné : CUSTOM API (Non configuré)"
            # Vous pourrez rajouter un script deploy_custom.py et l'appeler ici
            print "ERREUR : Le moteur CUSTOM API n'est pas encore implémenté."
            sys.exit(1)
            
        else:
            print "ERREUR : Type de déploiement inconnu : %s" % config["DEPLOY_TYPE"]
            sys.exit(1)
            
        # 3. Notification de fin de déploiement réussie
        success_msg = "*Déploiement réussi avec succès !*\nL'application %s en version `%s` est en ligne et saine (Healthy)." % (config["APP_NAME"], config["APP_VERSION"])
        common.notify_slack(config, success_msg, is_success=True)
        print "\n[+] ORCHESTRATION TERMINÉE : Déploiement réussi !"
        
    except Exception as e:
        # En cas de crash inattendu, on tente d'envoyer une notification Slack avant de faire échouer la tâche
        fail_msg = "*ÉCHEC DU DÉPLOIEMENT* pour l'application %s en version `%s`.\nErreur constatée : %s" % (config["APP_NAME"], config["APP_VERSION"], str(e))
        common.notify_slack(config, fail_msg, is_success=False)
        raise e
