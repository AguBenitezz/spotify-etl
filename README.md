# Documentación del Proyecto

Este proyecto implementa un pipeline ETL completo utilizando datos de Spotify.

## Arquitectura

El flujo está compuesto por tres etapas principales:

1. Extracción  
   Descarga de información desde la API de Spotify.

2. Transformación  
   Limpieza y preparación de los datos.

3. Análisis  
   Generación de métricas e indicadores.

## Integración con S3

Los resultados pueden almacenarse en Amazon S3 para su uso posterior.

Estructura sugerida dentro del bucket:

s3://bucket-name/spotify/
  ├── raw/
  ├── processed/
  └── outputs/

## Objetivo

El objetivo del proyecto es simular un flujo real de ingeniería de datos y análisis, integrando APIs externas, procesamiento en Python y almacenamiento en la nube.
