"""
SCADA Microgrid — Énergies Renouvelables
Dashboard Streamlit industriel complet
Sources : Solaire PV + Éolien + Batterie BESS + Réseau
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time

from plc import PLC, PLCMode
from synoptic import draw_synoptic
from analytics import compute_energy_kpi, predict_battery, detect_solar_drift
from config import Config

# ────────────────────────────────────────
# Page
# ────────────────────────────────────────
st.set_page_config(
    page_title="SCADA Microgrid ER",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ────────────────────────────────────────
# CSS industriel vert-solaire
# ────────────────────────────────────────
st.markdown("""
<style>
  .stApp { background-color: #0d1117; color: #e6edf3; }
  .stSidebar { background-color: #0f1a12; }

  div[data-testid="metric-container"] {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 10px;
  }
  div[data-testid="metric-container"] label { color: #8b949e !important; }

  h1, h2, h3 { color: #3fb950 !important; font-family: 'Courier New', monospace; }

  .stButton>button {
    background: #1a4a2e;
    color: #3fb950;
    border: 1px solid #3fb950;
    border-radius: 6px;
    font-weight: bold;
  }
  .stButton>button:hover { background: #3fb950; color: #0d1117; }

  .alarm-critical { background:#3d0000; border:1px solid #f44336; border-radius:6px; padding:6px 10px; margin:3px 0; }
  .alarm-alarm    { background:#2d1b00; border:1px solid #ff9800; border-radius:6px; padding:6px 10px; margin:3px 0; }
  .alarm-warning  { background:#1b2a00; border:1px solid #ffc107; border-radius:6px; padding:6px 10px; margin:3px 0; }
  .alarm-info     { background:#001b2d; border:1px solid #58a6ff; border-radius:6px; padding:6px 10px; margin:3px 0; }
</style>
""", unsafe_allow_html=True)

# ────────────────────────────────────────
# Session State
# ────────────────────────────────────────
if "plc" not in st.session_state:
    st.session_state.plc = PLC()

plc: PLC = st.session_state.plc

# ────────────────────────────────────────
# SIDEBAR
# ────────────────────────────────────────
with st.sidebar:
    st.markdown("##  COMMANDES OPÉRATEUR")
    st.markdown("---")

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("▶ DÉMARRER", use_container_width=True):
            plc.start()
    with col_b:
        if st.button("⏹ ARRÊTER", use_container_width=True):
            plc.stop()

    if plc.mode == PLCMode.FAULT:
        if st.button("🔄 RESET FAULT", use_container_width=True):
            plc.reset_fault()

    mode_colors = {"RUN": "🟢", "STOP": "⚫", "FAULT": "🔴"}
    st.markdown(f"**Mode :** {mode_colors.get(plc.mode, '⚪')} `{plc.mode}`")
    st.markdown("---")

    # EMS
    st.markdown("### ⚙️ Stratégie EMS")
    ems_mode = st.radio("Mode EMS", ["AUTO", "MANUEL"], index=0 if plc.mode_ems == "AUTO" else 1)
    plc.mode_ems = ems_mode

    if ems_mode == "MANUEL":
        p_batt_man = st.slider(
            "Puissance batterie (kW)",
            -int(Config.batterie.PUISSANCE_MAX_DECHARGE),
            int(Config.batterie.PUISSANCE_MAX_CHARGE),
            0, step=5
        )
        plc.puissance_batt_manuelle = float(p_batt_man)
        st.caption("+ = charge  |  - = décharge")

    st.markdown("---")
    st.markdown("### ☁️ Conditions météo")
    nuage = st.slider("Couverture nuageuse (%)", 0, 100, 0, step=5)
    plc.set_tag("NUAGE_FACTOR", 1.0 - nuage / 100.0)
    st.caption(f"Facteur irradiance : {1.0 - nuage/100.0:.2f}")

    st.markdown("---")
    st.markdown("### 🔔 Alarmes")
    if plc.alarm.unacked_count > 0:
        if st.button(f"✅ ACK TOUTES ({plc.alarm.unacked_count})", use_container_width=True):
            plc.alarm.ack_all()

    st.markdown("---")
    auto_refresh = st.checkbox("⏱ Auto-refresh (1s)", value=False)
    nb_cycles = st.number_input("Cycles par refresh", 1, 20, 1)

# ────────────────────────────────────────
# Exécution cycles
# ────────────────────────────────────────
if auto_refresh or st.button("⚡ CYCLE PLC MANUEL"):
    for _ in range(nb_cycles):
        plc.scan()
    st.rerun()

# ────────────────────────────────────────
# HEADER
# ────────────────────────────────────────
st.markdown("#  SCADA — MICROGRID ÉNERGIES RENOUVELABLES")
st.markdown(
    f"**Scans :** `{plc.scan_count}` | "
    f"**Dernière durée :** `{plc.last_scan_duration_ms:.1f} ms` | "
    f"**Historian :** `{plc.hist.count():,} pts` | "
    f"**Heure simulée :** `{plc.pv.heure_simulee:.1f}h`"
)
st.markdown("---")

# ────────────────────────────────────────
# MÉTRIQUES PRINCIPALES — 2 rangées
# ────────────────────────────────────────
snap = plc.snapshot

row1 = st.columns(5)
row1[0].metric("☀️ PV",       f"{snap['P_PV']:.1f} kW",      f"☀ {snap['IRRADIANCE']:.0f} W/m²")
row1[1].metric("💨 Éolien",   f"{snap['P_EOLIEN']:.1f} kW",  f"🌬 {snap['VITESSE_VENT']:.1f} m/s")
row1[2].metric("🔋 Batterie", f"{snap['P_BATTERIE']:.1f} kW", f"SoC {snap['SOC']:.0f}%")
row1[3].metric("🏭 Charge",   f"{snap['P_CHARGE']:.1f} kW")
row1[4].metric("🌐 Réseau",   f"{snap['P_RESEAU']:.1f} kW",  "import +" if snap['P_RESEAU'] > 0 else "export ▼")

row2 = st.columns(5)
row2[0].metric("📊 Taux ER",    f"{snap['TAUX_ER']:.0f} %")
row2[1].metric("🌡 T° module",  f"{snap['TEMP_MODULE']:.1f} °C")
row2[2].metric("🌡 T° batterie",f"{snap['TEMP_BATTERIE']:.1f} °C",
               delta=f"État: {snap['ETAT_BATT']}")
row2[3].metric("⚡ E. PV",      f"{snap['ENERGIE_PV']:.2f} kWh")
row2[4].metric("💨 E. Éolien",  f"{snap['ENERGIE_EOLIEN']:.2f} kWh")

st.markdown("---")

# ────────────────────────────────────────
# SYNOPTIQUE
# ────────────────────────────────────────
st.markdown("### 🗺 Synoptique Microgrid")
svg = draw_synoptic(
    p_pv=snap["P_PV"], p_eolien=snap["P_EOLIEN"],
    soc=snap["SOC"], p_batterie=snap["P_BATTERIE"],
    p_charge=snap["P_CHARGE"], p_reseau=snap["P_RESEAU"],
    vitesse_vent=snap["VITESSE_VENT"], taux_er=snap["TAUX_ER"],
    mode=plc.mode, etat_batt=str(snap["ETAT_BATT"])
)
st.components.v1.html(svg, height=300)
st.markdown("---")

# ────────────────────────────────────────
# GRAPHIQUES TEMPS RÉEL
# ────────────────────────────────────────
st.markdown("### 📈 Tendances process")
df = plc.hist.get_last_n(300)

if not df.empty:
    tab1, tab2, tab3, tab4 = st.tabs([
        "Bilan énergie", "Batterie & SoC", "Réseau & Qualité", "Météo"
    ])

    with tab1:
        fig = go.Figure()
        if "puissance_pv" in df.columns:
            fig.add_trace(go.Scatter(x=df["ts"], y=df["puissance_pv"],
                name="PV (kW)", line=dict(color="#d29922", width=2), stackgroup="gen"))
        if "puissance_eolien" in df.columns:
            fig.add_trace(go.Scatter(x=df["ts"], y=df["puissance_eolien"],
                name="Éolien (kW)", line=dict(color="#58a6ff", width=2), stackgroup="gen"))
        if "puissance_charge" in df.columns:
            fig.add_trace(go.Scatter(x=df["ts"], y=df["puissance_charge"],
                name="Charge (kW)", line=dict(color="#ff7b72", width=2, dash="dash")))
        fig.update_layout(template="plotly_dark", height=320,
                          margin=dict(t=20,b=20), showlegend=True,
                          yaxis_title="Puissance (kW)")
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        fig2 = make_subplots(specs=[[{"secondary_y": True}]])
        if "soc" in df.columns:
            fig2.add_trace(go.Scatter(x=df["ts"], y=df["soc"],
                name="SoC (%)", line=dict(color="#3fb950", width=2)),
                secondary_y=False)
            fig2.add_hline(y=Config.batterie.SOC_MIN * 100, line_dash="dot",
                           line_color="#f44336", annotation_text="SoC min")
            fig2.add_hline(y=Config.batterie.SOC_MAX * 100, line_dash="dot",
                           line_color="#d29922", annotation_text="SoC max")
        if "puissance_batterie" in df.columns:
            fig2.add_trace(go.Scatter(x=df["ts"], y=df["puissance_batterie"],
                name="P batterie (kW)", line=dict(color="#f0883e", width=1.5)),
                secondary_y=True)
        fig2.update_yaxes(title_text="SoC (%)", secondary_y=False)
        fig2.update_yaxes(title_text="Puissance (kW)", secondary_y=True)
        fig2.update_layout(template="plotly_dark", height=300, margin=dict(t=20,b=20))
        st.plotly_chart(fig2, use_container_width=True)

    with tab3:
        fig3 = make_subplots(rows=2, cols=1, shared_xaxes=True,
                             subplot_titles=("Tension réseau (V)", "Fréquence réseau (Hz)"))
        if "tension_reseau" in df.columns:
            fig3.add_trace(go.Scatter(x=df["ts"], y=df["tension_reseau"],
                name="Tension", line=dict(color="#58a6ff")), row=1, col=1)
            fig3.add_hline(y=Config.alarms.TENSION_BASSE, line_dash="dash",
                           line_color="#f44336", row=1, col=1)
            fig3.add_hline(y=Config.alarms.TENSION_HAUTE, line_dash="dash",
                           line_color="#f44336", row=1, col=1)
        if "frequence_reseau" in df.columns:
            fig3.add_trace(go.Scatter(x=df["ts"], y=df["frequence_reseau"],
                name="Fréquence", line=dict(color="#3fb950")), row=2, col=1)
            fig3.add_hline(y=Config.alarms.FREQUENCE_BASSE, line_dash="dash",
                           line_color="#f44336", row=2, col=1)
            fig3.add_hline(y=Config.alarms.FREQUENCE_HAUTE, line_dash="dash",
                           line_color="#f44336", row=2, col=1)
        fig3.update_layout(template="plotly_dark", height=340,
                           margin=dict(t=30,b=20), showlegend=False)
        st.plotly_chart(fig3, use_container_width=True)

    with tab4:
        fig4 = make_subplots(rows=2, cols=1, shared_xaxes=True,
                             subplot_titles=("Irradiance solaire (W/m²)", "Vitesse vent (m/s)"))
        if "irradiance" in df.columns:
            fig4.add_trace(go.Scatter(x=df["ts"], y=df["irradiance"],
                name="Irradiance", line=dict(color="#d29922"),
                fill="tozeroy", fillcolor="rgba(210,153,34,0.15)"), row=1, col=1)
        if "vitesse_vent" in df.columns:
            fig4.add_trace(go.Scatter(x=df["ts"], y=df["vitesse_vent"],
                name="Vent", line=dict(color="#58a6ff")), row=2, col=1)
            fig4.add_hline(y=Config.eolien.VITESSE_DEMARRAGE, line_dash="dot",
                           line_color="#3fb950", annotation_text="v démarrage", row=2, col=1)
            fig4.add_hline(y=Config.eolien.VITESSE_COUPURE, line_dash="dash",
                           line_color="#f44336", annotation_text="v coupure", row=2, col=1)
        fig4.update_layout(template="plotly_dark", height=340,
                           margin=dict(t=30,b=20), showlegend=False)
        st.plotly_chart(fig4, use_container_width=True)

st.markdown("---")

# ────────────────────────────────────────
# KPI + DIAGNOSTICS
# ────────────────────────────────────────
kpi_col, diag_col = st.columns(2)

with kpi_col:
    st.markdown("### 📊 KPI Énergétiques (session)")
    if not df.empty:
        kpis = compute_energy_kpi(
            df,
            energie_imp=snap["ENERGIE_IMPORTEE"],
            energie_exp=snap["ENERGIE_EXPORTEE"]
        )
        for k, v in kpis.items():
            st.markdown(f"- **{k}** : `{v}`")

        # Jauge taux autosuffisance
        ta = kpis.get("Taux autosuffisance (%)", 0)
        fig_g = go.Figure(go.Indicator(
            mode="gauge+number",
            value=ta,
            title={"text": "Autosuffisance (%)"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar":  {"color": "#3fb950"},
                "steps": [
                    {"range": [0, 50],  "color": "#1a1a2e"},
                    {"range": [50, 80], "color": "#0d2b1a"},
                    {"range": [80,100], "color": "#1a3a0a"},
                ],
                "threshold": {
                    "line": {"color": "#f44336", "width": 3},
                    "thickness": 0.75, "value": 95,
                }
            }
        ))
        fig_g.update_layout(template="plotly_dark", height=220,
                             margin=dict(t=30,b=10,l=10,r=10))
        st.plotly_chart(fig_g, use_container_width=True)

with diag_col:
    st.markdown("### 🔩 Diagnostics & Prédictions")
    if not df.empty and len(df) >= 20:
        # Batterie
        pred = predict_battery(df)
        st.markdown(f"**Batterie :** {pred['statut']}")
        if pred["heures_autonomie"] is not None:
            st.markdown(f"→ Autonomie estimée : `{pred['heures_autonomie']} h`")
        st.markdown(f"→ SoC actuel : `{pred['soc_actuel']} %` | tendance `{pred['tendance_par_h']:+.2f} %/h`")

        # Cycles batterie
        st.markdown(f"→ Cycles équivalents : `{snap['CYCLES_BATT']:.1f}` | "
                    f"Temp : `{snap['TEMP_BATTERIE']:.1f} °C`")

        st.markdown("---")

        # Dérive PV
        drift = detect_solar_drift(df)
        st.markdown(f"**Performance PV :** {drift['message']}")
        if drift["derive_detectee"]:
            st.markdown(f"→ Dérive : `{drift['drift_%']:+.1f}%` — Vérifier les panneaux !")

        st.markdown("---")

        # Santé éolienne
        sante_eol = plc.eolien.etat_sante
        emoji_map = {"BON": "🟢", "SURVEILLER": "🟡", "DÉGRADÉ": "🟠", "CRITIQUE": "🔴"}
        st.markdown(f"**Éolienne :** {emoji_map.get(sante_eol, '⚪')} `{sante_eol}` | "
                    f"Usure `{plc.eolien.usure * 100:.2f}%`")
        st.markdown(f"→ Heures service : `{plc.eolien.heures_service:.1f} h`")
    else:
        st.info("Lancez des cycles PLC pour générer des données.")

st.markdown("---")

# ────────────────────────────────────────
# BILAN ENERGETIQUE (donut)
# ────────────────────────────────────────
if not df.empty and len(df) >= 5:
    st.markdown("### 🥧 Répartition production ER (session)")
    e_pv  = snap["ENERGIE_PV"]
    e_eol = snap["ENERGIE_EOLIEN"]
    e_imp = snap["ENERGIE_IMPORTEE"]
    total = e_pv + e_eol + e_imp + 0.001

    fig_pie = go.Figure(go.Pie(
        labels=["Solaire PV", "Éolien", "Réseau (import)"],
        values=[e_pv, e_eol, e_imp],
        hole=0.55,
        marker_colors=["#d29922", "#58a6ff", "#ff7b72"],
        textinfo="label+percent",
    ))
    fig_pie.update_layout(
        template="plotly_dark", height=300,
        margin=dict(t=20, b=20, l=20, r=20),
        showlegend=True,
        annotations=[{"text": f"{(e_pv+e_eol)/total*100:.0f}%<br>ER", "showarrow": False,
                       "font": {"size": 16, "color": "#3fb950"}}]
    )
    st.plotly_chart(fig_pie, use_container_width=True)
    st.markdown("---")

# ────────────────────────────────────────
# ALARMES
# ────────────────────────────────────────
st.markdown("### 🚨 Gestion des alarmes")
summary = plc.alarm.summary

ac1, ac2, ac3, ac4 = st.columns(4)
ac1.metric("💀 CRITICAL", summary.get("CRITICAL", 0))
ac2.metric("🔴 ALARM",    summary.get("ALARM", 0))
ac3.metric("🟡 WARNING",  summary.get("WARNING", 0))
ac4.metric("🔵 INFO",     summary.get("INFO", 0))

if plc.alarm.active:
    st.markdown("**Alarmes actives :**")
    for evt in sorted(plc.alarm.active, key=lambda e: e.timestamp, reverse=True):
        css = {
            "CRITICAL": "alarm-critical",
            "ALARM":    "alarm-alarm",
            "WARNING":  "alarm-warning",
            "INFO":     "alarm-info",
        }.get(evt.level, "")
        ack_str = "✅ ACK" if evt.acked else "⚠️ NON ACK"
        st.markdown(
            f'<div class="{css}">{str(evt)} — {ack_str}</div>',
            unsafe_allow_html=True
        )
else:
    st.success("✅ Aucune alarme active")

if plc.alarm.history:
    with st.expander(f"📋 Historique ({len(plc.alarm.history)} événements)"):
        for evt in reversed(plc.alarm.history[-50:]):
            st.markdown(f"- {str(evt)}")

# ────────────────────────────────────────
# AUTO-REFRESH
# ────────────────────────────────────────
if auto_refresh and plc.mode == PLCMode.RUN:
    time.sleep(1)
    st.rerun()
