"""
Synoptique SVG — SCADA Microgrid Énergies Renouvelables
Représentation graphique du flux d'énergie
"""


def _bar(x, y, w, h, fill, pct):
    """Barre de progression verticale (bas vers haut)."""
    filled_h = h * min(1.0, max(0.0, pct / 100.0))
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#1c2233" rx="3"/>'
        f'<rect x="{x}" y="{y + h - filled_h:.0f}" width="{w}" height="{filled_h:.0f}" fill="{fill}" rx="3"/>'
    )


def draw_synoptic(
    p_pv=0.0, p_eolien=0.0, soc=50.0, p_batterie=0.0,
    p_charge=0.0, p_reseau=0.0, vitesse_vent=0.0,
    taux_er=0.0, mode=None, etat_batt="REPOS"
):
    """Retourne un SVG synoptique microgrid ER."""

    mode_str = str(mode)
    mode_color = "#3fb950" if mode_str == "RUN" else ("#f44336" if mode_str == "FAULT" else "#8b949e")

    # Direction flèches batterie
    batt_color = "#f0883e" if p_batterie > 0 else ("#3fb950" if p_batterie < 0 else "#8b949e")
    batt_label = f"{'↑ CHARGE' if p_batterie > 0 else ('↓ DÉCHARGE' if p_batterie < 0 else 'REPOS')}"

    # Réseau : import ou export
    res_color = "#ff7b72" if p_reseau > 0 else "#3fb950"
    res_label = f"{'IMPORT' if p_reseau > 0 else 'EXPORT'}"

    soc_color = "#3fb950" if soc > 40 else ("#f0883e" if soc > 20 else "#f44336")

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 280" width="100%" height="100%">
  <defs>
    <marker id="arr" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto">
      <path d="M0,0 L8,4 L0,8 Z" fill="#58a6ff" opacity="0.8"/>
    </marker>
    <marker id="arr_g" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto">
      <path d="M0,0 L8,4 L0,8 Z" fill="#3fb950" opacity="0.8"/>
    </marker>
    <marker id="arr_r" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto">
      <path d="M0,0 L8,4 L0,8 Z" fill="#f44336" opacity="0.8"/>
    </marker>
  </defs>

  <!-- Fond -->
  <rect width="860" height="280" fill="#0d1117" rx="10"/>
  <text x="16" y="24" fill="#58a6ff" font-size="14" font-family="monospace" font-weight="bold">
    ⚡ MICROGRID — SYNOPTIQUE ÉNERGIES RENOUVELABLES
  </text>
  <circle cx="780" cy="16" r="7" fill="{mode_color}"/>
  <text x="792" y="21" fill="{mode_color}" font-size="12" font-family="monospace">{mode_str}</text>

  <!-- ═══ SOLAIRE PV ═══ -->
  <rect x="20" y="40" width="130" height="80" fill="#161b22" stroke="#d29922" stroke-width="1.5" rx="6"/>
  <text x="85" y="58" fill="#d29922" font-size="11" font-family="monospace" text-anchor="middle">☀ SOLAIRE PV</text>
  <text x="85" y="80" fill="#f0f6fc" font-size="18" font-family="monospace" text-anchor="middle" font-weight="bold">{p_pv:.1f} kW</text>
  <text x="85" y="98" fill="#8b949e" font-size="10" font-family="monospace" text-anchor="middle">RendPV ▶</text>

  <!-- ═══ ÉOLIEN ═══ -->
  <rect x="20" y="140" width="130" height="80" fill="#161b22" stroke="#58a6ff" stroke-width="1.5" rx="6"/>
  <text x="85" y="158" fill="#58a6ff" font-size="11" font-family="monospace" text-anchor="middle">💨 ÉOLIENNE</text>
  <text x="85" y="180" fill="#f0f6fc" font-size="18" font-family="monospace" text-anchor="middle" font-weight="bold">{p_eolien:.1f} kW</text>
  <text x="85" y="198" fill="#8b949e" font-size="10" font-family="monospace" text-anchor="middle">{vitesse_vent:.1f} m/s</text>

  <!-- Flèche PV → Bus AC -->
  <line x1="152" y1="80" x2="340" y2="140" stroke="#d29922" stroke-width="1.5" stroke-dasharray="4,3" marker-end="url(#arr)"/>

  <!-- Flèche Éolien → Bus AC -->
  <line x1="152" y1="180" x2="340" y2="155" stroke="#58a6ff" stroke-width="1.5" stroke-dasharray="4,3" marker-end="url(#arr)"/>

  <!-- ═══ BUS AC / BILAN ═══ -->
  <rect x="330" y="110" width="160" height="90" fill="#161b22" stroke="#30363d" stroke-width="2" rx="6"/>
  <text x="410" y="128" fill="#e6edf3" font-size="11" font-family="monospace" text-anchor="middle">🔌 BUS AC</text>
  <text x="410" y="150" fill="#3fb950" font-size="13" font-family="monospace" text-anchor="middle">ER: {p_pv + p_eolien:.1f} kW</text>
  <text x="410" y="168" fill="#ff7b72" font-size="11" font-family="monospace" text-anchor="middle">Charge: {p_charge:.1f} kW</text>
  <text x="410" y="186" fill="#58a6ff" font-size="11" font-family="monospace" text-anchor="middle">Taux ER: {taux_er:.0f}%</text>

  <!-- ═══ BATTERIE ═══ -->
  <rect x="330" y="220" width="160" height="50" fill="#161b22" stroke="{soc_color}" stroke-width="1.5" rx="6"/>
  <text x="410" y="238" fill="{soc_color}" font-size="11" font-family="monospace" text-anchor="middle">🔋 BATTERIE</text>
  {_bar(338, 242, 14, 24, soc_color, soc)}
  <text x="420" y="256" fill="#f0f6fc" font-size="12" font-family="monospace" text-anchor="middle">SoC {soc:.0f}% — {batt_label}</text>

  <!-- Flèche Bus ↔ Batterie -->
  <line x1="410" y1="200" x2="410" y2="218" stroke="{batt_color}" stroke-width="2" marker-end="url(#arr)"/>

  <!-- ═══ CHARGE RÉSEAU ═══ -->
  <rect x="590" y="90" width="130" height="70" fill="#161b22" stroke="#ff7b72" stroke-width="1.5" rx="6"/>
  <text x="655" y="108" fill="#ff7b72" font-size="11" font-family="monospace" text-anchor="middle">🏭 CHARGE</text>
  <text x="655" y="132" fill="#f0f6fc" font-size="18" font-family="monospace" text-anchor="middle" font-weight="bold">{p_charge:.1f} kW</text>

  <!-- Flèche Bus → Charge -->
  <line x1="492" y1="150" x2="588" y2="135" stroke="#ff7b72" stroke-width="1.5" stroke-dasharray="4,3" marker-end="url(#arr_r)"/>

  <!-- ═══ RÉSEAU PUBLIC ═══ -->
  <rect x="590" y="185" width="130" height="70" fill="#161b22" stroke="{res_color}" stroke-width="1.5" rx="6"/>
  <text x="655" y="203" fill="{res_color}" font-size="11" font-family="monospace" text-anchor="middle">🌐 RÉSEAU</text>
  <text x="655" y="227" fill="#f0f6fc" font-size="16" font-family="monospace" text-anchor="middle" font-weight="bold">{abs(p_reseau):.1f} kW</text>
  <text x="655" y="245" fill="{res_color}" font-size="11" font-family="monospace" text-anchor="middle">{res_label}</text>

  <!-- Flèche Bus ↔ Réseau -->
  <line x1="492" y1="158" x2="588" y2="220" stroke="{res_color}" stroke-width="1.5" stroke-dasharray="4,3" marker-end="url(#arr)"/>

</svg>'''
    return svg
