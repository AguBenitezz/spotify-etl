# Data

Esta carpeta contiene todos los archivos generados automáticamente por el pipeline ETL.

## Organización

- raw/  
  Archivos obtenidos directamente desde la API de Spotify.  
  Corresponden a la salida de la Fase 1.

- processed/  
  Archivos limpios y transformados generados en la Fase 2.

- outputs/  
  Resultados finales producidos por la Fase 3, incluyendo métricas y agregaciones.

## Tipo de Archivos

Dentro de esta carpeta se generan, entre otros:

- spotify_tracks_*.csv  
- spotify_tracks_clean.csv  
- kpis_overview.csv  
- artists_top.csv  
- popularity_by_year.csv  
- duration_histogram.csv  
- energy_vs_valence.csv  

Todos estos archivos son creados por los scripts y pueden regenerarse ejecutando nuevamente el pipeline.

## Nota

El contenido de esta carpeta no se versiona en Git, ya que corresponde a datos generados localmente.
