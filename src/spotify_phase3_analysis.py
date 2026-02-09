import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

DATA_DIR = Path("D:/Proyectos/data")

# --- Carga consistente desde DATA_DIR ---
df = pd.read_csv(DATA_DIR / "spotify_tracks_clean.csv")
kpis = pd.read_csv(DATA_DIR / "kpis_overview.csv")
top_artistas = pd.read_csv(DATA_DIR / "artists_top.csv")
pop_anio = pd.read_csv(DATA_DIR / "popularity_by_year.csv")
dur_hist = pd.read_csv(DATA_DIR / "duration_histogram.csv")

# --- Limpieza / normalización ---
# Asegurar tipo fecha (si existe la columna)
if "album_release_dt" in df.columns:
    df["album_release_dt"] = pd.to_datetime(df["album_release_dt"], errors="coerce")

# Eliminar columnas completamente vacías (como las audio-features en NaN)
df = df.dropna(axis=1, how="all")

print("✅ Columnas vacías eliminadas.")
print("Nuevo shape:", df.shape)

# --- Guardados unificados en DATA_DIR ---
df.to_csv(DATA_DIR / "spotify_tracks_clean_noaudio.csv", index=False)

output_path = DATA_DIR / "spotify_phase3_analysis.csv"
df.to_csv(output_path, index=False)
print(f"✅ Archivo guardado: {output_path.resolve()}")

