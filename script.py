import os
import shutil
import re
import time

# Variables qui peuvent être changées

manual = "modifier_manuellement" # nom du dossier où mettre les fichiers à traiter manuellement.
prefer_date_in_name = True # True : Priorité aux dates dans le nom / False : priorité à la date du fichier
min_doc_number_len = 4 # Longueur minimum pour valider un nombre comme un numéro de facture (avec beaucoup d'autres conditions).
verify_before_rename = False # Si sur true, demandera confirmation avant de renommer chaque fichier.

# fonctions 

def clearspaces(s):
    temp = ""
    for i, c in enumerate(s):
        next_is_space = i + 1 < len(s) and s[i + 1] == "_"
        if not (c == "_" and next_is_space):
            temp = temp + c
    return temp.replace("_", " ").strip().replace(" ", "_")

def list_files(path):
    files_list = []
    for e in os.scandir(path):
        if e.is_file():
            files_list.append(e.name)
    return files_list

def has_numbers(inputString):
    return any(char.isdigit() for char in inputString)

def has_letters(s):
    s = s.replace(".pdf", "")
    alphabet = "abcdefghijklmnopqrstuvwxyz'éàèûôîâ"
    for stringchar in s.lower():
        for c in alphabet:
            if stringchar == c:
                return True
    return False

def get_fournisseur(file):
    fournisseur = ""
    substrings_to_delete = ["facture", "fact", "_fa", "_et_", "opera", "opéra", "national", "delyon", "de_lyon", "ope", "op_lyon" "cb", "ttc", "iban", "rib", "invoice", "location", "document", "annulée", "annulee", "avoir", ".pdf"]
    file = file.replace("-", "_")
    file = file.replace(" ", "_")
    file = file.replace(".", "_")
    for e in substrings_to_delete:
        file = re.sub(e, "", file, flags=re.IGNORECASE)
    for i, c in enumerate(file): # Méthode mots en majuscules
        prev_upper = (i - 1 >= 0) and (file[i - 1].isupper())
        next_upper = (i + 1 < len(file)) and file[i + 1].isupper()
        last_is_upper = len(fournisseur) > 0 and fournisseur[-1].isupper()
        if (c.isupper() and (prev_upper or next_upper)) or (c == "_" and last_is_upper):
            fournisseur += c
    if fournisseur == "": # Méthode all words
        for i, c in enumerate(file):
            prev_letter = (i - 1 >= 0) and has_letters(file[i - 1])
            next_letter = (i + 1 < len(file)) and has_letters(file[i + 1])
            if has_letters(c) and (prev_letter or next_letter):
                fournisseur += c
            else:
                fournisseur += "_"
    fournisseur = clearspaces(fournisseur)
    if fournisseur == "":
        return "FOURNISSEUR_INCONNU"
    return fournisseur.upper()

def get_type(file):
    if "fact" in file.lower() or "invoice" in file.lower():
        if "annul" in file.lower():
            return "FACTURE_ANNULEE"
        return "FACTURE"
    if "avoir" in file.lower():
        return "AVOIR"
    if "devis" in file.lower():
        return "DEVIS"
    if "rib" in file.lower():
        return "RIB"
    if "iban" in file.lower():
        return "IBAN"
    file = file.strip().replace(" ", "_").replace("-", "_").replace(".", "_")
    factureRegex = re.compile(r'(F[ACT_]{0,4}[\d_]{5,20})')
    pattern = factureRegex.search(file.upper())
    if pattern:
        print("pattern found : " + pattern.group()) 
        return "FACTURE"
    return "TYPE_INCONNU"

def get_number(file):
    chiffres = ""
    foundpattern = ""
    result = ""
    edited_file = file.replace("-", "_").replace(" ", "_")
    serialRegex = re.compile(r'(F[ACT_]{0,4}[\d_]{5,20})')
    pattern = serialRegex.search(edited_file.upper())
    if pattern:
        foundpattern = clearspaces(pattern.group())
    for c in edited_file:
        if c.isnumeric() or (c == "_" and chiffres != ""):
            chiffres += c
    chiffres = clearspaces(chiffres)
    if len(chiffres.replace("_", "")) > len(foundpattern) and not "€" in edited_file:
        result = chiffres
    else:
        result = foundpattern
    if len(result) >= min_doc_number_len:
        return "N°" + result.upper()
    return "NUMERO_INCONNU"

def get_date(file):
    year = "0000"
    month = "00"
    day = "00"
    dateRegex1 = re.compile(r'\b(202[456][/-_]?\d{2}[/-_]?\d{2})\b')
    pattern = dateRegex1.search(file)
    if pattern:
        foundpattern = pattern.group()[:8]
        year = foundpattern[0:4]
        month = foundpattern[4:6]
        day = foundpattern[6:8]
    dateRegex2 = re.compile(r'\b(\d{2}[/-_]?\d{2}[/-_]202[456])\b')
    pattern = dateRegex2.search(file)
    if pattern:
        foundpattern = pattern.group()[:8]
        year = foundpattern[4:8]
        month = foundpattern[2:4]
        day = foundpattern[0:2]
    if year != "0000" and month != "00" and day != "00" and prefer_date_in_name:
        return "_".join([year, month, day])
    file_path = os.path.join(path, file)
    ti_m = os.path.getmtime(file_path)
    m_ti = time.ctime(ti_m)
    t_obj = time.strptime(m_ti)
    T_stamp = time.strftime("%Y%m%d", t_obj)
    year = T_stamp[0:4]
    month = T_stamp[4:6]
    day = T_stamp[6:8]
    return "_".join([year, month, day])

# Intro
print("Entrez le chemin du dossier contenant les factures à trier (attention à ne pas se tromper).")
path = input("Chemin : ")
if path == "" or not os.path.exists(path):
    print("Erreur : Chemin spécifié erroné.")
    print("Fin de l'opération.")
    exit()
files_list = list_files(path)
print("Le dossier pointé contient " + str(len(files_list)) + " fichiers.")

# Creation de backup
ask = input("Créer une backup des fichiers ? (recommandé) (Y/n): ")
if ask == "" or ask.lower == "y":
    print("Creation d'une backup")
    newpath = os.path.join(path, "backup")
    if not os.path.exists(newpath):
        os.makedirs(newpath)
    for file in files_list:
        print("Copying file " + file)
        shutil.copy2(os.path.join(path, file), os.path.join(newpath, file))
    print("Backup terminée.")

# Nettoyage des fichiers
print("Identification et déplacement des fichiers non traitables dans le dossier '" + manual + "'...")
manualpath = os.path.join(path, manual)
if not os.path.exists(manualpath):
    os.makedirs(manualpath)
for file in files_list:
    if not ".pdf" in file.lower() or not has_numbers(file) or not has_letters(file):
        shutil.move(os.path.join(path, file), os.path.join(path, manual, file), copy_function = shutil.copy2)
        print("Moving " + file)
print("Fichiers déplacés dans " + os.path.join(path, manual))
files_list = list_files(path)
print(str(len(files_list)) + " fichiers vont être traités automatiquement.")
ask = input("Commencer ? (Y/n) ")
if ask.lower() == "n":
    print("L'opération a été annulée.")
    exit()

# Process
for file in files_list:
    new_file_name = "-".join((get_fournisseur(file), get_type(file), get_number(file), get_date(file))) # le formattage se fait ici. L'ordre peut être changé.
    new_file_name = clearspaces(new_file_name) + ".pdf"
    print("File : " + file)
    print("Renamed : " + new_file_name + '\n')
    validate = ""
    if verify_before_rename:
        validate = input("Valider les modifications ? (Y/n)")
    if validate == "" or validate.lower() == "y":
        os.rename(os.path.join(path, file), os.path.join(path, new_file_name))
        print("Modifications appliquée.")
    else:
        print("Modifications ignorées.")

print("Opération terminée.")
