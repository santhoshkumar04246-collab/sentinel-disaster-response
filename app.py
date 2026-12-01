import csv
import io
import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from datetime import datetime, timezone

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Sentinel | Response Operations", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--bg:#07111c;--panel:#0c1b29;--line:#1a3143;--cyan:#54d7e7;--muted:#88a0b3;--white:#eaf4fa;--red:#ff6376}
.stApp{background:var(--bg);color:var(--white);font-family:Manrope, sans-serif}.block-container{padding-top:1.4rem;max-width:1500px}
[data-testid="stSidebar"]{background:#091724;border-right:1px solid var(--line)}
h1,h2,h3{color:var(--white)!important;letter-spacing:-.035em}p,.stMarkdown{color:#b7c8d4}
.eyebrow{font:500 11px 'DM Mono';letter-spacing:.16em;color:var(--cyan);text-transform:uppercase}
.hero{padding:28px 32px;border:1px solid #214154;border-radius:16px;background:radial-gradient(ellipse at 90% 10%,#10374b 0,transparent 48%),linear-gradient(120deg,#0b1c2b,#0c1a28);margin-bottom:20px}
.hero-title{font-size:34px;font-weight:800;line-height:1.13;color:#f1f8fc;margin:8px 0}.hero-copy{color:#9fb4c4;font-size:14px;max-width:690px}
.stat{background:linear-gradient(145deg,#102333,#0b1926);border:1px solid #1a3345;border-radius:13px;padding:19px 20px;min-height:118px}.stat-label{font:11px 'DM Mono';color:#90a8b9;letter-spacing:.08em;text-transform:uppercase}.stat-value{font-size:29px;font-weight:800;color:#eef8fc;margin-top:8px}.stat-note{font-size:11px;color:#7c99aa;margin-top:3px}
.section{border:1px solid var(--line);border-radius:13px;background:#0b1926;padding:20px 22px;margin:10px 0 16px}.tag{display:inline-block;padding:5px 9px;border:1px solid #315365;background:#102735;border-radius:99px;color:#79dce8;font:10px 'DM Mono';letter-spacing:.06em}
.alert{border-left:3px solid var(--red);background:#241923;padding:12px 15px;border-radius:7px;color:#f6c6cd}.muted{color:#88a0b3;font-size:13px}.stButton>button{border-radius:8px;border:1px solid #256173;background:#123143;color:#c9f7fb;font-weight:700}.stButton>button:hover{border-color:#54d7e7;color:white}.stDownloadButton>button{border-radius:8px}
div[data-testid="stMetric"]{background:#0c1b29;border:1px solid #1a3143;border-radius:12px;padding:14px 16px}
[data-testid="stDataFrame"]{border:1px solid #1a3143;border-radius:10px}
</style>
""", unsafe_allow_html=True)

PAGES = ["Overview", "Upload & Analysis", "Map", "Response", "Reports"]
if "findings" not in st.session_state: st.session_state.findings = []
if "analysis_meta" not in st.session_state: st.session_state.analysis_meta = None
if "location" not in st.session_state: st.session_state.location = {"label":"Location not set", "lat":None, "lon":None, "source":"Not set"}

with st.sidebar:
    st.markdown("<div class='eyebrow'>FIELD OPERATIONS / 01</div>", unsafe_allow_html=True)
    st.markdown("## ◈ Sentinel")
    st.caption("Disaster assessment & response")
    page=st.radio("Workspace", PAGES, label_visibility="collapsed")
    st.divider()
    st.markdown("<span class='tag'>DEMO MODE · NO LIVE AI</span>", unsafe_allow_html=True)
    st.caption("No GPS access. Map locations come only from your search or manual coordinates.")
    st.markdown("<div class='eyebrow'>PIPELINE STATUS</div>", unsafe_allow_html=True)
    st.caption("01 Collection  ·  02 Detection  ·  03 Damage")
    st.caption("04 Geospatial  ·  05 Priority  ·  06 Response")

def geo_features():
    feats=[]
    loc=st.session_state.location
    for row in st.session_state.findings:
        if loc["lat"] is None: continue
        # Offset demo pins slightly to avoid implying image-derived georeferencing.
        i=row["index"]
        feats.append({"type":"Feature","geometry":{"type":"Point","coordinates":[loc["lon"]+0.004*(i%3-1),loc["lat"]+0.004*(i%2)]},"properties":{"class":row["class"],"confidence":row["confidence"],"priority":row["priority"],"demo":True}})
    return {"type":"FeatureCollection","features":feats}

def run_pipeline(files, incident):
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    # Demonstration records only; no object detector or damage model is bundled.
    examples=[("Building",0.91,"High","Visible structure; damage cannot be verified"),("Road segment",0.84,"High","Access condition requires field confirmation"),("Vehicle",0.78,"Medium","Presence does not indicate occupant status"),("Building",0.72,"Medium","Visible structure; damage cannot be verified")]
    found=[]
    for i,item in enumerate(examples[:max(1,min(len(files),4))]):
        cls,conf,priority,assessment=item
        found.append({"index":i,"class":cls,"confidence":conf,"priority":priority,"damage_assessment":assessment,"bbox":"Demo box · image-relative","timestamp":now,"file":files[i]["name"] if i<len(files) else "Demo sample"})
    st.session_state.findings=found
    st.session_state.analysis_meta={"incident":incident,"files":[f["name"] for f in files],"timestamp":now,"location":st.session_state.location.copy()}

def page_header(kicker,title,copy):
    st.markdown(f"<div class='eyebrow'>{kicker}</div><h1 style='margin:.15rem 0 .3rem'>{title}</h1><p class='muted'>{copy}</p>",unsafe_allow_html=True)

def summary_cards():
    findings=st.session_state.findings
    high=sum(x["priority"]=="High" for x in findings)
    cols=st.columns(4)
    for col,label,value,note in zip(cols,["Findings","High priority","Media reviewed","Location status"],[len(findings),high,len(st.session_state.analysis_meta["files"]) if st.session_state.analysis_meta else 0,"Pinned" if st.session_state.location["lat"] is not None else "Not set"],["Current analysis","Needs human review","Images / video files","Search or manual entry"]):
        with col: st.markdown(f"<div class='stat'><div class='stat-label'>{label}</div><div class='stat-value'>{value}</div><div class='stat-note'>{note}</div></div>",unsafe_allow_html=True)

if page=="Overview":
    st.markdown("<div class='hero'><div class='eyebrow'>DISASTER ASSESSMENT / COMMAND VIEW</div><div class='hero-title'>See the situation.<br>Prioritize the response.</div><div class='hero-copy'>A focused workspace for reviewing aerial media, organizing location context, and preparing response priorities. Every recommendation remains subject to human approval.</div></div>",unsafe_allow_html=True)
    summary_cards()
    st.markdown("### Current incident")
    if st.session_state.analysis_meta:
        m=st.session_state.analysis_meta
        st.markdown(f"<div class='section'><span class='tag'>ANALYSIS READY · DEMO</span><p><b>{m['incident']}</b></p><p class='muted'>{len(m['files'])} media item(s) · {m['location']['label']} · {m['timestamp']}</p></div>",unsafe_allow_html=True)
    else: st.info("No analysis yet. Open Upload & Analysis to add incident media and run the clearly marked demo pipeline.")
    st.markdown("### Latest findings")
    if st.session_state.findings: st.dataframe([{k:v for k,v in x.items() if k!="index"} for x in st.session_state.findings],use_container_width=True,hide_index=True)
    else: st.caption("Findings will appear here after an analysis is run.")
    st.markdown("<div class='alert'>Demo Mode is active. Example detections are illustrative only and are not AI predictions, verified damage, or live field data.</div>",unsafe_allow_html=True)

elif page=="Upload & Analysis":
    page_header("01 / COLLECTION → ASSESSMENT","Upload & analysis","Add aerial media and incident context. This prototype generates clearly labeled example findings; it does not run a detection model.")
    a,b=st.columns([1.1,.9],gap="large")
    with a:
        incident=st.text_input("Incident label",placeholder="e.g. River flood assessment · Sector 4")
        uploads=st.file_uploader("Satellite / UAV images and UAV video",type=["jpg","jpeg","png","webp","mp4","mov","avi"],accept_multiple_files=True,help="Uploads are held in this session and are not saved to the repository.")
        if uploads:
            st.caption(f"{len(uploads)} file(s) selected")
            for f in uploads:
                if f.type.startswith("image/"): st.image(f,caption=f.name,width=280)
                else: st.video(f)
    with b:
        st.markdown("<div class='section'><span class='tag'>PIPELINE / 6 STEPS</span><p><b>1 · Data Collection</b><br><span class='muted'>Records uploads and supplied incident context.</span></p><p><b>2 · Object Detection</b><br><span class='muted'>Demo records only; no model weights included.</span></p><p><b>3 · Damage Assessment</b><br><span class='muted'>Uncertainty kept separate from object class.</span></p><p><b>4 · Geospatial Intelligence</b><br><span class='muted'>Coordinates only from search or manual pin.</span></p><p><b>5 · Risk Prioritisation</b><br><span class='muted'>High: building/road sample; Medium: other sample.</span></p><p><b>6 · Response Planning</b><br><span class='muted'>Suggestions require human approval.</span></p></div>",unsafe_allow_html=True)
        st.markdown("<div class='alert'>Demo Mode · Never treat these example records as real detections or confirmed damage.</div>",unsafe_allow_html=True)
    if st.button("Run demo assessment",type="primary",disabled=not uploads):
        run_pipeline([{"name":f.name,"size":f.size} for f in uploads],incident.strip() or "Unlabeled incident")
        st.success("Demo pipeline complete. Results are illustrative, not model output.")
    if st.session_state.findings:
        st.markdown("### Assessment output")
        st.dataframe([{k:v for k,v in x.items() if k!="index"} for x in st.session_state.findings],use_container_width=True,hide_index=True)

elif page=="Map":
    page_header("02 / GEOSPATIAL INTELLIGENCE","Map & location","Search an address or enter a coordinate. Device GPS is never requested or used.")
    with st.form("location_form"):
        query=st.text_input("Search address, city, street or landmark",placeholder="e.g. Kochi, Kerala")
        lcol,rcol=st.columns(2)
        with lcol: lat=st.number_input("Latitude (manual pin)",min_value=-90.0,max_value=90.0,value=0.0,format="%.6f")
        with rcol: lon=st.number_input("Longitude (manual pin)",min_value=-180.0,max_value=180.0,value=0.0,format="%.6f")
        st.caption("Enter both coordinates and choose Manual pin, or submit a place name for OpenStreetMap search. No browser location permission is used.")
        c1,c2=st.columns(2)
        with c1: search=st.form_submit_button("Search place",use_container_width=True)
        with c2: manual=st.form_submit_button("Set manual pin",use_container_width=True)
    if search and query.strip():
        try:
            url="https://nominatim.openstreetmap.org/search?"+urlencode({"q":query,"format":"jsonv2","limit":1})
            req=Request(url,headers={"User-Agent":"SentinelDisasterDashboard/1.0"})
            with urlopen(req,timeout=8) as response: items=json.loads(response.read().decode("utf-8"))
            if items:
                it=items[0]; st.session_state.location={"label":it["display_name"],"lat":float(it["lat"]),"lon":float(it["lon"]),"source":"OpenStreetMap search · approximate"}; st.success("Place found. Search result may be approximate.")
            else: st.warning("No match. Try a more specific name or use manual coordinates.")
        except Exception: st.warning("Place search is unavailable. You can still set a manual coordinate pin.")
    if manual:
        if lat==0 and lon==0: st.warning("Enter non-zero coordinates before setting the pin.")
        else: st.session_state.location={"label":f"Manual pin ({lat:.5f}, {lon:.5f})","lat":float(lat),"lon":float(lon),"source":"Manual coordinates"}; st.success("Manual pin set.")
    loc=st.session_state.location
    st.markdown(f"**Selected location:** {loc['label']}  ·  {loc['source']}")
    if loc["lat"] is not None:
        fc=geo_features(); data=json.dumps(fc)
        html=f"""<div id='map' style='height:480px;border-radius:12px;overflow:hidden'></div><link rel='stylesheet' href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css'><script src='https://unpkg.com/leaflet@1.9.4/dist/leaflet.js'></script><script>const map=L.map('map').setView([{loc['lat']},{loc['lon']}],13);L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{attribution:'© OpenStreetMap contributors',maxZoom:19}}).addTo(map);L.marker([{loc['lat']},{loc['lon']}]).addTo(map).bindPopup('Selected location · {loc['source']}').openPopup();const fc={data};L.geoJSON(fc,{{pointToLayer:(f,ll)=>L.circleMarker(ll,{{radius:8,color:f.properties.priority==='High'?'#ff6376':'#54d7e7',fillOpacity:.85}}),onEachFeature:(f,l)=>l.bindPopup(f.properties.class+' · '+f.properties.priority+' priority · DEMO ONLY')}}).addTo(map);</script>"""
        components.html(html,height=495)
        st.caption("Map tiles and searched place data use OpenStreetMap services. Pins offset from the search point are illustrative and are not image georeferencing.")
    else: st.info("Search for a place or set a manual coordinate pin to display the map.")
    if st.session_state.findings: st.markdown(f"**Demo map features:** {len(geo_features()['features'])}. These points are illustrative offsets around the selected location.")

elif page=="Response":
    page_header("03 / HUMAN-LED DECISIONS","Response priorities","Transparent sample rules organize review. Confirm conditions with local responders before acting.")
    if not st.session_state.findings: st.info("Run an assessment first to see response priorities.")
    for f in sorted(st.session_state.findings,key=lambda x:(x['priority']!="High",-x['confidence'])):
        st.markdown(f"<div class='section'><span class='tag'>{f['priority'].upper()} PRIORITY · DEMO</span><h3>{f['class']} review</h3><p>{f['damage_assessment']}</p><p class='muted'>Sample confidence {f['confidence']:.0%} · {f['file']}</p></div>",unsafe_allow_html=True)
    st.markdown("### Proposed response checks")
    for n,text in enumerate(["Confirm road access and bridge safety with field teams.","Request a local assessment of sampled buildings before dispatch.","Check nearest operating medical and fire facilities using an authoritative local source.","Plan resource staging only after a responder verifies conditions."],1): st.markdown(f"**{n:02d}**  {text}")
    st.markdown("<div class='alert'>No teams, vehicles, or supplies are dispatched by this app. A qualified human must approve every deployment decision. Route and nearby facility data are not available in this prototype.</div>",unsafe_allow_html=True)

else:
    page_header("04 / EXPORT & RECORD","Reports","Download the current session’s findings and geographic features. No export implies field verification.")
    findings=st.session_state.findings
    if not findings: st.info("There are no findings to export yet. Run a demo assessment first.")
    else:
        flat=[{k:v for k,v in x.items() if k!="index"} for x in findings]
        buff=io.StringIO(); writer=csv.DictWriter(buff,fieldnames=list(flat[0])); writer.writeheader(); writer.writerows(flat)
        c1,c2=st.columns(2)
        with c1: st.download_button("Download detections · CSV",buff.getvalue().encode("utf-8"),"sentinel_findings_demo.csv","text/csv",use_container_width=True)
        with c2: st.download_button("Download map features · GeoJSON",json.dumps(geo_features(),indent=2).encode("utf-8"),"sentinel_features_demo.geojson","application/geo+json",use_container_width=True)
        m=st.session_state.analysis_meta or {"incident":"Unlabeled","timestamp":"","files":[],"location":st.session_state.location}
        high=sum(x["priority"]=="High" for x in findings)
        report=f"SENTINEL · DISASTER ASSESSMENT SUMMARY\n\nIncident: {m['incident']}\nAnalysis time (UTC): {m['timestamp']}\nMedia files: {', '.join(m['files'])}\nLocation: {m['location']['label']} ({m['location']['source']})\nFindings: {len(findings)}\nHigh priority sample findings: {high}\n\nMODE: DEMO ONLY. No pretrained detection or damage model was run. Findings are illustrative sample records, not verified observations. Coordinates only exist when supplied manually or returned by OpenStreetMap search. Demo map points are offsets for visualization and do not represent image georeferencing. Nearby facilities, route accessibility, and live incident data were unavailable. A human responder must verify conditions and approve any action.\n"
        st.download_button("Download assessment summary · TXT",report.encode("utf-8"),"sentinel_assessment_summary.txt","text/plain")
        st.markdown("### Export preview")
        st.dataframe(flat,use_container_width=True,hide_index=True)

st.markdown("<hr style='border-color:#1a3143;margin-top:34px'><div class='muted' style='font-size:11px'>SENTINEL RESPONSE OPERATIONS · DEMO PROTOTYPE · LOCATION SERVICES ARE APPROXIMATE · HUMAN REVIEW REQUIRED</div>",unsafe_allow_html=True)
