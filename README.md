# Sentinel — Disaster Response Dashboard

A small Streamlit prototype for reviewing satellite/UAV media, recording a searched or manually entered location, organizing sample response priorities, and exporting CSV, GeoJSON, and a text assessment.

## Demo mode

This prototype does **not** include a pretrained object detector or damage model. The generated findings are illustrative records for demonstrating the workflow. They are never verified damage or live situational data. Sample map points are offsets around a user-selected location and are not image georeferencing. Every response action needs human approval.

Location search uses OpenStreetMap Nominatim. The app never requests browser GPS or device location permission. If search or map tiles are unavailable, enter coordinates manually; exports remain available without a map location.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Build for Google Cloud Run

The container reads Cloud Run's `PORT` environment variable and targets `asia-south1` when deployed. Build and deploy using the Cloud project selected in your authenticated `gcloud` session:

```bash
gcloud run deploy sentinel-disaster-dashboard --source . --region asia-south1 --allow-unauthenticated
```

Do not commit media, credentials, model weights, or datasets. This prototype requires no API keys.
