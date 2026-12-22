# Cote BVMAC pour Bourse Invest LAB

Ce dépôt tient à jour le fichier `marche.json`, lu par l'application Bourse Invest LAB.

- `maj_cote.py` lit le bulletin officiel de la cote publié par la BVMAC (bvm-ac.org) et met à jour les cours, l'indice BVMAC All Share, la capitalisation et les derniers avis.
- `.github/workflows/cote.yml` le lance automatiquement chaque jour ouvré, après la séance.
- Lancement manuel : onglet Actions, « Cote BVMAC », bouton « Run workflow ».
