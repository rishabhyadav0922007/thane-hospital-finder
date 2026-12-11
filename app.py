import html
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Thane Hospital Finder", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: #f8fafc; color: #0f172a; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 2.5rem; max-width: 1150px; }
.title { font-size: 30px; font-weight: 600; color: #0f172a; margin: 0; }
.sub { color: #64748b; font-size: 15px; margin: 4px 0 28px 0; }
.label { font-size: 12px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase;
         color: #64748b; margin: 22px 0 10px 0; }
.card { background: #fff; border: 1px solid #e2e8f0; border-radius: 10px;
        padding: 14px 16px; margin-bottom: 10px; }
.card-top { display: flex; justify-content: space-between; align-items: center; }
.name { font-weight: 600; font-size: 15px; color: #0f172a; }
.dist { font-size: 13px; color: #0f766e; font-weight: 500; }
.chips { margin-top: 8px; }
.chip { display: inline-block; font-size: 12px; padding: 2px 9px; border-radius: 999px;
        margin: 0 6px 4px 0; background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
.chip.unk { background: #fffbeb; color: #b45309; border-color: #fde68a; }
.alert { background: #fef2f2; border: 1px solid #fecaca; color: #b91c1c;
         padding: 12px 16px; border-radius: 10px; font-weight: 500; margin-bottom: 14px; }
.summary { background: #fff; border: 1px solid #e2e8f0; border-radius: 10px;
           padding: 14px 16px; margin-bottom: 8px; color: #0f172a; }
.note { color: #94a3b8; font-size: 12px; margin-top: 28px; }
div.stButton > button { background: #0f766e; color: #fff; border: 0; border-radius: 8px;
                        padding: 8px 20px; font-weight: 500; width: 100%; }
div.stButton > button:hover { background: #115e59; color: #fff; }
</style>
""", unsafe_allow_html=True)

AREAS = {  # approximate centre points
    "Thane West": (19.2183, 72.9781),
    "Kalwa": (19.2000, 72.9950),
    "Ghodbunder Road": (19.2600, 72.9700),
    "Mumbra": (19.1800, 73.0200),
}
BASE = {"Hospital_Name", "distance_km"}


@st.cache_data
def load_coords():
    df = pd.read_csv("thane_hospitals_final.csv")
    return df[["Hospital_Name", "lat", "log"]].dropna().drop_duplicates("Hospital_Name")


def card(h):
    chips = ""
    for k, v in h.items():
        if k in BASE:
            continue
        cls = "chip" if v == "Yes" else "chip unk"
        chips += f'<span class="{cls}">{html.escape(k.replace("_", " "))}: {html.escape(str(v))}</span>'
    st.markdown(
        f'<div class="card"><div class="card-top">'
        f'<span class="name">{html.escape(h["Hospital_Name"])}</span>'
        f'<span class="dist">{h["distance_km"]} km</span></div>'
        f'<div class="chips">{chips}</div></div>',
        unsafe_allow_html=True)


st.markdown('<p class="title">Thane Hospital Finder</p>', unsafe_allow_html=True)
st.markdown('<p class="sub">Describe the symptoms and find nearby hospitals that offer the required care.</p>',
            unsafe_allow_html=True)

left, right = st.columns([1, 1.6], gap="large")

with left:
    symptoms = st.text_area("Symptoms", placeholder="e.g. chest pain and breathlessness", height=110)
    area = st.selectbox("Your area", list(AREAS.keys()))
    go = st.button("Find hospitals")

with right:
    if go:
        if not symptoms.strip():
            st.warning("Please enter the symptoms.")
        else:
            lat, log = AREAS[area]
            try:
                with st.spinner("Searching..."):
                    r = requests.get("http://127.0.0.1:8000/find",
                                     params={"symptoms": symptoms, "lat": lat, "log": log}, timeout=60)
                r.raise_for_status()
                data = r.json()
            except Exception:
                st.error("Could not reach the server. Please check that the backend is running.")
                st.stop()

            if data.get("emergency"):
                st.markdown('<div class="alert">This may be an emergency. Call 108 immediately.</div>',
                            unsafe_allow_html=True)

            hosp = data.get("hospital")
            if not isinstance(hosp, dict) or "confirmed" not in hosp:
                st.warning("Could not match the symptoms to a condition. Please consult a doctor.")
            else:
                st.markdown(
                    f'<div class="summary">Possible condition: <b>{html.escape(str(data.get("disease")))}</b><br>'
                    f'Specialty needed: <b>{html.escape(str(hosp["specialty"]))}</b></div>',
                    unsafe_allow_html=True)

                st.markdown('<p class="label">Confirmed facilities</p>', unsafe_allow_html=True)
                if hosp["confirmed"]:
                    for h in hosp["confirmed"]:
                        card(h)
                else:
                    st.caption("No hospital with all required facilities confirmed.")

                st.markdown('<p class="label">Call to confirm</p>', unsafe_allow_html=True)
                if hosp["call_to_confirm"]:
                    for h in hosp["call_to_confirm"]:
                        card(h)
                else:
                    st.caption("None.")

                rows = hosp["confirmed"] + hosp["call_to_confirm"]
                if rows:
                    names = pd.DataFrame(rows)[["Hospital_Name"]]
                    pts = names.merge(load_coords(), on="Hospital_Name", how="left").dropna()
                    pts = pts.rename(columns={"log": "lon"})
                    if not pts.empty:
                        st.markdown('<p class="label">Map</p>', unsafe_allow_html=True)
                        st.map(pts[["lat", "lon"]])

            st.markdown(f'<p class="note">{html.escape(data.get("disclaimer", ""))}</p>',
                        unsafe_allow_html=True)
    else:
        st.caption("Results will appear here.")