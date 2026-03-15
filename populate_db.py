"""
Script pour remplir la base de données locale avec 1000 lignes de données simulées
"""

from plc import PLC, PLCMode
import time

def populate_db():
    # Initialiser le PLC
    plc = PLC()

    # Démarrer le PLC
    plc.start()

    print("Remplissage de la base de données avec 1000 scans...")

    for i in range(1000):
        # Effectuer un scan
        plc.scan()

        if (i + 1) % 100 == 0:
            print(f"Scan {i + 1}/1000 terminé")

        # Petite pause pour simuler le temps réel
        time.sleep(0.01)

    # Arrêter le PLC
    plc.stop()

    print(f"Base de données remplie avec {plc.hist.count()} lignes")
    print("Terminé !")

if __name__ == "__main__":
    populate_db()