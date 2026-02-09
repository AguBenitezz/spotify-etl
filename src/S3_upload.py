#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sube resultados de la Fase 3 a S3 en la carpeta spotify/.
- Requiere credenciales configuradas (aws configure) y boto3 instalado.
- Región del bucket: us-east-2 (Ohio).
"""

import sys
from pathlib import Path
import boto3
from botocore.exceptions import ClientError

# === CONFIG ===
BUCKET_NAME = "spotify-data-agustin"         # <-- tu bucket
REGION = "us-east-2"                          # <-- región del bucket
DATA_DIR = Path("D:/Proyectos/data")          # <-- carpeta local con tus CSV/plots
PREFIX = "spotify"                            # subcarpeta en S3 (puede ser "")

# Archivos principales de Fase 3
FILES = [
    "spotify_phase3_analysis.csv",
    "spotify_tracks_clean_noaudio.csv",
    "kpis_overview.csv",
    "artists_top.csv",
    "popularity_by_year.csv",
    "duration_histogram.csv",
]

# (Opcional) Subir también gráficos si existen
EXTRA_GLOBS = ["plot_*.png"]  # ej: plot_duration_hist.png, etc.


def upload_one(s3, local_path: Path, bucket: str, key: str) -> bool:
    """Sube un archivo con ACL privada, Content-Type y cifrado SSE-S3."""
    extra = {
        "ACL": "private",
        "ServerSideEncryption": "AES256",
    }
    if local_path.suffix.lower() == ".csv":
        extra["ContentType"] = "text/csv"
    elif local_path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
        extra["ContentType"] = "image/png" if local_path.suffix.lower()==".png" else "image/jpeg"

    try:
        s3.upload_file(str(local_path), bucket, key, ExtraArgs=extra)
        print(f"✅ {local_path.name} -> s3://{bucket}/{key}")
        return True
    except ClientError as e:
        print(f"❌ Error subiendo {local_path.name}: {e}")
        return False


def main() -> int:
    if not DATA_DIR.exists():
        print(f"Carpeta local no encontrada: {DATA_DIR}")
        return 1

    s3 = boto3.client("s3", region_name=REGION)

    # Primero, subir los archivos listados
    uploaded = 0
    for name in FILES:
        lp = DATA_DIR / name
        if not lp.exists():
            print(f"⚠️  No encontrado (se salta): {lp.name}")
            continue
        key = f"{PREFIX}/{lp.name}" if PREFIX else lp.name
        if upload_one(s3, lp, BUCKET_NAME, key):
            uploaded += 1

    # Luego, subir extras por patrón (si existen)
    for pattern in EXTRA_GLOBS:
        for lp in DATA_DIR.glob(pattern):
            key = f"{PREFIX}/{lp.name}" if PREFIX else lp.name
            if upload_one(s3, lp, BUCKET_NAME, key):
                uploaded += 1

    print(f"\n📦 Archivos subidos: {uploaded}")
    print(f"📂 Revisa en: s3://{BUCKET_NAME}/{PREFIX or ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
