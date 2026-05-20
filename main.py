import streamlit as st
import json
import random
import os
from datetime import datetime
from collections import Counter

# =========================================================
# CONFIG
# =========================================================

QUESTIONS_FILE = "questions.json"
HISTORIQUE_FILE = "historique.json"

NB_QUESTIONS_SEMAINE = 5
NB_QUESTIONS_WEEKEND = 20
NB_REVISION_ERREURS = 10

# =========================================================
# CHARGEMENT DES DONNÉES
# =========================================================

def charger_questions():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def charger_historique():
    if not os.path.exists(HISTORIQUE_FILE):
        with open(HISTORIQUE_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)

    with open(HISTORIQUE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def sauvegarder_historique(historique):
    with open(HISTORIQUE_FILE, "w", encoding="utf-8") as f:
        json.dump(historique, f, ensure_ascii=False, indent=4)

# =========================================================
# MODE DU JOUR
# =========================================================

def obtenir_mode_du_jour():
    """
    lundi = 0
    samedi = 5
    dimanche = 6
    """

    jour = datetime.now().weekday()

    if jour == 5:
        return "weekend"

    elif jour == 6:
        return "revision"

    return "normal"


def obtenir_nombre_questions():
    mode = obtenir_mode_du_jour()

    if mode == "normal":
        return NB_QUESTIONS_SEMAINE

    elif mode == "weekend":
        return NB_QUESTIONS_WEEKEND

    return NB_REVISION_ERREURS

# =========================================================
# SÉLECTION DES QUESTIONS
# =========================================================

def generer_questions_du_jour(questions, historique):

    mode = obtenir_mode_du_jour()
    nb_questions = obtenir_nombre_questions()

    # =====================================================
    # DIMANCHE = RÉVISION DES ERREURS
    # =====================================================

    if mode == "revision":

        sous_categories_erreurs = [
            h["sous_categorie"]
            for h in historique
            if h["resultat"] is False
        ]

        questions_erreurs = [
            q for q in questions
            if q["sous_categorie"] in sous_categories_erreurs
        ]

        if len(questions_erreurs) >= nb_questions:
            return random.sample(questions_erreurs, nb_questions)

    # =====================================================
    # NORMAL / WEEKEND
    # =====================================================

    return random.sample(
        questions,
        min(nb_questions, len(questions))
    )

# =========================================================
# HISTORIQUE
# =========================================================

def enregistrer_resultat(question, resultat):

    historique = charger_historique()

    historique.append({
        "date": datetime.now().strftime("%Y-%m-%d"),
        "matiere": question["matiere"],
        "sous_categorie": question["sous_categorie"],
        "resultat": resultat
    })

    sauvegarder_historique(historique)

# =========================================================
# STATISTIQUES
# =========================================================

def calculer_stats(historique):

    if not historique:
        return {
            "taux_global": 0,
            "jours": 0,
            "par_matiere": {},
            "lacunes": []
        }

    total = len(historique)
    bonnes = sum(1 for h in historique if h["resultat"])

    taux_global = round((bonnes / total) * 100, 1)

    jours = len(set(h["date"] for h in historique))

    # =====================================================
    # PAR MATIÈRE
    # =====================================================

    matieres = {}

    for entree in historique:

        matiere = entree["matiere"]

        if matiere not in matieres:
            matieres[matiere] = {
                "total": 0,
                "bonnes": 0
            }

        matieres[matiere]["total"] += 1

        if entree["resultat"]:
            matieres[matiere]["bonnes"] += 1

    par_matiere = {}

    for matiere, valeurs in matieres.items():

        taux = (
            valeurs["bonnes"] /
            valeurs["total"]
        ) * 100

        par_matiere[matiere] = round(taux, 1)

    # =====================================================
    # LACUNES
    # =====================================================

    erreurs = [
        h["sous_categorie"]
        for h in historique
        if h["resultat"] is False
    ]

    lacunes = Counter(erreurs).most_common(10)

    return {
        "taux_global": taux_global,
        "jours": jours,
        "par_matiere": par_matiere,
        "lacunes": lacunes
    }

# =========================================================
# INITIALISATION
# =========================================================

st.set_page_config(
    page_title="Révisions CEB",
    page_icon="🎓",
    layout="centered"
)

questions = charger_questions()
historique = charger_historique()

# =========================================================
# SESSION STATE
# =========================================================

today = datetime.now().strftime("%Y-%m-%d")

if "date_session" not in st.session_state:
    st.session_state.date_session = today

if st.session_state.date_session != today:
    st.session_state.clear()
    st.session_state.date_session = today

if "quiz_termine" not in st.session_state:
    st.session_state.quiz_termine = False

if "score" not in st.session_state:
    st.session_state.score = 0

if "index_question" not in st.session_state:
    st.session_state.index_question = 0

if "reponse_validee" not in st.session_state:
    st.session_state.reponse_validee = False

if "questions_du_jour" not in st.session_state:

    st.session_state.questions_du_jour = generer_questions_du_jour(
        questions,
        historique
    )

# =========================================================
# NAVIGATION
# =========================================================

onglet1, onglet2 = st.tabs([
    "📘 Entraînement du jour",
    "📊 Tableau de Bord & Statistiques"
])

# =========================================================
# ONGLET 1
# =========================================================

with onglet1:

    st.title("🎓 Révisions CEB")

    mode = obtenir_mode_du_jour()

    if mode == "normal":
        st.info("📘 Rituel quotidien : 5 questions")

    elif mode == "weekend":
        st.warning("🔥 Mini CEB du week-end : 20 questions")

    else:
        st.error("🧠 Dimanche Révision : focus sur les erreurs")

    if st.session_state.quiz_termine:

        nb_total = len(st.session_state.questions_du_jour)

        st.success(
            f"Bravo 🎉 Objectif atteint ! "
            f"Score : {st.session_state.score}/{nb_total}"
        )

        st.stop()

    questions_du_jour = st.session_state.questions_du_jour

    question = questions_du_jour[
        st.session_state.index_question
    ]

    st.subheader(
        f"Question "
        f"{st.session_state.index_question + 1}"
        f"/{len(questions_du_jour)}"
    )

    st.markdown(f"### {question['enonce']}")

    reponse = st.radio(
        "Choisis une réponse :",
        question["options"],
        key=f"radio_{question['id']}"
    )

    # =====================================================
    # VALIDATION
    # =====================================================

    if not st.session_state.reponse_validee:

        if st.button("✅ Valider"):

            correct = (
                reponse ==
                question["reponse_correcte"]
            )

            st.session_state.reponse_validee = True
            st.session_state.resultat_courant = correct

            enregistrer_resultat(question, correct)

            if correct:
                st.session_state.score += 1

            st.rerun()

    # =====================================================
    # FEEDBACK
    # =====================================================

    else:

        if st.session_state.resultat_courant:

            st.success("✅ Bonne réponse !")

        else:

            st.error(
                f"❌ Mauvaise réponse.\n\n"
                f"Bonne réponse : "
                f"{question['reponse_correcte']}"
            )

        st.info(
            f"💡 Explication : "
            f"{question['explication']}"
        )

        # =================================================
        # QUESTION SUIVANTE
        # =================================================

        if st.button("➡️ Suivant"):

            st.session_state.index_question += 1
            st.session_state.reponse_validee = False

            if (
                st.session_state.index_question >=
                len(questions_du_jour)
            ):
                st.session_state.quiz_termine = True

            st.rerun()

# =========================================================
# ONGLET 2
# =========================================================

with onglet2:

    st.title("📊 Tableau de Bord")

    stats = calculer_stats(historique)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Taux de réussite global",
            f"{stats['taux_global']}%"
        )

    with col2:
        st.metric(
            "Jours d'entraînement",
            stats["jours"]
        )

    st.divider()

    st.subheader("📚 Réussite par matière")

    if stats["par_matiere"]:

        for matiere, taux in stats["par_matiere"].items():

            st.write(f"**{matiere}** : {taux}%")
            st.progress(taux / 100)

    else:
        st.info("Pas encore de statistiques.")

    st.divider()

    st.subheader("⚠️ Top des lacunes")

    if stats["lacunes"]:

        for sous_categorie, nb_erreurs in stats["lacunes"]:

            st.write(
                f"🔸 {sous_categorie} "
                f"→ {nb_erreurs} erreur(s)"
            )

    else:
        st.success("Aucune lacune détectée pour le moment 🎉")