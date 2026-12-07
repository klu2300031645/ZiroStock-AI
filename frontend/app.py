import os
import requests
import pandas as pd
import streamlit as st

API = os.getenv("API_BASE_URL", "http://localhost:8000")
st.set_page_config(page_title="ZiroStock AI", page_icon="📦", layout="wide")
st.title("📦 ZiroStock AI")
st.caption("Hyperlocal Flash Sale Inventory Allocator · Dark-store operations console")

def api(method, path, **kwargs):
    try:
        r = requests.request(method, API + path, timeout=12, **kwargs)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        st.error(f"API connection failed: {e}. Start the backend with `uvicorn backend.main:app --reload`.")
        return None

with st.sidebar:
    st.header("Agent controls")
    peak = st.slider("Peak demand multiplier", 1.0, 2.5, 1.25, 0.05)
    horizon = st.slider("Stockout alert horizon (minutes)", 30, 180, 90, 15)
    modifiers = st.toggle("Apply mock traffic/weather modifiers", value=True)
    if st.button("▶ Run allocator", type="primary", use_container_width=True):
        result = api("POST", "/api/agent/run", json={"peak_factor":peak,"horizon_minutes":horizon,
                                                     "include_weather_traffic":modifiers})
        if result:
            st.session_state["last_run"] = result
            st.success("Allocation run completed.")
    if st.button("↻ Reset demo data", use_container_width=True):
        if api("POST", "/api/demo/reset") is not None:
            st.session_state.pop("last_run", None)
            st.success("Demo data reset. Refresh the page.")

health = api("GET", "/health")
if health:
    st.success(f"Backend: {health['status']} · Database: {health['database']}")

inventory = api("GET", "/api/inventory") or []
manifests = api("GET", "/api/manifests") or []
events = api("GET", "/api/sync-events") or []
vehicles = api("GET", "/api/vehicles") or []

run = st.session_state.get("last_run", {})
summary = run.get("summary", {})
c1,c2,c3,c4 = st.columns(4)
c1.metric("Inventory positions", len(inventory))
c2.metric("At-risk items", summary.get("risk_items", "—"))
c3.metric("Transfer proposals", summary.get("proposed_transfers", "—"))
c4.metric("Safe failures", summary.get("safe_failures", "—"))

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Inventory ledger","Risk & surplus","Transfer manifest","Vehicles & routes","App sync events"])
with tab1:
    st.subheader("Real-time stock ledger (demo)")
    if inventory:
        st.dataframe(pd.DataFrame(inventory), use_container_width=True, hide_index=True)
with tab2:
    st.subheader("Stockout risk within configured horizon")
    risks = run.get("risks", [])
    if risks:
        df = pd.DataFrame(risks)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("Run the allocator to calculate stockout risks.")
    st.subheader("Surplus buffers")
    surplus = run.get("surpluses", [])
    if surplus:
        st.dataframe(pd.DataFrame(surplus), use_container_width=True, hide_index=True)
    failures = run.get("safe_failures", [])
    if failures:
        st.subheader("Safe-failure / escalation queue")
        st.warning("No unsafe transfer was generated for these items.")
        st.dataframe(pd.DataFrame(failures), use_container_width=True, hide_index=True)
with tab3:
    st.subheader("Pick-and-transfer dispatch manifest")
    if manifests:
        st.dataframe(pd.DataFrame(manifests), use_container_width=True, hide_index=True)
        proposed = [m for m in manifests if m["status"] == "PROPOSED"]
        if proposed:
            labels = {f"{m['transfer_code']} · {m['product']} · {m['source']} → {m['destination']}":m["id"] for m in proposed}
            selected = st.selectbox("Select proposed transfer", list(labels))
            if st.button("🚚 Dispatch selected transfer"):
                result = api("POST", f"/api/transfers/{labels[selected]}/dispatch")
                if result:
                    st.success(result["message"])
                    st.rerun()
    else:
        st.info("No transfer manifests yet. Run the allocator.")
with tab4:
    st.subheader("Vehicle availability")
    if vehicles:
        st.dataframe(pd.DataFrame(vehicles), use_container_width=True, hide_index=True)
    st.subheader("Mock inter-hub route matrix")
    routes = api("GET", "/api/routes") or []
    if routes:
        st.dataframe(pd.DataFrame(routes), use_container_width=True, hide_index=True)
with tab5:
    st.subheader("Consumer app listing / inventory sync calls")
    st.caption("These are simulated events stored in the database, not calls to a real consumer application.")
    if events:
        st.dataframe(pd.DataFrame(events), use_container_width=True, hide_index=True)
    else:
        st.info("No sync events yet. Run the allocator or dispatch a transfer.")

st.divider()
st.caption("Prototype only · Synthetic data · Transfers and consumer-app sync are simulated.")
