"""Partie A · FHIR : lire les exports du jour et en tirer des comptes rendus propres.

Lancer :  python a_fhir.py            (affiche le bilan des cinq jours et l'enregistre dans rendu/reponses.json)
Ce fichier n'utilise que la bibliothèque standard : il est aussi importé par le DAG de la partie B.
"""
import base64
import json
from datetime import date

from commun import DONNEES, JOURS, enregistrer

# A7 : deux paramètres de VOTRE fiche MISSION.md
TYPE_SUIVI = "18842-5"        # le code LOINC du type de document à compter
SERVICE_SUIVI = "Neurologie"     # le service dont on veut l'âge moyen


def charger_patients() -> dict:
    """Référentiel des patients : {"P0001": {"sexe": "F" ou "M", "naissance": date(1950, 3, 12)}, ...}."""
    patients = {}
    for ligne in (DONNEES / "referentiel" / "Patient.ndjson").read_text(encoding="utf-8").splitlines():
        r = json.loads(ligne)
        y, m, d = map(int, r["birthDate"][:10].split("-"))
        patients[r["id"]] = {
            "sexe": "F" if r["gender"] == "female" else "M",
            "naissance": date(y, m, d),
        }
    return patients



def texte_du_document(ressource: dict):
    """Le texte du compte rendu (pièce jointe en base64, encodée en UTF-8), ou None s'il n'y en a pas."""
    contenu = ressource.get("content") or []
    if not contenu:
        return None
    data = (contenu[0].get("attachment") or {}).get("data")
    if not data:
        return None
    texte = base64.b64decode(data).decode("utf-8")
    return texte if texte.strip() else None


def age_a_la_date(naissance: date, jour: date) -> int:
    """Âge en années révolues à la date du document."""
    return jour.year - naissance.year - ((jour.month, jour.day) < (naissance.month, naissance.day))


def aplatir(ressource: dict, patients: dict) -> dict:
    """Une DocumentReference valide → un dictionnaire à plat, prêt à indexer.

    Clés attendues : id, patient_id, service, type_code, date, age, sexe, texte, remplace
    (remplace : identifiant du document remplacé, « CR12345 », ou None).
    """
    pid = ressource["subject"]["reference"].split("/")[-1]
    jour = date.fromisoformat(ressource["date"][:10])
    remplace = None
    for rel in ressource.get("relatesTo", []):
        if rel.get("code") == "replaces":
            remplace = rel["target"]["reference"].split("/")[-1]
    return {
        "id": ressource["id"],
        "patient_id": pid,
        "service": ressource["context"]["practiceSetting"]["text"],
        "type_code": ressource["type"]["coding"][0]["code"],
        "date": jour.isoformat(),
        "age": age_a_la_date(patients[pid]["naissance"], jour),
        "sexe": patients[pid]["sexe"],
        "texte": texte_du_document(ressource),
        "remplace": remplace,
    }


def lire_jour(jour: str, patients: dict = None) -> dict:
    """Lit donnees/export/<jour>/DocumentReference.ndjson et applique les règles R1 à R5 du sujet.

    Retourne {"jour", "documents": [...], "rejets": [{"ligne", "id", "motif"}], "compteurs": {...}}.
    Motifs de rejet : "json", "patient_inconnu", "texte_absent".
    """
    patients = patients or charger_patients()
    documents, rejets, vus = [], [], set()
    c = {"lignes": 0, "json": 0, "annules": 0, "patient_inconnu": 0, "texte_absent": 0, "doublons": 0,
         "valides": 0, "remplacements": 0}
    fichier = DONNEES / "export" / jour / "DocumentReference.ndjson"
    for n, ligne in enumerate(fichier.read_text(encoding="utf-8").splitlines(), start=1):
        if not ligne.strip():
            continue
        c["lignes"] += 1
        try:
            r = json.loads(ligne)
        except json.JSONDecodeError:
            c["json"] += 1
            rejets.append({"ligne": n, "id": None, "motif": "json"})
            continue
        if r.get("status") == "entered-in-error":
            c["annules"] += 1
            continue
        pid = r.get("subject", {}).get("reference", "").split("/")[-1]
        if pid not in patients:
            c["patient_inconnu"] += 1
            rejets.append({"ligne": n, "id": r.get("id"), "motif": "patient_inconnu"})
            continue
        if texte_du_document(r) is None:
            c["texte_absent"] += 1
            rejets.append({"ligne": n, "id": r.get("id"), "motif": "texte_absent"})
            continue
        if r["id"] in vus:
            c["doublons"] += 1
            continue
        vus.add(r["id"])
        doc = aplatir(r, patients)
        if doc["remplace"]:
            c["remplacements"] += 1
        c["valides"] += 1
        documents.append(doc)
    return {"jour": jour, "documents": documents, "rejets": rejets, "compteurs": c}


def bilan():
    """Enchaîne les cinq jours, applique les remplacements (R6) et enregistre les réponses de la partie A."""
    patients = charger_patients()
    base = {}                                    # les documents en vigueur, par identifiant
    reponses = {"jours": {}}
    print(f"{'jour':<12}{'lignes':>7}{'json':>6}{'annulés':>8}{'pat. inc.':>10}{'sans texte':>11}{'doublons':>9}"
          f"{'valides':>8}{'rempl.':>7}{'en vigueur':>11}")
    for jour in JOURS:
        resultat = lire_jour(jour, patients)
        for d in resultat["documents"]:
            base[d["id"]] = d
        for d in resultat["documents"]:
            if d["remplace"]:
                base.pop(d["remplace"], None)
        c = resultat["compteurs"]
        reponses["jours"][jour] = {**c, "en_vigueur": len(base)}
        print(f"{jour:<12}{c['lignes']:>7}{c['json']:>6}{c['annules']:>8}{c['patient_inconnu']:>10}"
              f"{c['texte_absent']:>11}{c['doublons']:>9}{c['valides']:>8}{c['remplacements']:>7}{len(base):>11}")
    finals = list(base.values())
    reponses["documents"] = len(finals)
    reponses["patients"] = len({d["patient_id"] for d in finals})
    reponses["age_moyen"] = round(sum(d["age"] for d in finals) / len(finals), 2)
    reponses["femmes"] = sum(d["sexe"] == "F" for d in finals)
    reponses["documents_du_type"] = sum(d["type_code"] == TYPE_SUIVI for d in finals)
    du_service = [d["age"] for d in finals if d["service"] == SERVICE_SUIVI]
    reponses["age_moyen_du_service"] = round(sum(du_service) / len(du_service), 2)
    enregistrer("A", reponses)
    return finals


if __name__ == "__main__":
    bilan()
    for j in JOURS:
        for r in lire_jour(j)["rejets"]:
            if r["id"] in ("CR27464", "CR97848"):
                print(j, r)
