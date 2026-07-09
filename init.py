# -*- coding: utf-8 -*-
# ==============================================================================
# FICHIER D'INITIALISATION DES VARIABLES (init.py)
# Stocké sur GitLab — Charge et valide les variables de Digital.ai Release
# ==============================================================================
import sys

def load_config():
    """
    Récupère de manière sécurisée les variables globales, de release et de dossier
    depuis l'environnement de l'interpréteur Jython de Digital.ai Release.
    """
    # Dans l'environnement d'exécution de Digital.ai Release (Jython),
    # toutes les variables de la release en cours sont accessibles dans l'espace global
    # de l'interpréteur (__main__).
    main_dict = sys.modules['__main__'].__dict__
    
    # 1. Extraction des variables clés
    config = {
        # --- Variables obligatoires de Release (Saisies par l'utilisateur / GitLab) ---
        "APP_NAME": main_dict.get("APP_NAME"),
        "APP_VERSION": main_dict.get("APP_VERSION"),
        "TARGET_ENVIRONMENT": main_dict.get("TARGET_ENVIRONMENT", "staging"),
        "DEPLOY_TYPE": main_dict.get("DEPLOY_TYPE", "argocd"),
        
        # --- Variables de Dossier (Folder Variables) configurées pour ArgoCD ---
        "ARGOCD_URL": main_dict.get("ARGOCD_URL"),
        "ARGOCD_TOKEN": main_dict.get("ARGOCD_TOKEN"),
        "ARGOCD_USER": main_dict.get("ARGOCD_USER"),
        "ARGOCD_PASS": main_dict.get("ARGOCD_PASS"),
        "ARGOCD_APP_NAME": main_dict.get("ARGOCD_APP_NAME"),
        
        # --- Variables de Dossier (Folder Variables) configurées pour GitLab ---
        "GITLAB_URL": main_dict.get("GITLAB_URL"),
        "GITLAB_TOKEN": main_dict.get("GITLAB_TOKEN"),
        "GITLAB_PROJECT_ID": main_dict.get("GITLAB_PROJECT_ID"),
        "GITLAB_BRANCH": main_dict.get("GITLAB_BRANCH", "main"),
        
        # --- Variables de Dossier pour les Notifications ---
        "SLACK_WEBHOOK_URL": main_dict.get("SLACK_WEBHOOK_URL"),
        
        # --- Objet natif de la Release en cours ---
        "RELEASE_ID": main_dict.get("release").id if "release" in main_dict else "local-test"
    }
    
    # 2. Nettoyage et normalisation des valeurs des variables
    # (par exemple, supprimer les espaces en début/fin de chaîne)
    for key in config:
        if isinstance(config[key], basestring if 'basestring' in globals() else str):
            config[key] = config[key].strip()
            
    # Si le nom d'application ArgoCD n'est pas spécifié, on utilise le nom de l'application GitLab
    if not config["ARGOCD_APP_NAME"]:
        config["ARGOCD_APP_NAME"] = config["APP_NAME"]
        
    # 3. Validation des variables indispensables
    print "[*] Validation des variables d'initialisation..."
    
    errors = []
    if not config["APP_NAME"]:
        errors.append("APP_NAME (Nom de l'application) est requis.")
    if not config["APP_VERSION"]:
        errors.append("APP_VERSION (Version / Tag) est requis.")
        
    if config["DEPLOY_TYPE"] == "argocd":
        if not config["ARGOCD_URL"]:
            errors.append("ARGOCD_URL est requis pour un déploiement ArgoCD.")
        if not config["ARGOCD_TOKEN"] and not (config["ARGOCD_USER"] and config["ARGOCD_PASS"]):
            errors.append("Soit ARGOCD_TOKEN soit (ARGOCD_USER et ARGOCD_PASS) doivent être configurés.")
            
    if errors:
        print "[-] ERREURS D'INITIALISATION CONSTATÉES :"
        for error in errors:
            print "    - %s" % error
        sys.exit(1)
        
    print "[+] Variables initialisées et validées avec succès !"
    return config
