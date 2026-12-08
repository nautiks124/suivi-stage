# Collecte automatique des stages depuis les sites carrières

Résultat : toutes les 2 h, GitHub lance `collecte.py`. Le script ouvre la page carrières de chaque entreprise de ta liste, garde les offres de stage, supprime les liens morts et publie `offers.json`. Ton application (`docs/index.html`) lit ce fichier et ajoute les nouvelles offres dans l’onglet Offres. Ton suivi reste enregistré dans ton navigateur.

Durée : environ 30 minutes, plus le temps de remplir ta liste. Tout est gratuit, sans clé ni inscription autre que GitHub.

## Contenu du dossier

```
collecte.py                      le script de collecte
companies.csv                    tes entreprises (175 déjà listées, adresses à remplir)
.github/workflows/collecte.yml   le lancement toutes les 2 h
docs/index.html                  l’application de suivi
```

## Étape 1. Créer le dépôt GitHub

1. Crée un compte sur github.com si besoin.
2. Clique sur **New repository**, nom `suivi-stage`, visibilité **Public** (nécessaire pour GitHub Pages gratuit), puis **Create repository**.
3. Clique sur **uploading an existing file**, puis glisse tout le contenu du dossier, **y compris le dossier `.github`** (il est caché sur certains systèmes : active l’affichage des fichiers cachés). Valide avec **Commit changes**.

## Étape 2. Activer GitHub Pages

**Settings, Pages**, source **Deploy from a branch**, branche `main`, dossier `/docs`, puis **Save**. Après quelques minutes, ton application est en ligne à l’adresse :

`https://TON-PSEUDO.github.io/suivi-stage/`

Elle ne contient aucune donnée personnelle : ton suivi reste dans ton navigateur.

## Étape 3. Remplir `companies.csv`

C’est la seule étape de travail. Le fichier a 4 colonnes : `nom,activite,taille,url_carrieres`. Les trois premières sont déjà remplies pour 175 entreprises. Il te reste à coller l’adresse de la page carrières, entreprise par entreprise.

Pour chaque entreprise qui t’intéresse :

1. Ouvre son site carrières.
2. Cherche « stage » et filtre sur la France si le site le permet.
3. Copie l’adresse de la **page de résultats** dans la barre du navigateur.
4. Colle-la dans la colonne `url_carrieres` de sa ligne.

Une entreprise sans adresse est simplement ignorée : commence par les 20 ou 30 qui te plaisent le plus, et complète au fil des jours. Tu peux aussi ajouter des lignes pour des PME (`activite` : `supply`, `log`, `ach`, `prod`, `mai`, `qual`, `rh`, `chi`, `ci`, `data` ; `taille` : `PME`, `ETI` ou `GE`).

Le script reconnaît tout seul le système de recrutement d’après l’adresse :

| Adresse qui contient | Lecture |
|---|---|
| `myworkdayjobs.com`, `greenhouse.io`, `lever.co`, `smartrecruiters.com`, `recruitee.com` | fiable, par l’interface du système |
| autre site | lecture générique, au mieux |

La lecture générique cherche les offres déclarées dans la page, puis les liens dont le texte contient « stage ». Elle ne fonctionne que si les offres sont déjà dans le code de la page. Beaucoup de sites les chargent après coup (page dynamique) : le script trouve alors 0 offre, et tu gardes pour ces entreprises le lien « Stages sur LinkedIn » de l’onglet Entreprises. Le script respecte le fichier `robots.txt` de chaque site et attend 1 seconde entre deux entreprises.

Après modification, remets le fichier `companies.csv` dans le dépôt (icône crayon sur GitHub, puis **Commit changes**).

## Étape 4. Lancer la première collecte

1. Onglet **Actions** du dépôt. Si GitHub demande d’activer les workflows, accepte.
2. Choisis **Collecte des offres**, puis **Run workflow**.
3. Attends la coche verte, ouvre le journal de l’exécution : le script affiche une ligne par entreprise, par exemple `Michelin : 3 offre(s) de stage`. Une ligne avec « 0 » signale un site dynamique ou une mauvaise adresse.
4. Ouvre `docs/offers.json` dans le dépôt : tes offres y sont.

Ensuite, la collecte se relance seule toutes les 2 h (avec parfois quelques minutes de retard).

## Étape 5. Relier l’application

1. Ouvre `https://TON-PSEUDO.github.io/suivi-stage/`.
2. Onglet **Veille**, colle `https://TON-PSEUDO.github.io/suivi-stage/offers.json` dans le champ, clique sur **Synchroniser**.

Depuis l’adresse GitHub Pages, le champ peut rester vide : l’application cherche `offers.json` à côté d’elle. Elle se synchronise à l’ouverture, puis toutes les 2 h tant que la page reste ouverte. Une offre que tu supprimes ne revient pas.

## Tester chez toi (facultatif)

```
pip install requests
python collecte.py
```

## Limites à connaître

- Je n’ai pas pu tester la lecture de vrais sites carrières depuis mon environnement. J’ai testé la lecture générique sur une page d’essai. L’interface Workday, la plus répandue chez les grands groupes, n’est pas officielle : si elle change, le journal affichera une erreur pour cette entreprise.
- Si une entreprise donne une erreur ou 0 offre, copie-moi sa ligne du journal et son adresse : je corrige.
- LinkedIn, Indeed et JobTeaser ne sont pas lus : leurs conditions l’interdisent. Garde leurs recherches de l’onglet Veille.
- Le test des liens écarte les erreurs 404 et 410. Une page qui affiche « offre fermée » avec un code 200 passe quand même : le bouton de vérification de l’application reste utile.
- Le script ne filtre pas sur « dès février 2027 » : vérifie la date dans l’offre.
- GitHub désactive les tâches planifiées après 60 jours sans activité sur le dépôt. Si les mises à jour s’arrêtent, relance-les depuis l’onglet Actions.
- France Travail n’est plus utilisé. Si tu veux un jour une source de plus sans configuration par entreprise, je peux le rajouter.
