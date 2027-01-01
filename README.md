# scan_requirements

Script Python autonome (0 dépendance externe) qui parcourt les fichiers `.py` d'un projet, détecte les librairies externes importées via `ast` et met à jour `requirements.txt` sans écraser les versions existantes.

## Utilisation

Analyser le dossier courant :
```bash
python scan_requirements.py
python scan_requirements.py "C:\cheminers\mon_projet"
