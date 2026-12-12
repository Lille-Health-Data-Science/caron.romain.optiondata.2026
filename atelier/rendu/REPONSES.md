# Réponses rédigées · caron.romain

Répondez sous chaque question, en quelques lignes. Ne modifiez pas les titres.

## A-1 · Recherche FHIR

Écrivez la requête de recherche FHIR (la ligne `GET ...`) qui renverrait, sur un serveur FHIR R4, les
DocumentReference du patient **P0133**, de type LOINC **18842-5**
(Lettre de sortie), datés du **2026-12-01** ou après, du plus récent au plus ancien,
par pages de 20.

Réponse : GET [base]/DocumentReference?subject=Patient/P0133&type=http://loinc.org|18842-5&date=ge2026-12-01&_sort=-date&_count=20

## A-2 · Deux documents de vos exports

Que deviennent les documents **CR27464** et **CR97848** dans votre traitement, et pourquoi ?
Citez pour chacun la règle du sujet (R1 à R6) et ce que vous avez observé dans la ressource.

Réponse :
CR27464 est rejeté le 2 décembre (ligne 73) par la règle R3 : son subject.reference vaut Patient/P9248, un patient absent du référentiel Patient.ndjson. Il est compté dans patient_inconnu et n'apparaît pas dans les comptes rendus en vigueur.

CR97848 (30 novembre, ligne 54, status = current) est d'abord un document valide, mais la règle R6 s'applique : le document CR59975 (même fichier, ligne 59) contient un relatesTo de code replaces qui cible DocumentReference/CR97848. Il est donc retiré des comptes rendus en vigueur, et CR59975 prend sa place.

## B-1 · Prévoir les exécutions

Votre DAG vient d'être créé, il est en pause. Vous l'activez le **mercredi 2 décembre 2026 à 10 h 00**
(heure de Paris). Quelles exécutions le scheduler lance-t-il aussitôt ? Donnez leur `logical_date` et le jour d'export
que chacune traite. Quand aura lieu l'exécution suivante ?

Réponse :

## B-2 · Rejouer un jour

Vous avez rejoué l'export du **jeudi 3 décembre** après les cinq jours. Qu'est-ce qui aurait pu changer
dans l'index, et comment votre tâche `indexer` l'évite-t-elle ? Pourquoi les exécutions ne doivent-elles pas tourner
en parallèle ?

Réponse :

## C-1 · Lire les résultats

(a) Votre analyseur `fr_medical` transforme « Des accidents vasculaires cérébraux ischémiques anciens » en une liste de termes (clé `analyse` de
`rendu/reponses.json`). Expliquez ce qui est arrivé à chaque mot, filtre par filtre.
(b) Expliquez l'écart entre `q4_brut` et `q4_fr`, puis pourquoi `q1` est plus grand que `q2`.

Réponse :

## D-1 · Regard critique

(a) Donnez l'identifiant d'un compte rendu de votre corpus que la recherche par mot-clé compte à tort, et recopiez la
phrase en cause. (b) Donnez-en un que EDS-NLP classe mal, si vous en trouvez un, et dites pourquoi.
(c) En cinq lignes : que vérifieriez-vous avant d'utiliser cette cohorte dans une étude, et quelles précautions
imposeraient des données de santé réelles ?

Réponse :
