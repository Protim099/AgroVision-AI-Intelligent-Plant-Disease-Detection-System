# AgroVision AI (core version)

## Setup (project root theke sob command)
1. MySQL: `CREATE DATABASE agrovision_db;`
2. `python -m venv .venv`, activate, `pip install -r backend/requirements.txt`
3. `.env.example` copy kore `.env` banan, password o secret bosan.

## Model training
PlantVillage (color images) download korun, license check korun. Je class gulo chan sudhu sei folder
`data/` te rakhun (name format: `Tomato___Early_blight`).

    python -m ai_model.train --data data
    python -m ai_model.evaluate

GPU na thakle Google Colab use korun.

## Run
    python -m backend.app
    cd frontend && npm install && npm run dev
Open http://localhost:5173

## Limitations
Lab-style PlantVillage photo te train kora model field photo te onek kharap korte pare.
Unsupported image (non-leaf) o high confidence pete pare.
