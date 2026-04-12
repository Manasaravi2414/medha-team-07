import streamlit as st
import random, sqlite3, os
from datetime import datetime
import folium
from folium.plugins import HeatMap
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px

st.set_page_config(layout="wide")

# ---------------- STYLE ---------------- #
st.markdown("""
<style>
.stButton > button {
    background: linear-gradient(90deg,#2563EB,#06B6D4);
    color:white;
    border:none;
    border-radius:10px;
    height:50px;
    font-size:16px;
}
.card {
    padding:15px;
    border-radius:12px;
    background:white;
    box-shadow:0px 4px 10px rgba(0,0,0,0.08);
    margin:10px 0;
}
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ---------------- #
col1,col2 = st.columns([1,6])
with col1:
    if os.path.exists("logo.png"):
        st.image("logo.png", width=70)
with col2:
    st.markdown("<h1 style='color:#2563EB;'>RISKNET</h1>", unsafe_allow_html=True)

# ---------------- LOGIN ---------------- #
users = {
    "admin": {"password": "admin123", "role": "admin"},
    "user": {"password": "user123", "role": "user"}
}

if "auth" not in st.session_state:
    st.session_state.auth = False

if not st.session_state.auth:
    st.subheader("Login")

    role_choice = st.selectbox("Select Role", ["user", "admin"])
    u = st.text_input("Username")
    p = st.text_input("Password", type="password")

    if st.button("Login"):
        if u in users and users[u]["password"] == p and users[u]["role"] == role_choice:
            st.session_state.auth = True
            st.session_state.role = role_choice
            st.rerun()
        else:
            st.error("Invalid credentials or role mismatch")
    st.stop()

# ---------------- ROLE BADGE ---------------- #
role_color = "#EF4444" if st.session_state.role=="admin" else "#10B981"
st.markdown(f"""
<span style='background:{role_color};
padding:6px 12px;
border-radius:8px;
color:white;
font-weight:bold;'>
{st.session_state.role.upper()} MODE
</span>
""", unsafe_allow_html=True)

# ---------------- DB ---------------- #
conn = sqlite3.connect("data.db", check_same_thread=False)
c = conn.cursor()
c.execute("CREATE TABLE IF NOT EXISTS history (time TEXT, zone INT, type TEXT, risk INT)")
conn.commit()

# ---------------- LOGIC ---------------- #
def compute_risk(t,w,tv,g):
    score = 0
    score += 30 if t>80 else 20 if t>60 else 10
    score += 25 if w>38 else 15 if w>32 else 5
    score += 25 if 17<=tv<=21 else 10
    score += 30 if g<30 else 20 if g<50 else 5
    return min(score,100)

def get_risk_type(t,g):
    if g < 30: return "Goods Shortage"
    if t > 80: return "Traffic"
    return "Accident"

def suggest(rt):
    if rt=="Goods Shortage": return "Dispatch supplies"
    if rt=="Traffic": return "Divert vehicles"
    return "Emergency response needed"

# ---------------- DATA ---------------- #
def generate():
    zones=[]
    types=["Hospital","Market","Industrial","Residential","School","Highway"]

    for i in range(10):
        t=random.randint(20,100)
        w=random.randint(25,40)
        tv=random.randint(0,23)
        g=random.randint(10,100)

        p=compute_risk(t,w,tv,g)
        rt=get_risk_type(t,g)

        zones.append({
            "id":i+1,
            "lat":17.38+random.uniform(-0.02,0.02),
            "lon":78.48+random.uniform(-0.02,0.02),
            "zone":random.choice(types),
            "prob":p,
            "traffic":t,
            "weather":w,
            "goods":g,
            "risk_type":rt,
            "notes":"Auto generated"
        })

        c.execute("INSERT INTO history VALUES (?,?,?,?)",
                  (str(datetime.now()),i+1,rt,p))

    conn.commit()
    return zones

if "zones" not in st.session_state:
    st.session_state.zones = generate()

zones = st.session_state.zones
df = pd.DataFrame(zones)

# ---------------- SIDEBAR ROLE INFO ---------------- #
st.sidebar.markdown("### 🔐 Access Level")

if st.session_state.role=="admin":
    st.sidebar.success("Admin: Full control")
else:
    st.sidebar.info("User: View only")
    st.sidebar.warning("Admin controls disabled")

# ---------------- ADMIN PANEL ---------------- #
if st.session_state.role=="admin":
    st.sidebar.header("Admin Controls")

    if st.sidebar.button("Auto Generate"):
        st.session_state.zones = generate()

    st.sidebar.subheader("Add New Zone")

    zone_type = st.sidebar.selectbox("Zone Type",
        ["Hospital","Market","Industrial","Residential","School","Highway"])

    risk_type_manual = st.sidebar.selectbox("Risk Type",
        ["Auto Detect","Traffic","Accident","Goods Shortage"])

    t = st.sidebar.slider("Traffic",0,100,50)
    w = st.sidebar.slider("Weather",20,50,30)
    tv = st.sidebar.slider("Time",0,23,12)
    g = st.sidebar.slider("Goods",0,100,50)

    notes = st.sidebar.text_input("Admin Notes")

    if st.sidebar.button("Add Zone"):
        p = compute_risk(t,w,tv,g)
        rt = get_risk_type(t,g) if risk_type_manual=="Auto Detect" else risk_type_manual

        st.session_state.zones.append({
            "id": len(st.session_state.zones)+1,
            "lat":17.38+random.uniform(-0.02,0.02),
            "lon":78.48+random.uniform(-0.02,0.02),
            "zone":zone_type,
            "prob":p,
            "traffic":t,
            "weather":w,
            "goods":g,
            "risk_type":rt,
            "notes":notes
        })

        st.success("Zone Added")

# ---------------- NAV ---------------- #
if "page" not in st.session_state:
    st.session_state.page="Map"

st.markdown("### Navigation")
c1,c2,c3,c4 = st.columns(4)

if c1.button("🗺 Map", use_container_width=True):
    st.session_state.page="Map"
if c2.button("📊 Dashboard", use_container_width=True):
    st.session_state.page="Dashboard"
if c3.button("📋 All Zones", use_container_width=True):
    st.session_state.page="All"
if c4.button("📜 History", use_container_width=True):
    st.session_state.page="History"

# ---------------- MAP ---------------- #
if st.session_state.page=="Map":
    m=folium.Map(location=[17.38,78.48],zoom_start=13)

    for z in zones:
        folium.CircleMarker(
            [z["lat"],z["lon"]],
            radius=8,
            color="red" if z["prob"]>70 else "green",
            fill=True,
            popup=f"""
            Zone {z['id']}<br>
            Risk: {z['prob']}%<br>
            Type: {z['risk_type']}<br>
            Notes: {z.get('notes','')}<br>
            💡 {suggest(z['risk_type'])}
            """
        ).add_to(m)

    HeatMap([[z["lat"],z["lon"],z["prob"]/100] for z in zones]).add_to(m)
    components.html(m._repr_html_(), height=500)

# ---------------- DASHBOARD ---------------- #
elif st.session_state.page=="Dashboard":

    st.subheader("📊 Dashboard")

    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Zones", len(df))
    c2.metric("Avg Risk", int(df["prob"].mean()))
    c3.metric("High Risk", len(df[df["prob"]>70]))
    c4.metric("Low Risk", len(df[df["prob"]<=70]))

    st.plotly_chart(px.bar(df,x="id",y="prob",color="prob",
                           color_continuous_scale="RdYlGn_r"),
                    use_container_width=True)

    for z in zones:
        st.markdown(f"""
        <div class='card'>
        Zone {z['id']} - {z['zone']}<br>
        Risk: {z['prob']}%<br>
        Type: {z['risk_type']}<br>
        Notes: {z.get('notes','')}<br>
        💡 {suggest(z['risk_type'])}
        </div>
        """, unsafe_allow_html=True)

# ---------------- ALL ---------------- #
elif st.session_state.page=="All":
    st.dataframe(df, use_container_width=True)

# ---------------- HISTORY ---------------- #
elif st.session_state.page=="History":

    if st.session_state.role!="admin":
        st.error("🔒 Access Denied")
    else:
        data=c.execute("SELECT * FROM history").fetchall()
        st.dataframe(pd.DataFrame(data,
                     columns=["time","zone","type","risk"]).tail(50))