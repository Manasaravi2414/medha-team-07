import streamlit as st
import folium
from folium.plugins import HeatMap
from streamlit.components.v1 import html
from core.propagation import propagate_risk
from core.ml_model import train_model, predict_risk
import random
import time
from PIL import Image
import os

st.set_page_config(page_title="RISKNET", layout="wide")

# ---------------- 🎨 UI ---------------- #
st.markdown("""
<style>
body {
    background: linear-gradient(to right, #eef2f3, #ffffff);
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #1e1e2f;
}
section[data-testid="stSidebar"] * {
    color: white !important;
}

/* Cards */
.card {
    padding: 12px;
    border-radius: 10px;
    margin: 8px 0;
    color: white;
}

/* Risk colors */
.high { background: #ff4b4b; }
.medium { background: #ffa500; }
.low { background: #28a745; }

</style>
""", unsafe_allow_html=True)

# ---------------- HEADER (BALANCED) ---------------- #
col1, col2 = st.columns([1.5, 4])

with col1:
    if os.path.exists("logo.png"):
        st.image("logo.png", width=110)

with col2:
    st.markdown("""
    <div style="
        margin-top:10px;
        padding:10px;
        border-radius:10px;
        background: linear-gradient(90deg, #ff4b4b, #ff7b7b);
        color:white;
    ">
        <h2 style="margin:0;">RISKNET</h2>
        <p style="margin:0; font-size:14px;">AI-Based Urban Risk Intelligence System</p>
    </div>
    """, unsafe_allow_html=True)

# ---------------- SIDEBAR ---------------- #
st.sidebar.header("⚙ Controls")

auto = st.sidebar.checkbox("Auto Mode", True)

if auto:
    t = random.randint(0, 23)
    traffic = random.randint(10, 100)
    weather = random.randint(1, 5)

    st.sidebar.write("🤖 Auto Generated")
    st.sidebar.write(f"Time: {t}")
    st.sidebar.write(f"Traffic: {traffic}")
    st.sidebar.write(f"Weather: {weather}")
else:
    t = st.sidebar.slider("Time", 0, 23, 12)
    traffic = st.sidebar.slider("Traffic", 0, 100, 50)
    weather = st.sidebar.slider("Weather", 1, 5, 3)

# ---------------- MODEL ---------------- #
model = train_model()

# ---------------- FUNCTIONS ---------------- #
def risk_level(r):
    return "High" if r > 0.75 else "Medium" if r > 0.5 else "Low"

def risk_type(r, z):
    if z == "Industrial" and r > 0.6:
        return "Accident Risk"
    if z == "Hospital" and r > 0.5:
        return "Emergency Delay"
    if z == "Market" and r > 0.5:
        return "Traffic Congestion"
    if z == "Residential" and r > 0.4:
        return "Goods Shortage"
    return "Normal"

# ---------------- DATA ---------------- #
zones = []
types = ["Hospital", "Market", "Industrial", "Residential"]

for i in range(20):
    zones.append({
        "id": i+1,
        "lat": 17.3850 + random.uniform(-0.02, 0.02),
        "lon": 78.4867 + random.uniform(-0.02, 0.02),
        "type": random.choice(types)
    })

# ---------------- ML ---------------- #
for z in zones:
    tr = max(0, min(100, traffic + random.randint(-20, 20)))
    we = max(1, min(5, weather + random.randint(-1, 1)))
    ti = max(0, min(23, t + random.randint(-2, 2)))

    z["risk"] = predict_risk(model, tr, we, ti)
    z["risk"] = max(0, min(1, z["risk"]))

    z["level"] = risk_level(z["risk"])
    z["rtype"] = risk_type(z["risk"], z["type"])
    z["prob"] = int(z["risk"] * 100)

zones = sorted(zones, key=lambda x: x["risk"], reverse=True)

# ---------------- TABS ---------------- #
tab1, tab2 = st.tabs(["🗺 Map View", "📊 Dashboard"])

# ---------------- MAP ---------------- #
with tab1:
    m = folium.Map(location=[17.3850, 78.4867], zoom_start=13)

    HeatMap([[z["lat"], z["lon"], z["risk"]] for z in zones]).add_to(m)

    for z in zones:
        color = "red" if z["level"]=="High" else "orange" if z["level"]=="Medium" else "green"

        folium.CircleMarker(
            [z["lat"], z["lon"]],
            radius=5 + z["risk"]*8,
            popup=f"{z['type']} | {z['rtype']} ({z['prob']}%)",
            color=color,
            fill=True
        ).add_to(m)

    html(m._repr_html_(), height=500)

# ---------------- DASHBOARD ---------------- #
with tab2:
    st.subheader("📊 Risk Overview")

    cols = st.columns(2)

    for i, z in enumerate(zones[:10]):
        color_class = "high" if z["level"]=="High" else "medium" if z["level"]=="Medium" else "low"

        with cols[i % 2]:
            st.markdown(f"""
            <div class='card {color_class}'>
            <b>Zone {z['id']}</b><br>
            📍 {z['type']}<br>
            ⚠ {z['rtype']}<br>
            🔥 {z['prob']}%
            </div>
            """, unsafe_allow_html=True)

            st.progress(z["risk"])

# ---------------- ALERTS ---------------- #
st.subheader("🚨 Live Alerts")

for z in zones[:3]:
    if z["level"] == "High":
        st.error(f"Zone {z['id']} → {z['rtype']} ({z['prob']}%)")

# ---------------- LIVE ---------------- #
if "run" not in st.session_state:
    st.session_state.run = False

if st.sidebar.button("Start Live"):
    st.session_state.run = True

if st.sidebar.button("Stop"):
    st.session_state.run = False

if st.session_state.run:
    time.sleep(2)
    st.rerun()