# 🛡️ ResQNet AI — Community-Centered Disaster Resilience Platform

An explainable, human-in-the-loop **Disaster-Resilience Decision-Support Prototype** built for Ideathon 2026–27 (Theme: *Disaster-Resistant Community*).

> **Disclaimer:** All observations, sensor feeds, and volunteer profiles in this repository are **simulated and anonymized** for prototype demonstration. This is a decision-support tool, not an autonomous rescue system.

---

## ✨ Key Features
- **3-Phase Resilience Workflow:** Supports **Before** (Preparedness maps, shelters, volunteer registry), **During** (Multi-sensor triage dashboard), and **After** (Verified damage & recovery tracking).
- **Spatial-Temporal DBSCAN Clustering:** Uses Haversine-metric `DBSCAN` (`scikit-learn`) to discover irregular disaster zones automatically and filter out isolated noise pings (`cluster_id = -1`).
- **Explainable Priority Scoring (0–100):** Combines **Source Trust Weights**, **Exponential Time Decay**, **Anti-Spam Deduplication**, and a **Sensor Diversity Bonus**, outputting human-readable reason tags.
- **Offline SMS Fallback:** Includes a lightweight SMS parser (`sms_parser.py`) so citizens/volunteers can report incidents even when mobile internet goes down.
- **Human-in-the-Loop Verification:** Authorized coordinators can mark zones or individual observations as `Pending`, `Verified`, or `Rejected` in real time.

---

## 🛠️ Tech Stack
- **Language:** Python 3.9+
- **AI / ML:** `scikit-learn` (DBSCAN), `pandas`, `numpy`
- **Database:** `SQLite` (`resqnet.db`)
- **Dashboard & GIS:** `Streamlit`, `Folium`, `streamlit-folium`

---

## 🚀 Run Locally

1. **Clone the repository:**
   ```bash
   git clone https://github.com/<your-username>/resqnet-ai.git
   cd resqnet-ai
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Launch the interactive dashboard:**
   ```bash
   streamlit run app.py
   ```

---

## ☁️ Free Live Hosting (Streamlit Community Cloud)
1. Push this folder to a public GitHub repository.
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **New app**, select your repository, set Main file path to `app.py`, and click **Deploy**.
4. You will get a shareable public URL to demo live in front of Ideathon judges!

---

## 📁 Project Structure
```text
resqnet-ai/
├── app.py              # Main Streamlit multi-tab dashboard & Folium map
├── ai_engine.py        # Haversine DBSCAN clustering & explainable priority scoring
├── database.py         # SQLite schema, CRUD operations & simulated seed data
├── sms_parser.py       # Offline/low-connectivity SMS alert parser
├── requirements.txt    # Python dependencies
├── .gitignore          # Git ignore rules
└── README.md           # Project documentation
```
