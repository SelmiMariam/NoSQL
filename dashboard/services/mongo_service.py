import os

import pandas as pd
import streamlit as st
from pymongo import MongoClient

# Configuration de la connexion

URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB", "covoit")


# Creation du client MongoDB

@st.cache_resource
def get_client():
    return MongoClient(URI, serverSelectionTimeoutMS=3000)


def get_db():
    return get_client()[DB_NAME]


# Execution d'un pipeline d'agregation -> DataFrame

def aggregate(collection, pipeline):

    documents = list(get_db()[collection].aggregate(pipeline))

    return pd.DataFrame(documents)


# Recherche simple -> DataFrame

def find(collection, query=None, projection=None, sort=None, limit=0):

    if projection is None:
        projection = {"_id": 0}

    curseur = get_db()[collection].find(query or {}, projection)

    if sort:
        curseur = curseur.sort(sort)

    if limit:
        curseur = curseur.limit(limit)

    return pd.DataFrame(list(curseur))
