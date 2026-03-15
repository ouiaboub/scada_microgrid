"""
Automate microgrid — Gestion de l'énergie (EMS)
Stratégie : priorité renouvelable → batterie → réseau
"""

import time
from dataclasses import dataclass
from typing import Any, Dict

from process import PanneauSolaire, Eolienne, BatterieESS, ChargeReseau, ReseauElectrique
from historian import Historian
from alarms import AlarmManager, AlarmLevel
from config import Config


class PLCMode:
    STOP = "STOP"
    RUN = "RUN"
    FAULT = "FAULT"


@dataclass
class Tag:
    name: str
    value: Any = 0.0
    unit: str = ""
    description: str = ""


class PLC:
    """Energy Management System (EMS) — automate microgrid ER."""

    def __init__(self):
        # Sources & charges
        self.pv = PanneauSolaire()
        self.eolien = Eolienne()
        self.batterie = BatterieESS()
        self.charge = ChargeReseau()
        self.reseau = ReseauElectrique()

        # Infrastructure
        self.hist = Historian()
        self.alarm = AlarmManager()

        self.mode: str = PLCMode.STOP
        self.scan_count: int = 0
        self.last_scan_duration_ms: float = 0.0

        # Paramètres EMS
        self.soc_cible: float = 0.70        # SoC cible 70%
        self.mode_ems: str = "AUTO"          # AUTO / MANUEL
        self.puissance_batt_manuelle: float = 0.0

        # Tags
        self.tags: Dict[str, Tag] = {
            # PV
            "P_PV":           Tag("P_PV",      0.0, "kW",   "Puissance PV"),
            "IRRADIANCE":     Tag("IRRADIANCE", 0.0, "W/m²", "Irradiance solaire"),
            "TEMP_MODULE":    Tag("TEMP_MODULE",25.0,"°C",   "Température module PV"),
            # Éolien
            "P_EOLIEN":       Tag("P_EOLIEN",   0.0, "kW",  "Puissance éolienne"),
            "VITESSE_VENT":   Tag("VITESSE_VENT",5.0,"m/s", "Vitesse vent"),
            "VITESSE_ROTOR":  Tag("VITESSE_ROTOR",0.0,"rpm","Vitesse rotor"),
            # Batterie
            "SOC":            Tag("SOC",        60.0, "%",   "State of Charge"),
            "P_BATTERIE":     Tag("P_BATTERIE",  0.0, "kW",  "Puissance batterie (+charge)"),
            "TEMP_BATTERIE":  Tag("TEMP_BATTERIE",22.0,"°C","Température batterie"),
            "CYCLES_BATT":    Tag("CYCLES_BATT", 0.0, "cyc","Cycles équivalents"),
            "ETAT_BATT":      Tag("ETAT_BATT",  "REPOS","", "État batterie"),
            # Charge / réseau
            "P_CHARGE":       Tag("P_CHARGE",    60.0,"kW", "Puissance charge"),
            "P_RESEAU":       Tag("P_RESEAU",     0.0,"kW", "Import réseau (+imp/-exp)"),
            "TENSION_RESEAU": Tag("TENSION_RESEAU",400.0,"V","Tension réseau"),
            "FREQUENCE_RESEAU":Tag("FREQUENCE_RESEAU",50.0,"Hz","Fréquence réseau"),
            # Bilan microgrid
            "TAUX_ER":        Tag("TAUX_ER",      0.0,"%",  "Taux énergies renouvelables"),
            "P_TOTALE_ER":    Tag("P_TOTALE_ER",  0.0,"kW", "Puissance totale ER"),
            "ENERGIE_PV":     Tag("ENERGIE_PV",   0.0,"kWh","Énergie PV produite"),
            "ENERGIE_EOLIEN": Tag("ENERGIE_EOLIEN",0.0,"kWh","Énergie éolienne produite"),
            "ENERGIE_IMPORTEE":Tag("ENERGIE_IMPORTEE",0.0,"kWh","Énergie importée réseau"),
            "ENERGIE_EXPORTEE":Tag("ENERGIE_EXPORTEE",0.0,"kWh","Énergie exportée réseau"),
            # Nuage / mode
            "NUAGE_FACTOR":   Tag("NUAGE_FACTOR", 1.0, "",  "Facteur ombre nuages (0-1)"),
        }

        self._energie_pv_acc: float = 0.0
        self._energie_eol_acc: float = 0.0
        self._energie_imp_acc: float = 0.0
        self._energie_exp_acc: float = 0.0

    def set_tag(self, name: str, value: Any):
        if name in self.tags:
            self.tags[name].value = value

    def get_tag(self, name: str) -> Any:
        return self.tags[name].value if name in self.tags else None

    def start(self):
        self.mode = PLCMode.RUN

    def stop(self):
        self.mode = PLCMode.STOP

    def reset_fault(self):
        if self.mode == PLCMode.FAULT:
            self.alarm.reset_all()
            self.mode = PLCMode.STOP

    def _ems_strategy(self, p_pv: float, p_eol: float, p_charge: float) -> float:
        """
        Stratégie EMS Auto :
        1. Couvrir la charge avec ER
        2. Surplus → charge batterie
        3. Déficit → décharge batterie
        4. Reste → import/export réseau
        Retourne la puissance de commande batterie (+ = charge, - = décharge).
        """
        if self.mode_ems != "AUTO":
            return self.puissance_batt_manuelle

        surplus = p_pv + p_eol - p_charge

        soc = self.batterie.soc
        if surplus > 0:
            # Surplus ER : charger la batterie si SoC < max
            if soc < Config.batterie.SOC_MAX - 0.02:
                return min(surplus, Config.batterie.PUISSANCE_MAX_CHARGE)
            else:
                return 0.0  # batterie pleine → exporter
        else:
            # Déficit : décharger la batterie si SOC > min
            if soc > Config.batterie.SOC_MIN + 0.02:
                return max(surplus, -Config.batterie.PUISSANCE_MAX_DECHARGE)
            else:
                return 0.0  # batterie vide → importer réseau

    def scan(self) -> bool:
        if self.mode != PLCMode.RUN:
            return False

        t_start = time.perf_counter()
        dt = Config.SCAN_TIME

        try:
            nuage = float(self.get_tag("NUAGE_FACTOR"))

            # Simulation sources
            pv_r    = self.pv.step(dt=dt, nuage_factor=nuage)
            eol_r   = self.eolien.step(dt=dt)
            chg_r   = self.charge.step(dt=dt)

            p_pv    = pv_r["puissance_pv"]
            p_eol   = eol_r["puissance_eolien"]
            p_charge = chg_r["puissance_charge"]

            # EMS → commande batterie
            p_batt_cmd = self._ems_strategy(p_pv, p_eol, p_charge)
            batt_r = self.batterie.charger(p_batt_cmd, dt=dt)

            # Équilibre réseau
            res_r = self.reseau.equilibrer(p_pv, p_eol, batt_r["puissance_batterie"], p_charge)

            # Mise à jour tags PV
            self.set_tag("P_PV",       pv_r["puissance_pv"])
            self.set_tag("IRRADIANCE", pv_r["irradiance"])
            self.set_tag("TEMP_MODULE",pv_r["temperature_module"])

            # Tags éolien
            self.set_tag("P_EOLIEN",      eol_r["puissance_eolien"])
            self.set_tag("VITESSE_VENT",  eol_r["vitesse_vent"])
            self.set_tag("VITESSE_ROTOR", eol_r["vitesse_rotor"])

            # Tags batterie
            self.set_tag("SOC",           batt_r["soc"])
            self.set_tag("P_BATTERIE",    batt_r["puissance_batterie"])
            self.set_tag("TEMP_BATTERIE", batt_r["temperature_batterie"])
            self.set_tag("CYCLES_BATT",   batt_r["cycles_batterie"])
            self.set_tag("ETAT_BATT",     batt_r["etat_batterie"])

            # Tags charge / réseau
            self.set_tag("P_CHARGE",       p_charge)
            self.set_tag("P_RESEAU",       res_r["puissance_reseau"])
            self.set_tag("TENSION_RESEAU", res_r["tension_reseau"])
            self.set_tag("FREQUENCE_RESEAU",res_r["frequence_reseau"])
            self.set_tag("TAUX_ER",        res_r["taux_renouvelable"])

            p_totale_er = p_pv + p_eol
            self.set_tag("P_TOTALE_ER", round(p_totale_er, 2))

            # Accumulateurs énergie
            self._energie_pv_acc  += p_pv  * dt / 3600.0
            self._energie_eol_acc += p_eol * dt / 3600.0
            p_res = res_r["puissance_reseau"]
            if p_res > 0:
                self._energie_imp_acc += p_res * dt / 3600.0
            else:
                self._energie_exp_acc += (-p_res) * dt / 3600.0

            self.set_tag("ENERGIE_PV",       round(self._energie_pv_acc, 2))
            self.set_tag("ENERGIE_EOLIEN",   round(self._energie_eol_acc, 2))
            self.set_tag("ENERGIE_IMPORTEE", round(self._energie_imp_acc, 2))
            self.set_tag("ENERGIE_EXPORTEE", round(self._energie_exp_acc, 2))

            # Alarmes
            self.alarm.check({
                "SOC":              batt_r["soc"],
                "TEMP_BATTERIE":    batt_r["temperature_batterie"],
                "TENSION_RESEAU":   res_r["tension_reseau"],
                "FREQUENCE_RESEAU": res_r["frequence_reseau"],
                "PUISSANCE_RESEAU": res_r["puissance_reseau"],
                "VITESSE_VENT":     eol_r["vitesse_vent"],
            })

            crit = [e for e in self.alarm.active
                    if e.level == AlarmLevel.CRITICAL and not e.acked]
            if crit:
                self.mode = PLCMode.FAULT

            # Historian
            self.hist.log({
                "puissance_pv":       p_pv,
                "puissance_eolien":   p_eol,
                "puissance_batterie": batt_r["puissance_batterie"],
                "puissance_charge":   p_charge,
                "puissance_reseau":   p_res,
                "soc":                batt_r["soc"],
                "irradiance":         pv_r["irradiance"],
                "vitesse_vent":       eol_r["vitesse_vent"],
                "temperature_batterie": batt_r["temperature_batterie"],
                "tension_reseau":     res_r["tension_reseau"],
                "frequence_reseau":   res_r["frequence_reseau"],
                "taux_renouvelable":  res_r["taux_renouvelable"],
            })

            self.scan_count += 1
            self.last_scan_duration_ms = (time.perf_counter() - t_start) * 1000.0
            return True

        except Exception as e:
            self.mode = PLCMode.FAULT
            return False

    @property
    def snapshot(self) -> dict:
        return {
            k: (round(v.value, 3) if isinstance(v.value, float) else v.value)
            for k, v in self.tags.items()
        }
