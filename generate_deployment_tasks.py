# -*- coding: utf-8 -*-
# ==============================================================================
# SCRIPT PRINCIPAL (Jython) : GENERATEUR DE TÂCHES DEPUIS GITLAB (Multi-moteur)
# À coller dans votre tâche de Script Jython unique sur Digital.ai Release
# ==============================================================================
import sys
import urllib2
import json
import base64

print "=== DEBUT DU GENERATEUR DYNAMIQUE DE TÂCHES ==="

# 1. Lecture des variables globales, de dossier et de démarrage
main_dict = sys.modules['__main__'].__dict__

gitlab_url = main_dict.get('GITLAB_URL')
gitlab_token = main_dict.get('GITLAB_TOKEN')
gitlab_project_id = main_dict.get('GITLAB_PROJECT_ID') # ex: "devops/deploy-orchestrator"
gitlab_branch = main_dict.get('GITLAB_BRANCH', 'main')
target_env = main_dict.get("DEPLOY_ENVIRONMENT")       # saisi par l'user (ex: staging, production)

# Variable contenant la configuration partagée du serveur ArgoCD (Shared Configuration dans Digital.ai)
argocd_server = main_dict.get("ARGOCD_SERVER")         # ex: "Infrastructure/ArgoCD-Server" ou ${folder.ArgoCD-Server}

print "GitLab Server  : %s" % gitlab_url
print "Projet GitLab  : %s" % gitlab_project_id
print "Environnement  : %s" % target_env
print "Serveur ArgoCD : %s" % argocd_server

# Validation des variables indispensables pour GitLab
if not gitlab_url or not gitlab_token or not gitlab_project_id or not target_env:
    print "ERREUR : Les variables de connexion GitLab et l'environnement cible (DEPLOY_ENVIRONMENT) doivent être configurés."
    sys.exit(1)

# Encodage du projet pour l'API GitLab
project_encoded = urllib2.quote(str(gitlab_project_id).strip())
gitlab_api_base = "%s/api/v4/projects/%s/repository/files" % (gitlab_url.rstrip('/'), project_encoded)

# 2. Fonction utilitaire de téléchargement depuis GitLab
def download_gitlab_file(file_path):
    file_path_encoded = urllib2.quote(file_path.strip())
    url = "%s/%s?ref=%s" % (gitlab_api_base, file_path_encoded, gitlab_branch)
    try:
        req = urllib2.Request(url)
        req.add_header("PRIVATE-TOKEN", gitlab_token)
        req.add_header("Accept", "application/json")
        response = urllib2.urlopen(req, timeout=15)
        file_info = json.loads(response.read())
        content_b64 = file_info.get("content")
        return base64.b64decode(content_b64)
    except urllib2.HTTPError as e:
        print "ERREUR HTTP sur '%s' : Code %s" % (file_path, e.code)
        print e.read()
        sys.exit(1)
    except Exception as e:
        print "ERREUR lors du téléchargement de '%s' : %s" % (file_path, str(e))
        sys.exit(1)

# 3. Parseur YAML léger et robuste (pour s'affranchir de PyYAML en Jython)
def parse_simple_yaml(yaml_str):
    result = []
    current_item = None
    for line in yaml_str.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        # Début d'un nouvel item dans la liste YAML
        if line.startswith('-'):
            if current_item is not None:
                result.append(current_item)
            current_item = {}
            line = line[1:].strip()
        if ':' in line:
            parts = line.split(':', 1)
            key = parts[0].strip()
            val = parts[1].strip()
            # Nettoyage des guillemets optionnels
            if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                val = val[1:-1]
            if current_item is not None:
                current_item[key] = val
    if current_item is not None:
        result.append(current_item)
    return result

# 4. Téléchargement et traitement du fichier d'inventaire components.yaml
print "[*] Récupération de components.yaml depuis GitLab..."
components_content = download_gitlab_file("components.yaml")
components_list = parse_simple_yaml(components_content)

print "[+] Inventaire chargé (%s composants identifiés au total)." % len(components_list)

# 5. Filtrage des composants selon l'environnement cible
matched_components = []
for comp in components_list:
    envs_str = comp.get("environments", "")
    envs_list = [e.strip().lower() for e in envs_str.split(",") if e.strip()]
    if target_env.lower() in envs_list:
        matched_components.append(comp)

print "[+] %s composant(s) actif(s) pour l'environnement '%s'" % (len(matched_components), target_env.upper())

if not matched_components:
    print "ATTENTION : Aucun composant à déployer pour cet environnement. Fin du script."
    sys.exit(0)

# 6. Création de la Phase de déploiement dynamique
phase_name = u"Déploiement Continu - [%s]" % target_env.upper()
new_phase_obj = phaseApi.newPhase(phase_name)
new_phase = phaseApi.addPhase(release.id, new_phase_obj)
print "[+] Phase de déploiement créée : %s (ID: %s)" % (phase_name, new_phase.id)

# 7. Génération des tâches correspondantes
for comp in matched_components:
    name = comp.get("name")
    comp_type = comp.get("type", "custom_api")
    
    print " [*] Génération de la tâche pour %s (%s)..." % (name, comp_type.upper())
    
    # --- CAS 1 : Déploiement via ArgoCD (Tasks intégrées et prédéfinies) ---
    # Ici, pas besoin d'écrire ou de charger de script REST API complexe en Python.
    # Nous instancions directement les tâches natives fournies par le plugin officiel d'ArgoCD.
    if comp_type == "argocd":
        if not argocd_server:
            print "ERREUR : La variable ARGOCD_SERVER (Shared Configuration) est manquante pour le déploiement ArgoCD de %s." % name
            sys.exit(1)
            
        # A. Tâche native : argocd.SyncApplication
        task_sync = taskApi.newTask("argocd.SyncApplication")
        task_sync.title = u"ArgoCD Sync - %s" % name
        task_sync.description = u"Tâche native de synchronisation ArgoCD générée automatiquement."
        
        # Configuration des propriétés natives du plugin ArgoCD
        task_sync.setProperty("server", argocd_server)
        task_sync.setProperty("applicationName", comp.get("argocd_app", name))
        task_sync.setProperty("prune", True)
        
        taskApi.addTask(new_phase.id, task_sync)
        print "     [✓] Tâche native 'argocd.SyncApplication' générée."
        
        # B. Tâche native : argocd.WaitForStatus
        task_wait = taskApi.newTask("argocd.WaitForStatus")
        task_wait.title = u"ArgoCD Wait - %s" % name
        task_wait.description = u"Tâche native d'attente de santé Kubernetes générée automatiquement."
        
        task_wait.setProperty("server", argocd_server)
        task_wait.setProperty("applicationName", comp.get("argocd_app", name))
        task_wait.setProperty("expectedSyncStatus", "Synced")
        task_wait.setProperty("expectedHealthStatus", "Healthy")
        
        taskApi.addTask(new_phase.id, task_wait)
        print "     [✓] Tâche native 'argocd.WaitForStatus' générée."
        
    # --- CAS 2 : Déploiement via API Custom (Sourcing du script Python sur GitLab) ---
    # Dans ce cas, nous téléchargeons le script Python depuis GitLab et l'injectons dans une ScriptTask.
    elif comp_type == "custom_api":
        script_file_path = comp.get("script_file")
        if not script_file_path:
            print "ERREUR : Propriété 'script_file' manquante dans components.yaml pour le composant %s." % name
            sys.exit(1)
            
        # Création de la tâche de script automatisée
        task_script = taskApi.newTask("xlrelease.ScriptTask")
        task_script.title = u"Déployer %s (API Custom)" % name
        task_script.description = u"Tâche de script Python injectée automatiquement depuis GitLab."
        
        # Téléchargement du script brut depuis GitLab
        raw_code = download_gitlab_file(script_file_path)
        
        # Remplacement dynamique des placeholders
        injected_code = raw_code.replace("{{APP_NAME}}", name)
        injected_code = injected_code.replace("{{DEPLOY_URL}}", comp.get("deploy_url", ""))
        injected_code = injected_code.replace("{{TARGET_ENV}}", target_env)
        
        # Injection du code d'exécution
        task_script.script = injected_code
        
        taskApi.addTask(new_phase.id, task_script)
        print "     [✓] Tâche Script 'Déployer %s' générée (Script sourcé depuis GitLab : %s)." % (name, script_file_path)
        
    else:
        print "ERREUR : Type de composant inconnu '%s' pour %s" % (comp_type, name)
        sys.exit(1)

print "\n[+] SUCCÈS : Génération dynamique terminée !"
print "=== FIN DU GENERATEUR DYNAMIQUE ==="
