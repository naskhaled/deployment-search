from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import pandas as pd
import os
import glob

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def load_all_csvs():
    files = glob.glob(os.path.join(UPLOAD_FOLDER, "*.csv"))
    if not files:
        return pd.DataFrame()

    dfs = []
    for f in files:
        try:
            df = pd.read_csv(f)
            df["source_file"] = os.path.basename(f)
            dfs.append(df)
        except Exception as e:
            print("Error reading file:", f, e)

    if dfs:
        return pd.concat(dfs, ignore_index=True)
    return pd.DataFrame()

df = load_all_csvs()

@app.post("/upload")
async def upload_csv(file: UploadFile = File(...)):
    file_path = os.path.join(UPLOAD_FOLDER, file.filename)

    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    global df
    df = load_all_csvs()

    return {"message": "File uploaded successfully.", "file": file.filename}

@app.get("/search")
def search(site_id: str):
    global df
    if df.empty:
        return []

    if "SiteID" not in df.columns:
        return {"error": "CSV missing 'SiteID' column."}

    results = df[df["SiteID"].astype(str).str.contains(site_id, case=False, na=False)]
    return results.to_dict(orient="records")

app.mount("/", StaticFiles(directory="static", html=True), name="static")
