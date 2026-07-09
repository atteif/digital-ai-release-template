#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import re
import requests  # Utile si l'utilisateur souhaite pousser directement via API

def compile_template(input_yaml_path, output_yaml_path):
    """
    Parcourt le fichier YAML de base et remplace les directives '!source <chemin_script>'
    par le contenu réel du script Python avec l'indentation appropriée.
    """
    print(f"[*] Compilation du template '{input_yaml_path}'...")
    
    if not os.path.exists(input_yaml_path):
        print(f"[!] Erreur : Le fichier d'entrée '{input_yaml_path}' n'existe pas.")
        sys.exit(1)
        
    compiled_lines = []
    
    with open(input_yaml_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    for line_num, line in enumerate(lines, 1):
        # Recherche du motif '!source <chemin>'
        match = re.search(r'(\s+)(script|description|value):\s+!source\s+(.+)', line)
        if match:
            indentation = match.group(1)
            property_name = match.group(2)
            script_relative_path = match.group(3).strip()
            
            print(f"    -> Inclusion du fichier '{script_relative_path}' pour la propriété '{property_name}'")
            
            # Vérification de l'existence du script à inclure
            if not os.path.exists(script_relative_path):
                print(f"[!] Erreur : Le script '{script_relative_path}' à la ligne {line_num} n'a pas été trouvé.")
                sys.exit(1)
                
            # Lecture du contenu du script
            with open(script_relative_path, 'r', encoding='utf-8') as sf:
                script_content = sf.read()
                
            # Écriture de la propriété au format multi-ligne YAML
            # En YAML, '|- ' signifie une chaîne de caractères multi-ligne sans retour à la ligne final superflu
            compiled_lines.append(f"{indentation}{property_name}: |-\n")
            
            # Ajout du contenu du script avec une indentation supplémentaire
            extra_indent = indentation + "  "
            for s_line in script_content.splitlines():
                if s_line.strip() == "":
                    compiled_lines.append("\n") # Conserver les lignes vides pour la lisibilité
                else:
                    compiled_lines.append(f"{extra_indent}{s_line}\n")
        else:
            compiled_lines.append(line)
            
    # Écriture du fichier compilé
    with open(output_yaml_path, 'w', encoding='utf-8') as f:
        f.writelines(compiled_lines)
        
    print(f"[+] Compilation réussie ! Fichier autonome généré : '{output_yaml_path}'")
    return output_yaml_path


def apply_to_digital_ai(compiled_yaml_path, server_url, username, password):
    """
    Envoie le template compilé à l'API de Digital.ai Release pour l'appliquer.
    Digital.ai Release propose l'API DevOps-as-Code pour appliquer les configurations YAML.
    """
    print(f"[*] Application du template sur le serveur {server_url}...")
    
    endpoint = f"{server_url.rstrip('/')}/api/v1/spec"
    
    if not os.path.exists(compiled_yaml_path):
        print(f"[!] Erreur : Le fichier compilé '{compiled_yaml_path}' n'existe pas.")
        sys.exit(1)
        
    with open(compiled_yaml_path, 'r', encoding='utf-8') as f:
        yaml_content = f.read()
        
    headers = {
        "Content-Type": "application/yaml",
        "Accept": "application/json"
    }
    
    try:
        # Envoi de la requête HTTP POST avec l'authentification Basic
        response = requests.post(
            endpoint, 
            data=yaml_content, 
            headers=headers, 
            auth=(username, password),
            verify=False # À adapter selon la configuration SSL de votre serveur
        )
        
        print(f"[*] Statut HTTP retourné : {response.status_code}")
        
        if response.status_code in [200, 201]:
            print("[+] SUCCÈS : Le template a été appliqué avec succès sur le serveur !")
            print("Détails de la réponse :")
            print(response.text)
        else:
            print(f"[!] ÉCHEC : Le serveur a retourné une erreur {response.status_code}.")
            print("Détails de l'erreur :")
            print(response.text)
            
    except requests.exceptions.RequestException as e:
        print(f"[!] Erreur réseau lors de la connexion à Digital.ai Release : {e}")


if __name__ == "__main__":
    # Définition des chemins par défaut
    INPUT_YAML = "xl-release-template.yaml"
    OUTPUT_YAML = "xl-release-template-compiled.yaml"
    
    # 1. Compilation locale
    compile_template(INPUT_YAML, OUTPUT_YAML)
    
    # 2. Option d'application automatique si les variables d'environnement sont fournies
    # Ces variables peuvent être définies dans votre environnement local ou GitLab CI/CD (Variables de CI)
    XLR_URL = os.environ.get("XLR_URL")
    XLR_USER = os.environ.get("XLR_USERNAME")
    XLR_PASS = os.environ.get("XLR_PASSWORD")
    
    if XLR_URL and XLR_USER and XLR_PASS:
        print("\n[i] Variables d'accès Digital.ai détectées. Lancement du déploiement automatique...")
        apply_to_digital_ai(OUTPUT_YAML, XLR_URL, XLR_USER, XLR_PASS)
    else:
        print("\n[i] Informations d'accès à Digital.ai manquantes dans l'environnement (XLR_URL, XLR_USERNAME, XLR_PASSWORD).")
        print("    -> Le fichier compilé est prêt. Vous pouvez l'appliquer manuellement avec le script ou via la commande suivante :")
        print(f"    xl apply -f {OUTPUT_YAML}")
