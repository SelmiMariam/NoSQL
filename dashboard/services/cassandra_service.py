
import os
import streamlit as st
import pandas as pd

from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider


# Configuration de la connexion Cassandra

HOST = os.getenv("CASSANDRA_HOST", "localhost")
PORT = int(os.getenv("CASSANDRA_PORT", "9042"))
KEYSPACE = "covoiturage"


# Creation de la connexion Cassandra

@st.cache_resource
def get_session():

    cluster = Cluster([HOST], port=PORT)

    session = cluster.connect(KEYSPACE)

    return session


# Execution des requetes CQL

def execute_query(query, parameters=None):

    session = get_session()

    result = session.execute(query, parameters or [])

    rows = list(result)

    return pd.DataFrame(rows)
