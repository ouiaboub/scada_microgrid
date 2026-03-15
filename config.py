"""
Configuration centralisée — SCADA Microgrid Énergies Renouvelables
Sources : Solaire PV, Éolien, Batterie BESS, Charge réseau
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SolaireConfig:
    PUISSANCE_CRETE: float = 100.0      # kWc (PV nominal)
    SURFACE_TOTALE: float = 500.0       # m²
    RENDEMENT_PANNEAUX: float = 0.20    # 20%
    TEMP_COEFF: float = -0.0035        # %/°C (dégradation thermique)
    TEMP_REF: float = 25.0             # °C NOCT


@dataclass(frozen=True)
class EolienConfig:
    PUISSANCE_NOMINALE: float = 50.0    # kW
    VITESSE_DEMARRAGE: float = 3.0      # m/s
    VITESSE_NOMINALE: float = 12.0      # m/s
    VITESSE_COUPURE: float = 25.0       # m/s
    RAYON_ROTOR: float = 10.0           # m
    RENDEMENT: float = 0.40             # Cp Betz ~0.59, réel ~0.40


@dataclass(frozen=True)
class BatterieConfig:
    CAPACITE_KWH: float = 200.0         # kWh
    PUISSANCE_MAX_CHARGE: float = 50.0  # kW
    PUISSANCE_MAX_DECHARGE: float = 80.0 # kW
    SOC_MIN: float = 0.15               # 15% SoC minimum
    SOC_MAX: float = 0.95               # 95% SoC maximum
    SOC_INIT: float = 0.60              # SoC initial
    RENDEMENT_CHARGE: float = 0.96
    RENDEMENT_DECHARGE: float = 0.96
    TAUX_AUTODECHARGEMENT: float = 1e-5 # par seconde
    TEMP_NOMINALE: float = 25.0         # °C


@dataclass(frozen=True)
class ChargeConfig:
    PUISSANCE_BASE: float = 60.0        # kW charge de base
    PUISSANCE_CRETE: float = 140.0      # kW charge crête
    FACTEUR_PUISSANCE: float = 0.95


@dataclass(frozen=True)
class ReseauConfig:
    TENSION_NOMINALE: float = 400.0     # V (triphasé)
    FREQUENCE_NOMINALE: float = 50.0    # Hz
    PUISSANCE_MAX_IMPORT: float = 100.0 # kW depuis réseau
    PUISSANCE_MAX_EXPORT: float = 80.0  # kW vers réseau


@dataclass(frozen=True)
class AlarmConfig:
    SOC_BAS: float = 0.20               # SoC batterie bas
    SOC_TRES_BAS: float = 0.15          # SoC critique
    SOC_PLEIN: float = 0.93             # Batterie presque pleine
    TEMP_BATTERIE_HAUTE: float = 45.0   # °C
    TEMP_BATTERIE_CRITIQUE: float = 55.0 # °C
    TENSION_BASSE: float = 380.0        # V
    TENSION_HAUTE: float = 420.0        # V
    FREQUENCE_BASSE: float = 49.5       # Hz
    FREQUENCE_HAUTE: float = 50.5       # Hz
    PUISSANCE_IMPORT_MAX: float = 90.0  # kW seuil alerte
    VENT_TEMPETE: float = 22.0          # m/s


@dataclass(frozen=True)
class HistorianConfig:
    DB_PATH: str = "historian_mg.db"
    DB_MAX_ROWS: int = 100_000


class Config:
    solaire = SolaireConfig()
    eolien = EolienConfig()
    batterie = BatterieConfig()
    charge = ChargeConfig()
    reseau = ReseauConfig()
    alarms = AlarmConfig()
    historian = HistorianConfig()

    SCAN_TIME: int = 1          # secondes
    HEURES_MAINTENANCE: int = 8760

    # Aliases plats
    PUISSANCE_SOLAIRE_MAX = solaire.PUISSANCE_CRETE
    PUISSANCE_EOLIEN_MAX = eolien.PUISSANCE_NOMINALE
    CAPACITE_BATTERIE = batterie.CAPACITE_KWH
    SOC_MIN = batterie.SOC_MIN
    SOC_MAX = batterie.SOC_MAX
    ALARM_SOC_BAS = alarms.SOC_BAS
    ALARM_TEMP_BATTERIE = alarms.TEMP_BATTERIE_HAUTE
    DB_PATH = historian.DB_PATH
    DB_MAX_ROWS = historian.DB_MAX_ROWS
