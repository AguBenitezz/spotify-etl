import os, base64, time, requests, pandas as pd
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv, find_dotenv

# =================== CONFIG ===================
MARKET = "AR"          # o None para sin filtro
PAGE_LIMIT = 50        # Spotify máx 50 por búsqueda
MAX_TRACKS = 200       # cuántos traer por consulta
OUT_DIR = Path("data"); OUT_DIR.mkdir(exist_ok=True)

QUERIES = [
    "year:2024",       # temas lanzados en 2024
    "year:2023",       # y 2023
    # "artist:Bad Bunny",
    # "artist:Taylor Swift",               **Mas posibilidades a extraer, en este caso solo analizaremos un 
    # "remaster track:DANCE year:2024"     vistazo general de los años 2023 y 2024 para mantener un dataset organizado**
]
# ==============================================

load_dotenv(find_dotenv(), override=True)
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

#Solicita un access token a la API de Spotify usando el flujo Client Credentials.
#Valida que existan client_id y client_secret, realiza un POST al endpoint de autenticación y devuelve el token necesario para autorizar futuras requests a la API.
def get_token(cid: str, sec: str) -> str:
    if not cid or not sec:
        raise RuntimeError("Faltan SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET en .env")
    r = requests.post(
        "https://accounts.spotify.com/api/token",
        data={"grant_type": "client_credentials"},
        headers={"Authorization": "Basic " + base64.b64encode(f"{cid}:{sec}".encode()).decode()},
        timeout=30
    )
    r.raise_for_status()
    return r.json()["access_token"]

#Busca tracks en la API de Spotify según una consulta de texto.
#Realiza llamadas paginadas al endpoint /v1/search, acumula resultados hasta max_items y devuelve la lista cruda de objetos track.
#Permite filtrar por mercado y controla el ritmo de requests.
def search_tracks(query: str, token: str, market=None, limit=50, max_items=200) -> list[dict]:
    """Busca tracks por consulta. Devuelve items 'track' crudos."""
    headers = {"Authorization": f"Bearer {token}"}
    items: list[dict] = []
    offset = 0
    while offset < max_items:
        params = {"q": query, "type": "track", "limit": min(limit, max_items - offset), "offset": offset}
        if market is not None:
            params["market"] = market
        r = requests.get("https://api.spotify.com/v1/search", headers=headers, params=params, timeout=30)
        r.raise_for_status()
        payload = r.json()
        chunk = (payload.get("tracks") or {}).get("items") or []
        if not chunk:
            break
        items.extend(chunk)
        offset += len(chunk)
        time.sleep(0.15)
    return items

#Obtiene las audio features de una lista de tracks desde la API de Spotify.
#Consulta en batches de hasta 100 IDs, maneja errores 400/403 dividiendo el batch y reintentando, y omite IDs individuales que fallan.
#Devuelve un diccionario {track_id: audio_features}.
def audio_features(track_ids: list[str], token: str) -> dict[str, dict]:
    """
    Devuelve {track_id: features}. Si un batch falla (403/400), lo divide y reintenta.
    Si un ID individual sigue fallando, lo salta.
    """
    import math
    headers = {"Authorization": f"Bearer {token}"}

    def fetch_batch(ids: list[str]) -> dict[str, dict]:
        r = requests.get(
            "https://api.spotify.com/v1/audio-features",
            headers=headers,
            params={"ids": ",".join(ids)},
            timeout=30
        )
        if r.status_code in (403, 400):
            # dividir y reintentar (binario)
            if len(ids) == 1:
                # Si 1 ID falla, lo saltamos
                return {}
            mid = math.ceil(len(ids) / 2)
            left = fetch_batch(ids[:mid])
            right = fetch_batch(ids[mid:])
            left.update(right)
            return left
        r.raise_for_status()
        out = {}
        for f in r.json().get("audio_features") or []:
            if f and f.get("id"):
                out[f["id"]] = f
        return out

    all_feats: dict[str, dict] = {}
    # empezamos en chunks de 100 (máximo permitido)
    for i in range(0, len(track_ids), 100):
        chunk = track_ids[i:i+100]
        try:
            res = fetch_batch(chunk)
            all_feats.update(res)
        except requests.HTTPError as e:
            # como último recurso, intentar 1x1 y seguir
            for tid in chunk:
                try:
                    r = requests.get(
                        f"https://api.spotify.com/v1/audio-features/{tid}",
                        headers=headers, timeout=30
                    )
                    if r.status_code in (403, 400):
                        continue
                    r.raise_for_status()
                    f = r.json()
                    if f and f.get("id"):
                        all_feats[f["id"]] = f
                except Exception:
                    continue
        time.sleep(0.1)
    return all_feats

#Orquesta el flujo completo del script: obtiene el token de Spotify, busca tracks por múltiples queries, elimina duplicados,
#recupera audio features, consolida la información en un DataFrame y exporta el resultado a un archivo CSV con timestamp.
def main():
    print(" Obteniendo token…")
    token = get_token(CLIENT_ID, CLIENT_SECRET)

    all_tracks = []
    for q in QUERIES:
        print(f" Buscando tracks para query: {q!r} (market={MARKET})…")
        found = search_tracks(q, token, market=MARKET, limit=PAGE_LIMIT, max_items=MAX_TRACKS)
        print(f"   → encontrados: {len(found)}")
        all_tracks.extend(found)

    if not all_tracks:
        raise RuntimeError("No se encontraron tracks. Probá otra QUERY o quitá MARKET.")

    # Deduplicar por id
    seen = {}
    for t in all_tracks:
        tid = t.get("id")
        if tid and tid not in seen:
            seen[tid] = t
    tracks_unique = list(seen.values())
    print(f" Total único de tracks: {len(tracks_unique)}")

    # Audio features
    ids = [t.get("id") for t in tracks_unique if t.get("id")]
    feats = audio_features(ids, token)
    print(f" Audio-features obtenidas para {len(feats)}/{len(ids)} tracks")
    

    # Armar DataFrame
    rows = []
    for t in tracks_unique:
        tr_id = t.get("id")
        artists = ", ".join(a["name"] for a in (t.get("artists") or []))
        album = t.get("album") or {}
        f = feats.get(tr_id) or {}
        rows.append({
            "track_id": tr_id,
            "track_name": t.get("name"),
            "artists": artists,
            "album_name": album.get("name"),
            "album_release_date": album.get("release_date"),
            "popularity": t.get("popularity"),
            "duration_ms": t.get("duration_ms"),
            "explicit": t.get("explicit"),
            # audio features:
            "danceability": f.get("danceability"),
            "energy": f.get("energy"),
            "key": f.get("key"),
            "loudness": f.get("loudness"),
            "mode": f.get("mode"),
            "speechiness": f.get("speechiness"),
            "acousticness": f.get("acousticness"),
            "instrumentalness": f.get("instrumentalness"),
            "liveness": f.get("liveness"),
            "valence": f.get("valence"),
            "tempo": f.get("tempo"),
            "time_signature": f.get("time_signature"),
            "snapshot_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "query_source": ", ".join([q for q in QUERIES if q])  # referencia
        })

    df = pd.DataFrame(rows)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    outfile = OUT_DIR / f"spotify_tracks_{ts}.csv"
    df.to_csv(outfile, index=False, encoding="utf-8")

    print(f"\n Listo. CSV guardado: {outfile.resolve()}")
    print(f" Filas: {len(df)}  |  Columnas: {len(df.columns)}")
    print(" Columnas principales:", ", ".join(df.columns[:14]), "…")

if __name__ == "__main__":
    main()
