# -*- coding: utf-8 -*-
# ==============================================================================
# BOOTSTRAPPER DIGITAL.AI RELEASE (JYTHON)
# À coller directement dans votre tâche de type Script (Jython)
# ==============================================================================
import os
import sys
import tempfile
import urllib2
import json
import base64

print "=== DEBUT DU BOOTSTRAPPER GITLAB ==="

# 1. Résolution des variables d'environnement GitLab (Héritées du dossier ou définies au démarrage)
main_dict = sys.modules['__main__'].__dict__

gitlab_url = main_dict.get('GITLAB_URL')
gitlab_token = main_dict.get('GITLAB_TOKEN')
gitlab_project_id = main_dict.get('GITLAB_PROJECT_ID') # ex: "mon-groupe/mon-depot" ou ID numérique
gitlab_branch = main_dict.get('GITLAB_BRANCH', 'main')

print "GitLab Server : %s" % gitlab_url
print "Projet GitLab : %s" % gitlab_project_id
print "Branche Git   : %s" % gitlab_branch

# Validation critique avant de continuer
if not gitlab_url or not gitlab_token or not gitlab_project_id:
    print "ERREUR CRITIQUE : Les variables de connexion GitLab ne sont pas définies !"
    print "Veuillez vérifier les variables du dossier parent : GITLAB_URL, GITLAB_TOKEN, GITLAB_PROJECT_ID."
    sys.exit(1)

# Établir la base de l'API GitLab
# Encodage de l'identifiant du projet pour l'API GitLab (ex: "groupe/projet" devient "groupe%2Fprojet")
project_encoded = urllib2.quote(str(gitlab_project_id).strip())
gitlab_api_base = "%s/api/v4/projects/%s/repository/files" % (gitlab_url.rstrip('/'), project_encoded)

# 2. Fonction de téléchargement des fichiers bruts depuis GitLab
def download_gitlab_file(file_path):
    # GitLab API attend le chemin du fichier encodé pour l'URL
    file_path_encoded = urllib2.quote(file_path.strip())
    url = "%s/%s?ref=%s" % (gitlab_api_base, file_path_encoded, gitlab_branch)
    
    try:
        req = urllib2.Request(url)
        req.add_header("PRIVATE-TOKEN", gitlab_token)
        req.add_header("Accept", "application/json")
        
        response = urllib2.urlopen(req, timeout=15)
        file_info = json.loads(response.read())
        
        # Le contenu retourné par l'API GitLab est encodé en Base64
        content_b64 = file_info.get("content")
        if not content_b64:
            print "ERREUR : Contenu vide pour le fichier %s" % file_path
            sys.exit(1)
            
        return base64.b64decode(content_b64)
    except urllib2.HTTPError as e:
        print "ERREUR HTTP lors du téléchargement de '%s' (Code : %s)" % (file_path, e.code)
        print e.read()
        sys.exit(1)
    except Exception as e:
        print "ERREUR inattendue sur '%s' : %s" % (file_path, str(e))
        sys.exit(1)

# 3. Création du dossier d'exécution temporaire et montage dans le sys.path
temp_dir = tempfile.mkdtemp()
sys.path.insert(0, temp_dir)
print "[+] Dossier d'exécution virtuel créé : %s" % temp_dir

def mount_script(filename):
    print " -> Téléchargement et montage de : %s" % filename
    content = download_gitlab_file(filename)
    dest_path = os.path.join(temp_dir, filename)
    with open(dest_path, 'wb') as f:
        f.write(content)

# Téléchargement et montage des modules
mount_script("common.py")
mount_script("init.py")
mount_script("deploy_argocd.py")
mount_script("main.py")

print "[+] Tous les scripts ont été rapatriés avec succès depuis GitLab."
print "=============================================================================="
print "[*] Passage du relais à l'orchestrateur principal (main.py)..."
print "=============================================================================="

# 4. Import et exécution dynamique de l'orchestrateur
try:
    import main
    main.run()
except SystemExit as e:
    # On capture la sortie sys.exit du script pour la remonter proprement à Digital.ai
    sys.exit(e.code)
except Exception as e:
    import traceback
    print "ERREUR FATALE LORS DE L'EXECUTION DE MAIN :"
    traceback.print_exc()
    sys.exit(1)
finally:
    # Nettoyage optionnel du sys.path pour éviter les effets de bord sur les exécutions suivantes
    if temp_dir in sys.path:
        sys.path.remove(temp_dir)
