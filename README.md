# 🌱 SCADA — Microgrid Énergies Renouvelables

Adaptation du SCADA Centrale Hydroélectrique vers un système de supervision de **microgrid multi-sources renouvelables**.

## Architecture

```
Solaire PV (100 kWc)  ──┐
                        ├──► BUS AC ──► Charge réseau (140 kW crête)
Éolienne (50 kW)      ──┘     │
                              │
                        Batterie BESS (200 kWh)
                              │
                        Réseau public (import/export)
```

## Sources modélisées

| Source | Modèle physique |
|--------|----------------|
| **Solaire PV** | Irradiance journalière (sinus), NOCT thermique, dégradation |
| **Éolienne** | Courbe de puissance cubique, turbulences AR(1), usure |
| **Batterie BESS** | SoC, rendement charge/décharge, thermique, cycles |
| **Charge réseau** | Profil journalier (nuit/matin/midi/soirée) |
| **Réseau public** | Équilibre, tension, fréquence |

## Stratégie EMS (Energy Management System)

- **Mode AUTO** : priorité ER → surplus en batterie → déficit depuis batterie → réseau
- **Mode MANUEL** : contrôle direct de la puissance batterie

## Fonctionnalités SCADA

- Synoptique temps réel avec flux d'énergie
- Métriques : PV, éolien, SoC, charge, réseau, taux ER
- 4 onglets graphiques : bilan énergie, batterie, qualité réseau, météo
- KPI : autosuffisance, taux ER, énergie par source
- Diagnostics : autonomie batterie, dérive PV, santé éolienne
- Donut répartition production
- Gestionnaire d'alarmes multi-niveaux (INFO/WARNING/ALARM/CRITICAL)
- Historian SQLite
- Simulation météo : couverture nuageuse réglable

## Lancement

```bash
pip install -r requirements.txt
streamlit run main.py
```
