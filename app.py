"""
app.py — ResQNet AI: Community-Centered Multi-Sensor Platform for Disaster Resilience.
Run locally with: streamlit run app.py
NOTE: All data in this prototype is SIMULATED and ANONYMIZED for Ideathon demonstration.
"""

import uuid
from datetime import datetime, timedelta
import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium

from database import (
    init_db,
    load_observations,
    load_shelters,
    load_volunteers,
    load_recovery_logs,
    add_observation,
    update_verification_status,
    bulk_update_zone_status,
    reset_demo_database,
)
from ai_engine import (
    run_dbscan_clustering,
    score_clusters,
    SOURCE_LABELS,
    SOURCE_TRUST_WEIGHTS,
)
from sms_parser import parse_offline_sms

# Page configuration
st.set_page_config(
    page_title="ResQNet AI — Disaster Resilience Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize database with simulated data
init_db()

# Custom subtle CSS for clean dashboard polish
st.markdown("""
<style>
    .priority-high {background-color: #FEF2F2; border-left: 5px solid #DC2626; padding: 12px; border-radius: 6px; margin-bottom: 10px;}
    .priority-medium {background-color: #FFFBEB; border-left: 5px solid #D97706; padding: 12px; border-radius: 6px; margin-bottom: 10px;}
    .priority-low {background-color: #F0FDFA; border-left: 5px solid #0D9488; padding: 12px; border-radius: 6px; margin-bottom: 10px;}
    .banner-box {background-color: #0F2537; color: white; padding: 16px 20px; border-radius: 8px; margin-bottom: 16px;}
</style>
""", unsafe_allow_html=True)

# Top Header Banner
st.markdown("""
<div class="banner-box">
    <h2 style="margin:0; color:white;">🛡️ ResQNet AI — Community-Centered Disaster Resilience Platform</h2>
    <p style="margin:4px 0 0 0; color:#CBD5E1; font-size:14px;">
        Decision-Support Prototype  |  Simulated Scenario: Regional Flash Flood & Landslide  |  Human-in-the-Loop Verification
    </p>
</div>
""", unsafe_allow_html=True)

# Load live data from SQLite
raw_df = load_observations()
shelters_df = load_shelters()
volunteers_df = load_volunteers()
recovery_df = load_recovery_logs()

# ==================== SIDEBAR CONTROLS ====================
with st.sidebar:
    st.header("🎛️ Operational Filters")

    all_sources = list(SOURCE_LABELS.keys())
    selected_sources = st.multiselect(
        "Sensor & Report Sources",
        options=all_sources,
        default=all_sources,
        format_func=lambda x: SOURCE_LABELS[x],
    )

    min_conf = st.slider("Minimum Confidence Score", 0.0, 1.0, 0.30, 0.05)
    max_hours = st.slider("Time Window (Past Hours)", 1, 24, 6)

    status_filter = st.multiselect(
        "Verification Status",
        options=["Pending", "Verified", "Rejected"],
        default=["Pending", "Verified"],
    )

    st.divider()
    st.subheader("⚙️ DBSCAN AI Parameters")
    eps_km = st.slider("Cluster Radius (km)", 0.2, 1.5, 0.55, 0.05)
    min_samples = st.slider("Min Reports per Zone", 2, 5, 2)

    st.divider()
    if st.button("🔄 Reset Simulated Demo Data", use_container_width=True):
        reset_demo_database()
        st.success("Simulated dataset restored!")
        st.rerun()

# Apply filters
cutoff_dt = datetime.now() - timedelta(hours=max_hours)
filtered_df = raw_df.copy()
filtered_df["dt"] = pd.to_datetime(filtered_df["timestamp"])
filtered_df = filtered_df[
    (filtered_df["source"].isin(selected_sources)) &
    (filtered_df["confidence"] >= min_conf) &
    (filtered_df["dt"] >= cutoff_dt) &
    (filtered_df["verification_status"].isin(status_filter))
].drop(columns=["dt"])

# Run AI Clustering & Priority Scoring
clustered_df = run_dbscan_clustering(filtered_df, eps_km=eps_km, min_samples=min_samples)
zone_scores_df = score_clusters(clustered_df)

# ==================== MAIN NAVIGATION TABS ====================
tab_response, tab_prep, tab_recovery, tab_ingest, tab_limits = st.tabs([
    "🚨 During Disaster: Response Map",
    "🗺️ Before Disaster: Preparedness",
    "🏗️ After Disaster: Recovery",
    "📲 Live Alert & Offline SMS Sim",
    "⚖️ Limitations & Ethics"
])

# ==========================================================
# TAB 1: DURING DISASTER — RESPONSE MAP & EXPLAINABLE AI
# ==========================================================
with tab_response:
    # KPI Row
    c1, c2, c3, c4 = st.columns(4)
    high_cnt = int((zone_scores_df["priority_level"] == "High").sum()) if not zone_scores_df.empty else 0
    noise_cnt = int((clustered_df["cluster_id"] == -1).sum()) if not clustered_df.empty else 0
    verified_obs = int((filtered_df["verification_status"] == "Verified").sum())

    c1.metric("Active Observations", len(filtered_df))
    c2.metric("High-Priority Zones", high_cnt)
    c3.metric("Verified Field Reports", verified_obs)
    c4.metric("Noise / Stray Pings Filtered", noise_cnt)

    map_col, panel_col = st.columns([1.65, 1.0])

    with map_col:
        st.subheader("Interactive Multi-Sensor Priority Map")
        m = folium.Map(location=[10.840, 78.695], zoom_start=13, tiles="CartoDB positron")

        # Plot Priority Zone Circles
        if not zone_scores_df.empty:
            for _, z in zone_scores_df.iterrows():
                color = "#DC2626" if z["priority_level"] == "High" else (
                    "#D97706" if z["priority_level"] == "Medium" else "#0D9488"
                )
                folium.Circle(
                    location=[z["center_lat"], z["center_lon"]],
                    radius=eps_km * 1000,
                    color=color,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.22,
                    popup=folium.Popup(
                        f"<b>{z['zone']} — {z['priority_level']} Priority ({z['priority_score']}/100)</b><br>"
                        f"Sources: {z['sources_list']}<br>"
                        f"Reasons: {z['explainable_reasons']}",
                        max_width=320,
                    ),
                    tooltip=f"{z['zone']}: {z['priority_level']} ({z['priority_score']})",
                ).add_to(m)

        # Plot Individual Sensor Observations
        src_colors = {
            "thermal_drone": "red",
            "acoustic": "orange",
            "radar": "purple",
            "satellite": "darkblue",
            "responder": "darkred",
            "community": "blue",
            "offline_sms": "cadetblue",
        }
        for _, obs in clustered_df.iterrows():
            is_noise = obs["cluster_id"] == -1
            pin_color = "gray" if is_noise else src_colors.get(obs["source"], "blue")
            folium.CircleMarker(
                location=[obs["latitude"], obs["longitude"]],
                radius=6,
                color=pin_color,
                fill=True,
                fill_opacity=0.85,
                popup=folium.Popup(
                    f"<b>{obs['obs_id']} ({SOURCE_LABELS.get(obs['source'], obs['source'])})</b><br>"
                    f"{obs['description']}<br>"
                    f"Confidence: {int(obs['confidence']*100)}% | Status: {obs['verification_status']}<br>"
                    f"Cluster: {'Noise (-1)' if is_noise else obs['zone']}",
                    max_width=280,
                ),
            ).add_to(m)

        # Plot Safe Shelters (Green)
        for _, sh in shelters_df.iterrows():
            folium.Marker(
                location=[sh["latitude"], sh["longitude"]],
                popup=f"<b>Safe Shelter: {sh['name']}</b><br>Occupancy: {sh['occupied']}/{sh['capacity']} ({sh['status']})",
                tooltip=f"Shelter: {sh['name']}",
                icon=folium.Icon(color="green", icon="home", prefix="fa"),
            ).add_to(m)

        # Sample Evacuation Route Line (Zone A -> Shelter 1)
        folium.PolyLine(
            locations=[[10.8505, 78.6930], [10.8540, 78.6890], [10.8580, 78.6850]],
            color="#2563EB",
            weight=4,
            dash_array="8",
            tooltip="Primary Evacuation Route Alpha (Zone A → SH-01)",
        ).add_to(m)

        st_folium(m, width=None, height=520, returned_objects=[])

    with panel_col:
        st.subheader("Explainable AI Priority Queue")
        if zone_scores_df.empty:
            st.info("No active clusters match the current filters.")
        else:
            for _, z in zone_scores_df.iterrows():
                css_cls = (
                    "priority-high" if z["priority_level"] == "High"
                    else "priority-medium" if z["priority_level"] == "Medium"
                    else "priority-low"
                )
                st.markdown(f"""
                <div class="{css_cls}">
                    <b>{z['zone']} — {z['priority_level'].upper()} PRIORITY ({z['priority_score']}/100)</b><br>
                    <small><b>Sources ({z['unique_sources']}):</b> {z['sources_list']}</small><br>
                    <small><b>Why flagged:</b> {z['explainable_reasons']}</small><br>
                    <small><b>Reports:</b> {z['report_count']} total | {z['verified_count']} Verified | {z['pending_count']} Pending</small>
                </div>
                """, unsafe_allow_html=True)

                b1, b2 = st.columns(2)
                if b1.button(f"✅ Verify {z['zone']}", key=f"ver_{z['cluster_id']}", use_container_width=True):
                    bulk_update_zone_status(z["obs_ids"], "Verified")
                    st.toast(f"{z['zone']} marked as Verified for rescue dispatch.")
                    st.rerun()
                if b2.button(f"❌ Reject {z['zone']}", key=f"rej_{z['cluster_id']}", use_container_width=True):
                    bulk_update_zone_status(z["obs_ids"], "Rejected")
                    st.toast(f"{z['zone']} rejected as false alarm.")
                    st.rerun()

    st.divider()
    st.subheader("📋 Human-in-the-Loop Observation Verification Log")
    if not clustered_df.empty:
        col_sel, col_act = st.columns([2, 1])
        with col_sel:
            selected_obs = st.selectbox(
                "Select Observation ID to Update Status",
                options=clustered_df["obs_id"].tolist(),
                format_func=lambda oid: f"{oid} — {clustered_df.loc[clustered_df['obs_id']==oid, 'zone'].values[0]} ({clustered_df.loc[clustered_df['obs_id']==oid, 'verification_status'].values[0]})"
            )
        with col_act:
            new_stat = st.selectbox("New Status", ["Pending", "Verified", "Rejected"])
            if st.button("Update Observation Status", use_container_width=True):
                update_verification_status(selected_obs, new_stat)
                st.success(f"Updated {selected_obs} to {new_stat}")
                st.rerun()

        st.dataframe(
            clustered_df[["obs_id", "zone", "cluster_id", "source", "description", "confidence", "timestamp", "verification_status"]],
            use_container_width=True,
            hide_index=True,
        )

# ==========================================================
# TAB 2: BEFORE DISASTER — PREPAREDNESS
# ==========================================================
with tab_prep:
    st.subheader("Community Preparedness & Disaster-Resistance Hub")
    st.write("Before a hazard hits, residents and ward coordinators use this module to inspect safe shelters, volunteer availability, and offline emergency instructions.")

    p1, p2 = st.columns(2)
    with p1:
        st.markdown("#### 🏠 Safe Shelters & Capacity")
        st.dataframe(shelters_df, use_container_width=True, hide_index=True)

        st.markdown("#### 📞 Emergency Helpline Quick-Card (Offline Printable)")
        st.info(
            "**National Emergency:** 112  |  **NDMA / State Disaster Control:** 1070  |  **District Control:** 1077\n\n"
            "**Offline SMS Format (No Internet Needed):**\n"
            "`ZONE-A FLOOD <short message>` → Send to Local Ward SMS Gateway"
        )

    with p2:
        st.markdown("#### 🤝 Registered Trained Local Volunteers")
        st.dataframe(volunteers_df, use_container_width=True, hide_index=True)

        st.markdown("#### 🛡️ Non-Tech Community Readiness Checklist")
        st.markdown("""
        - Pre-downloaded / printed ward evacuation map posted at local panchayat & schools.
        - Designated safe meeting points on higher ground (Zone A → Community Center SH-01).
        - Offline SMS / whistle alert protocol practiced during pre-monsoon drills.
        """)

# ==========================================================
# TAB 3: AFTER DISASTER — RECOVERY
# ==========================================================
with tab_recovery:
    st.subheader("Post-Disaster Damage Assessment & Recovery Tracker")
    st.write("Tracks verified road closures, relief supply dispatches, and restoration priorities once immediate rescue stabilizes.")
    st.dataframe(recovery_df, use_container_width=True, hide_index=True)

    verified_only = raw_df[raw_df["verification_status"] == "Verified"]
    st.markdown(f"#### ✅ Confirmed Field Damage & Incident Records ({len(verified_only)} Verified)")
    if verified_only.empty:
        st.info("No verified records yet. Verify a zone or observation in the Response Map tab.")
    else:
        st.dataframe(
            verified_only[["obs_id", "zone", "source", "description", "timestamp"]],
            use_container_width=True,
            hide_index=True,
        )

# ==========================================================
# TAB 4: LIVE ALERT & OFFLINE SMS SIMULATOR
# ==========================================================
with tab_ingest:
    st.subheader("📲 Live Demo: Simulate Incoming Sensor or Offline SMS Report")
    st.write("Use this during your Ideathon pitch to show how DBSCAN and the Explainable Priority Score recalculate in real time.")

    sim_col1, sim_col2 = st.columns(2)

    with sim_col1:
        st.markdown("#### 1. Offline SMS Gateway Simulator (No Internet Mode)")
        sms_input = st.text_input(
            "Type a compact SMS alert",
            value="ZONE-B LANDSLIDE 10.8283 78.6815 Large boulders blocking east road",
        )
        if st.button("📨 Ingest Offline SMS", use_container_width=True):
            try:
                parsed = parse_offline_sms(sms_input)
                add_observation(
                    parsed["obs_id"], parsed["disaster_id"], parsed["zone"],
                    parsed["latitude"], parsed["longitude"], parsed["source"],
                    parsed["description"], parsed["confidence"], parsed["verification_status"]
                )
                st.success(f"SMS parsed and added as {parsed['obs_id']} in {parsed['zone']}! Switch to Response Map to see updated score.")
            except ValueError as err:
                st.error(str(err))

    with sim_col2:
        st.markdown("#### 2. Multi-Sensor / Responder Report Simulator")
        with st.form("sensor_form"):
            zone_choice = st.selectbox("Target Zone", ["Zone A", "Zone B", "Zone C", "Zone D"])
            src_choice = st.selectbox("Source Type", list(SOURCE_LABELS.keys()), format_func=lambda x: SOURCE_LABELS[x])
            conf_choice = st.slider("Sensor / Report Confidence", 0.30, 1.00, 0.85, 0.05)
            desc_choice = st.text_input("Observation Description", value="Drone-04: Secondary thermal anomaly detected near flooded junction")
            submitted = st.form_submit_button("➕ Add Simulated Observation", use_container_width=True)
            if submitted:
                zone_centers = {
                    "Zone A": (10.8506, 78.6931),
                    "Zone B": (10.8281, 78.6812),
                    "Zone C": (10.8386, 78.7121),
                    "Zone D": (10.8121, 78.7051),
                }
                lat, lon = zone_centers[zone_choice]
                new_id = f"OBS-{str(uuid.uuid4())[:4].upper()}"
                add_observation(new_id, "FL-2026-01", zone_choice, lat, lon, src_choice, desc_choice, conf_choice, "Pending")
                st.success(f"Added {new_id} ({SOURCE_LABELS[src_choice]}) to {zone_choice}!")

# ==========================================================
# TAB 5: LIMITATIONS & ETHICS
# ==========================================================
with tab_limits:
    st.subheader("⚖️ Prototype Limitations, Safety & Legal Boundaries")
    st.warning(
        "**Important Disclosure:** All sensor feeds, coordinates, volunteer names, and incident reports in this "
        "prototype are **100% simulated and anonymized** for Ideathon demonstration purposes."
    )

    st.markdown("""
    ### Operational & Legal Guardrails
    1. **Decision-Support Only:** ResQNet AI assists trained disaster responders; it is **not** an autonomous rescue or survivor-confirmation system.
    2. **Mandatory Human Verification:** AI priority scores indicate *where to investigate first*. Authorized field teams must verify every location before dispatching full rescue assets.
    3. **DGCA Drone Compliance:** Any real-world integration of aerial thermal drones must strictly comply with **DGCA Drone Rules (India)**, airspace permissions, and local emergency protocols.
    4. **Privacy & Data Governance:** Any future mobile-network or telecom location feeds must originate strictly from authorized emergency authorities under applicable legal privacy safeguards.
    5. **Anti-Spam & Offline Constraints:** Unverified crowdsourced reports carry lower trust weights and diminishing returns under deduplication so panic rumors cannot hijack rescue resources.

    ### Trust Weight Reference Table (Explainable AI Transparency)
    """)

    trust_df = pd.DataFrame([
        {"Source": SOURCE_LABELS[k], "Trust Weight": v}
        for k, v in SOURCE_TRUST_WEIGHTS.items()
    ])
    st.table(trust_df)
