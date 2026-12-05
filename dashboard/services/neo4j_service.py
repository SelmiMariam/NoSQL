import os
import streamlit as st
from neo4j import GraphDatabase
import pandas as pd

# Configuration de la connexion

URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD", "password123")


# Creation du driver Neo4j

@st.cache_resource
def get_driver():
    return GraphDatabase.driver(
        URI,
        auth=(USER, PASSWORD)
    )


# Execution des requetes Cypher

def execute_query(query, parameters=None):

    driver = get_driver()

    with driver.session(database="neo4j") as session:

        result = session.run(query, parameters)

        return pd.DataFrame(result.data())