import sys
from pathlib import Path

# Acces aux fonctions Redis existantes
RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "redis"))

import classement