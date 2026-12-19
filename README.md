# Detection d'attaques sur une passerelle IoT

Projet de classification supervisée du trafic réseau avec le jeu **RT-IoT2022**. Le notebook compare un arbre de décision, Random Forest et une régression logistique afin de distinguer le trafic normal du trafic malveillant.

## Equipe

- Ben Abderrazak Mohamed Rached
- Hasnaoui Yasmine
- Smaili  Ahmed
- Zammouri Mohamed Chrif 

Cours IA & Machine Learning - LCE3_IoT3, 2026-2027.

## Objectif

Classifier chaque flux réseau dans l'une des deux classes suivantes :

| Classe | Valeur | Description |
|---|---:|---|
| Normal | `0` | MQTT, ThingSpeak et trafic Wipro bulb |
| Attaque | `1` | DoS/DDoS, ARP poisoning, brute force SSH et scans Nmap |

La classe positive est `Attaque`. Le modèle doit donc limiter les attaques manquées tout en maintenant un faible taux de fausses alertes.

## Jeu de donnees

- Jeu : **RT-IoT2022**, UCI Machine Learning Repository, identifiant `942`
- Source UCI : https://archive.ics.uci.edu/dataset/942/rt-iot2022
- Copie CSV utilisée : https://huggingface.co/datasets/michaelmallari/rt-iot2022/resolve/main/rt-iot2022.csv
- Fichier local : `data/dataset.csv`
- Dimensions du fichier original : `123117` lignes et `85` colonnes

Le notebook télécharge automatiquement le CSV dans `data/dataset.csv` si le fichier est absent. Le téléchargement s'effectue une seule fois.

Pour télécharger le jeu de données manuellement depuis Windows PowerShell :

```powershell
New-Item -ItemType Directory -Force -Path "data" | Out-Null
Invoke-WebRequest `
  -Uri "https://huggingface.co/datasets/michaelmallari/rt-iot2022/resolve/main/rt-iot2022.csv" `
  -OutFile "data/dataset.csv"
```

Vérifier que le fichier existe avant d’exécuter le notebook :

```powershell
Test-Path "data/dataset.csv"
```

La commande doit retourner `True`.

Une ligne représente un flux réseau. Les variables utilisées comme caractéristiques sont :

- `flow_duration`
- `fwd_pkts_tot`
- `bwd_pkts_tot`
- `flow_pkts_per_sec`
- `flow_pkts_payload.tot`
- `flow_SYN_flag_count`
- `flow_ACK_flag_count`
- `flow_iat.avg`

Le type d'attaque, le port et les autres colonnes ne sont pas utilisés comme entrée du modèle.

## Structure du projet

```text
IoT-Attack-Detection/
|-- data/
|   |-- dataset.csv
|   `-- processed/
|       |-- train_full.csv
|       |-- train_balanced.csv
|       `-- test.csv
|-- notebooks/
|   |-- Notebook_V2.ipynb
|   |-- models/
|   |   |-- best_model.joblib
|   |   `-- best_model.json
|   `-- figures/
|-- scripts/
|   `-- notebook_utils.py
|-- requirements.txt
`-- README.md
```

Les sorties générées par le notebook sont placées dans `notebooks/figures/` :

- courbes de classes et distributions ;
- nettoyage et équilibrage ;
- matrices de confusion ;
- courbes ROC et précision-rappel ;
- erreurs par type d'attaque ;
- importance par permutation ;
- comparaison des modèles.

Le meilleur modèle est enregistré dans `notebooks/models/best_model.joblib` avec ses métadonnées dans `notebooks/models/best_model.json`.

## Prerequis

- Windows
- Python `3.15.2` recommandé
- Jupyter Notebook ou VS Code avec l'extension Jupyter
- 4 à 8 GB de mémoire recommandés

Les versions principales utilisées pour la reproduction sont :

- NumPy `2.5.5`
- pandas `3.1.2`
- scikit-learn `1.10.0`
- SciPy `1.18.1`
- joblib `1.6.0`
- IPython `9.19.1`
- ipykernel `7.4.0`

## Installation sur Windows

Depuis le dossier du projet :

```powershell
py -3.15 -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m ipykernel install --user --name iot-attack-detection --display-name "Python (IoT Attack Detection)"
```

Si PowerShell bloque l'activation :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& .\.venv\Scripts\Activate.ps1
```

Pour arrêter l'environnement :

```powershell
deactivate
```

## Exécution du notebook

1. Ouvrir `notebooks/Notebook_V2.ipynb` avec Jupyter ou VS Code.
2. Sélectionner le noyau `Python (IoT Attack Detection)`.
3. Choisir **Restart Kernel and Run All**.
4. Attendre la génération des tableaux, graphiques et fichiers de sortie.

Le fichier `data/dataset.csv` peut être supprimé pour tester automatiquement le téléchargement.

## Protocole d'evaluation

- Suppression des valeurs infinies et incomplètes ;
- suppression des lignes dupliquées ;
- création de la cible binaire à partir de `Attack_type` ;
- séparation des données en ensemble d'apprentissage et ensemble de test ;
- sous-échantillonnage uniquement sur l'ensemble d'apprentissage ;
- séparation des lignes afin d'éviter les doublons entre apprentissage et test ;
- validation croisée stratifiée à cinq plis ;
- réglage des hyperparamètres avec `balanced_accuracy` ;
- évaluation finale sur l'ensemble de test conservé.

Les modèles comparés sont :

- arbre de décision ;
- Random Forest ;
- régression logistique.

## Metriques

La classe positive est l'attaque. Les principaux indicateurs sont :

- exactitude ;
- exactitude équilibrée ;
- précision attaque ;
- rappel attaque ;
- F1 attaque ;
- précision, rappel et F1 pour la classe normale ;
- F1 macro ;
- ROC-AUC ;
- moyenne de précision.

Les échantillons mal classés, les erreurs par type de trafic et l'importance par permutation sont également analysés.

## Resultats observes sur le jeu teste

Dans la version enregistrée du notebook :

- Random Forest atteint une exactitude équilibrée de `97,14 %` sur le test ;
- le rappel des attaques atteint `98,33 %` ;
- le rappel du trafic normal atteint `95,95 %` ;
- le modèle manque `20` attaques sur `1196` flux d'attaque ;
- il produit `96` fausses alertes sur `2368` flux normaux ;
- Random Forest atteint un ROC-AUC de `0,996`.

Ces valeurs dépendent du découpage, du tirage aléatoire et des hyperparamètres retenus. Relancer le notebook avec `SEED = 42` permet de reprendre le même protocole.

## Limites

- Les attaques sont simulées dans un banc d'essai, pas observées sur un réseau de production.
- Le modèle ne remplace pas un système de sécurité complet.
- Les variables proviennent d'un jeu historique et peuvent ne pas représenter tous les équipements IoT actuels.
- Les performances peuvent varier avec de nouvelles attaques ou des distributions de trafic différentes.
- Le classement doit être considéré comme une aide à la décision, pas comme une preuve certaine d'intrusion.

## Reproducibilite

- `SEED = 42`
- validation croisée à cinq plis ;
- sous-échantillonnage reproductible ;
- format CSV local conservé dans `data/dataset.csv`.
