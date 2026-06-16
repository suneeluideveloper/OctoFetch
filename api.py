import os
import threading
import pandas as pd
from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from main import runner, OUTPUT_FILE
import json
from pydantic import BaseModel
from typing import Optional

class RunRequest(BaseModel):
    site_id: Optional[str] = None


app = FastAPI()

# Enable CORS for the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_index():
    return FileResponse('index.html')

@app.get("/index.html")
def read_index_file():
    return FileResponse('index.html')

@app.get("/settings.html")
def read_settings():
    return FileResponse('settings.html')

@app.get("/status")
def get_status():
    status = {
        "is_running": runner.is_running,
        "progress": runner.progress,
        "last_run_time": runner.last_run_time,
        "latest_results_count": len(runner.latest_results)
    }
    # Log only when running or periodically to avoid spam? 
    # Let's log if running or progress > 0
    if runner.is_running:
        print(f"Status Request: {status}", flush=True)
    return status

@app.post("/run")
def trigger_run(background_tasks: BackgroundTasks, request: RunRequest = None):
    if runner.is_running:
        return {"message": "OctoFetch is already running"}
    
    site_id = request.site_id if request else None
    background_tasks.add_task(runner.run, site_id=site_id)
    
    if site_id:
        return {"message": f"OctoFetch started for site {site_id}"}
    return {"message": "OctoFetch started for all sites"}

@app.get("/data")
def get_data():
    if not os.path.exists(OUTPUT_FILE):
        return {"data": []}
    
    try:
        # Read all sheets and combine for a global view using a context manager to avoid locking
        all_data = []
        with pd.ExcelFile(OUTPUT_FILE) as xlsx:
            for sheet_name in xlsx.sheet_names:
                df = pd.read_excel(xlsx, sheet_name=sheet_name)
                # Only set Source if it doesn't exist (backward compatibility)
                if 'Source' not in df.columns:
                     df['Source'] = sheet_name
                all_data.append(df)
        
        if not all_data:
            return {"data": []}
            
        combined_df = pd.concat(all_data, ignore_index=True)
        # Convert to JSON friendly format (handle NaN)
        data = combined_df.where(pd.notnull(combined_df), None).to_dict(orient="records")
        return {"data": data}
    except Exception as e:
        return {"error": str(e), "data": []}


# --- Sites Management ---

SITES_FILE = os.path.join(os.path.dirname(__file__), 'sites.json')

class Site(BaseModel):
    id: Optional[str] = None
    name: str
    url: str
    type: str

def load_sites():
    if not os.path.exists(SITES_FILE):
        return []
    with open(SITES_FILE, 'r') as f:
        return json.load(f)

def save_sites(sites):
    with open(SITES_FILE, 'w') as f:
        json.dump(sites, f, indent=4)

@app.get("/sites")
def get_sites():
    return load_sites()

@app.post("/sites")
def add_site(site: Site):
    sites = load_sites()
    # Generate ID if not provided
    if not site.id:
        import uuid
        site.id = str(uuid.uuid4())
    
    # Check if exists? (optional)
    sites.append(site.dict())
    save_sites(sites)
    return site

@app.delete("/sites/{site_id}")
def delete_site(site_id: str):
    sites = load_sites()
    new_sites = [s for s in sites if s['id'] != site_id]
    if len(new_sites) == len(sites):
        return {"message": "Site not found"}
    save_sites(new_sites)
    return {"message": "Site deleted"}

@app.get("/scraper-types")
def get_scraper_types():
    return [
        "CEA",
        "UPERC",
        "DERC",
        "NRLDC",
        "PowerMin",
        "GridIndia",
        "CERC"
    ]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
