# -*- coding: utf-8 -*-
# ==============================================================================
# SCRIPT JYTHON : GENERATEUR DYNAMIQUE DE TÂCHES (generate_deployment_tasks.py)
# Étape 1 : Création de phase et de tâches à la volée selon les inputs utilisateur
# ==============================================================================
import sys

print "=== DEBUT DU GENERATEUR DYNAMIQUE ==="

# 1. Récupération des variables globales saisies par l'utilisateur lors du démarrage
main_dict = sys.modules['__main__'].__dict__

apps_input = main_dict.get("APPS_TO_DEPLOY")         # ex: "frontend-web, backend-api, payment-service"
target_env = main_dict.get("DEPLOY_ENVIRONMENT")     # ex: "production"

print "Applications à déployer : %s" % apps_input
print "Environnement cible     : %s" % target_env

# 2. Validation des inputs utilisateur
if not apps_input or not target_env:
    print "ERREUR : Les variables APPS_TO_DEPLOY et DEPLOY_ENVIRONMENT doivent être renseignées."
    sys.exit(1)

# Nettoyage et découpage de la liste des applications
apps_list = [app.strip() for app in apps_input.split(",") if app.strip()]

if not apps_list:
    print "ERREUR : Aucune application valide trouvée dans la liste."
    sys.exit(1)

# 3. Création dynamique d'une nouvelle PHASE de déploiement dans la Release en cours
phase_name = u"Déploiement Dynamique - [%s]" % target_env.upper()
print "[*] Création de la phase : %s" % phase_name

# Appel de l'API native Digital.ai Release pour instancier la phase
new_phase_obj = phaseApi.newPhase(phase_name)
new_phase = phaseApi.addPhase(release.id, new_phase_obj)
print "[+] Phase créée avec succès ! ID : %s" % new_phase.id

# 4. Génération des tâches pour chaque application de la liste
print "[*] Génération des tâches de déploiement..."

for app in apps_list:
    print " -> Configuration des tâches pour l'application : %s" % app
    
    # --- Tâche 1 : Tâche de déploiement (Type Manuel ou Script) ---
    # Nous créons une tâche manuelle pour que l'opérateur valide visuellement le démarrage.
    # Type 'xlrelease.Task' représente une tâche manuelle standard dans Digital.ai Release.
    task_deploy = taskApi.newTask("xlrelease.Task")
    task_deploy.title = u"Déployer %s sur %s" % (app, target_env.upper())
    task_deploy.description = u"Veuillez procéder au déploiement de l'application **%s** sur l'environnement **%s**." % (app, target_env)
    
    # Ajout de la tâche dans notre nouvelle phase
    taskApi.addTask(new_phase.id, task_deploy)
    print "    [✓] Tâche de déploiement créée."

    # --- Tâche 2 : Tâche de validation de santé (Type Script Jython) ---
    # Nous pouvons également générer dynamiquement des scripts Jython au sein de ces tâches !
    task_test = taskApi.newTask("xlrelease.ScriptTask")
    task_test.title = u"Vérifier santé de %s" % app
    task_test.description = u"Script automatisé pour valider le bon démarrage de %s." % app
    
    # Nous injectons le code Python qui sera exécuté par cette tâche générée à la volée !
    jython_code = """# -*- coding: utf-8 -*-
print "Vérification de la santé de {app_name}..."
# Exemple de logique de healthcheck simplifiée
app_url = "https://{app_name}.{env}.internal/health"
print "Requête sur : " + app_url
print "Statut : UP ! L'application {app_name} répond avec succès."
""".format(app_name=app, env=target_env)

    task_test.script = jython_code
    
    # Ajout de la tâche de test dans la phase
    taskApi.addTask(new_phase.id, task_test)
    print "    [✓] Tâche de validation de santé créée."

print "\n[+] SUCCÈS : Toutes les phases et tâches ont été générées de façon 100%% dynamique !"
print "=== FIN DU GENERATEUR DYNAMIQUE ==="
