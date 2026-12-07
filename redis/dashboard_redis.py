# =====================================================================
# Projet NoSQL - Covoiturage etudiant : page Streamlit "Redis"
#
# Affiche les 3 fonctionnalites Redis (note moyenne, Top 10, classement
# en temps reel) en reutilisant les fonctions de classement.py.
#
# Lancer seule (depuis la racine du projet) :
#   py -m streamlit run redis\dashboard_redis.py
#
# Pour l'integrer au dashboard commun : importer ce fichier et appeler
# dashboard_redis.afficher() dans la page voulue.
#
# Prerequis : py -m pip install -r redis\requirements.txt
# =====================================================================

import os
import sys
from datetime import datetime

import pandas as pd
import redis
import streamlit as st
from pymongo.errors import PyMongoError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import classement as cl  # noqa: E402


@st.cache_resource
def get_redis():
    return cl.connecter_redis()


@st.cache_resource
def get_mongo():
    return cl.connecter_mongo()


def fragment_auto(secondes):
    """Rafraichit seulement le bloc decore (Streamlit recent), sinon sans effet."""
    frag = getattr(st, "fragment", None)
    return frag(run_every=secondes) if frag else (lambda f: f)


@fragment_auto(5)
def panneau_top10():
    """Top 10 relu dans Redis toutes les 5 secondes : suit les nouveaux avis."""
    lignes = cl.top_n(get_redis(), 10)
    if not lignes:
        st.info("Redis est vide. Ouvrez 'Synchronisation' et cliquez sur 'Recharger Redis depuis MongoDB'.")
        return
    df = pd.DataFrame([{
        "Rang": i, "Conducteur": d["driver_id"], "Nom": d["nom"],
        "Moyenne": float(d["moyenne"]), "Avis": int(d["nb_avis"]),
    } for i, d in enumerate(lignes, start=1)])
    st.dataframe(
        df, hide_index=True,
        column_config={"Moyenne": st.column_config.ProgressColumn(
            "Moyenne", min_value=0, max_value=5, format="%.2f")})
    st.bar_chart(df.set_index("Conducteur")["Moyenne"])
    st.caption(f"Lu dans Redis a {datetime.now():%H:%M:%S} (actualisation automatique toutes les 5 s)")


def section_note(r):
    st.subheader("1. Note moyenne d'un conducteur")
    driver_id = st.text_input("Identifiant du conducteur", value="U0331").strip().upper()
    d = cl.note_conducteur(r, driver_id)
    if d is None:
        st.warning(f"Aucun avis pour {driver_id}.")
        return
    rang = cl.rang_conducteur(r, driver_id)
    c1, c2, c3 = st.columns(3)
    c1.metric(d["nom"] or driver_id, f"{float(d['moyenne']):.2f} / 5")
    c2.metric("Nombre d'avis", d["nb_avis"])
    c3.metric("Rang", f"{rang} / {r.zcard(cl.CLE_CLASSEMENT)}" if rang
              else f"non classe (min. {cl.MIN_AVIS} avis)")


def cb_avis():
    """Callback du formulaire : s'execute AVANT l'affichage de la page, donc
    toutes les sections montrent deja les valeurs mises a jour."""
    ss = st.session_state
    try:
        ss.msg_avis = ("ok", cl.ajouter_avis(get_mongo(), get_redis(),
                                             ss.f_booking.strip().upper(), ss.f_note, ss.f_comment))
    except ValueError as e:
        ss.msg_avis = ("erreur", str(e))


def cb_charger():
    st.session_state.msg_synchro = cl.charger(get_mongo(), get_redis())


def section_formulaire(r):
    st.subheader("3. Classement en temps reel")
    st.write("Ajoutez un avis : MongoDB puis Redis sont mis a jour, et le Top 10 se rafraichit.")
    with st.form("form_avis", clear_on_submit=True):
        st.text_input("Reservation terminee (ex : B0028)", key="f_booking")
        st.select_slider("Note", options=[1, 2, 3, 4, 5], value=5, key="f_note")
        st.text_input("Commentaire (facultatif)", key="f_comment")
        st.form_submit_button("Enregistrer l'avis", on_click=cb_avis)
    msg = st.session_state.pop("msg_avis", None)
    if msg is None:
        return
    if msg[0] == "erreur":
        st.error(msg[1])
        return
    rid, driver_id, nb, moyenne = msg[1]
    st.success(f"Avis {rid} enregistre pour {driver_id}.")
    if nb is not None:
        rang = cl.rang_conducteur(r, driver_id)
        st.write(f"Nouvelle moyenne : **{moyenne}** sur {nb} avis. "
                 f"Rang : **{rang if rang else 'non classe'}**.")


def section_synchro(db, r):
    with st.expander("Synchronisation MongoDB / Redis"):
        c1, c2 = st.columns(2)
        c1.button("Recharger Redis depuis MongoDB", on_click=cb_charger)
        msg = st.session_state.pop("msg_synchro", None)
        if msg:
            st.success(f"{msg[0]} conducteurs charges, {msg[1]} classes.")
        if c2.button("Verifier la coherence"):
            erreurs, nb_cond, nb_classes = cl.verifier(db, r)
            if erreurs:
                st.error("Incoherences : " + " ; ".join(erreurs[:5]))
            else:
                st.success(f"OK : Redis est coherent avec MongoDB ({nb_cond} conducteurs, {nb_classes} classes).")


def afficher():
    st.header("Classement des conducteurs (Redis)")
    try:
        r, db = get_redis(), get_mongo()
    except redis.RedisError:
        st.error("Redis ne repond pas. Lancez : docker compose up -d redis")
        return
    except PyMongoError:
        st.error("MongoDB ne repond pas. Lancez : docker compose up -d mongo")
        return

    section_note(r)
    st.divider()
    col_form, col_top = st.columns([1, 2])
    with col_form:
        section_formulaire(r)
    with col_top:
        st.subheader("2. Top 10 des conducteurs")
        panneau_top10()
    st.divider()
    section_synchro(db, r)


if __name__ == "__main__":
    st.set_page_config(page_title="Redis - classement des conducteurs", layout="wide")
    afficher()
