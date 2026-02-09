import pandas as pd
from pathlib import Path
from datetime import datetime
import numpy as np

DATA_DIR = Path("data")

#Busca en data/ el CSV más reciente generado en la fase de extracción (spotify_tracks_*.csv) y devuelve su ruta.
#Lanza un error si no encuentra archivos.
def load_latest_csv():
    files = sorted(DATA_DIR.glob("spotify_tracks_*.csv"))
    if not files:
        raise FileNotFoundError("No se encontraron CSVs en /data. Corré primero la fase 1.")
    return files[-1]

# Convierte la fecha de lanzamiento del álbum, que puede venir como YYYY, YYYY-MM o YYYY-MM-DD, a datetime.
# Si la fecha es inválida o nula, devuelve NaT.
def parse_release_date(s):
    if pd.isna(s):
        return pd.NaT
    s = str(s)
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return pd.NaT


# Ejecuta la fase de limpieza y transformación: carga el último dataset crudo, normaliza duraciones,
# fechas y artistas, calcula KPIs básicos y genera tablas agregadas (top artistas, popularidad por año e histograma de duración).
# Exporta los datasets resultantes en CSV para análisis y visualización.
def main():
    infile = load_latest_csv()
    print(f" Leyendo: {infile.name}")
    df = pd.read_csv(infile)

    # ---- Limpieza base ----
    # Duración
    df["duration_min"] = df["duration_ms"] / 60000.0
    df["duration_sec"] = (df["duration_ms"] / 1000.0).round(0)

    # Fechas
    df["album_release_dt"] = df["album_release_date"].apply(parse_release_date)
    df["release_year"] = df["album_release_dt"].dt.year
    df["release_month"] = df["album_release_dt"].dt.to_period("M").astype(str)

    # Normalizaciones
    df["artists_list"] = df["artists"].fillna("").apply(lambda x: [a.strip() for a in str(x).split(",") if a.strip()])
    df["explicit"] = df["explicit"].astype("boolean")

    # ---- KPIs rápidos ----
    kpis = {
        "tracks_total": int(df.shape[0]),
        "artists_unicos": int(pd.Series([a for sub in df["artists_list"] for a in sub]).nunique()),
        "popularidad_promedio": float(df["popularity"].dropna().mean()) if "popularity" in df else np.nan,
        "duracion_promedio_min": float(df["duration_min"].dropna().mean()),
        "anio_min": int(df["release_year"].min()) if df["release_year"].notna().any() else None,
        "anio_max": int(df["release_year"].max()) if df["release_year"].notna().any() else None,
    }
    kpis_df = pd.DataFrame([kpis])

    # Artistas más frecuentes
    artistas_explode = df.explode("artists_list", ignore_index=True)
    top_artistas = (artistas_explode
                    .groupby("artists_list", dropna=False)
                    .agg(tracks=("track_id","count"),
                         pop_avg=("popularity","mean"))
                    .sort_values(["tracks","pop_avg"], ascending=[False,False])
                    .head(25)
                    .reset_index()
                    .rename(columns={"artists_list":"artist"}))

    # Popularidad por año
    pop_por_anio = (df.groupby("release_year", dropna=True)
                      .agg(tracks=("track_id","count"),
                           pop_avg=("popularity","mean"),
                           dur_prom_min=("duration_min","mean"))
                      .reset_index()
                      .sort_values("release_year"))

    # Duración (histograma base)
    bins = [0,2,3,4,5,6,10,60]
    dur_bins = pd.cut(df["duration_min"], bins=bins, right=False)
    dur_hist = (df.groupby(dur_bins)
                  .size()
                  .reset_index(name="count")
                  .rename(columns={"duration_min":"duration_min_bin"}))

    # ---- Guardar outputs ----
    clean_path = DATA_DIR / "spotify_tracks_clean.csv"
    kpis_path = DATA_DIR / "kpis_overview.csv"
    top_artistas_path = DATA_DIR / "artists_top.csv"
    pop_anio_path = DATA_DIR / "popularity_by_year.csv"
    dur_hist_path = DATA_DIR / "duration_histogram.csv"

    df.to_csv(clean_path, index=False, encoding="utf-8")
    kpis_df.to_csv(kpis_path, index=False, encoding="utf-8")
    top_artistas.to_csv(top_artistas_path, index=False, encoding="utf-8")
    pop_por_anio.to_csv(pop_anio_path, index=False, encoding="utf-8")
    dur_hist.to_csv(dur_hist_path, index=False, encoding="utf-8")

    print("✅ Limpieza lista.")
    print(f"   • Dataset limpio: {clean_path.name} ({df.shape[0]} filas, {df.shape[1]} cols)")
    print(f"   • KPIs: {kpis_path.name}")
    print(f"   • Top artistas: {top_artistas_path.name}")
    print(f"   • Popularidad por año: {pop_anio_path.name}")
    print(f"   • Histograma de duración: {dur_hist_path.name}")

if __name__ == "__main__":
    main()
