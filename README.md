# FixTogether - Road Damage Reporting Web App

A full-stack web app for reporting road damage, pinning locations on a map, and tracking repair work orders. Built with FastAPI, SQLite, Tailwind CSS, Leaflet.js, and Chart.js.

This project was made for the System Analysis & Design course (`01418321`, Kasetsart University, Sriracha Campus). System diagrams (DFD, UML, ER, and COCOMO) are in [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md).

## Features

- **3 User Roles**
  - **Citizen (`citizen`)**: Report road damage with photos and map pins (reverse geocoding), check case status, cancel pending cases, and rate completed repairs.
  - **Authority (`authority`)**: View KPI summary and Chart.js graphs, check pins on the Leaflet map, approve/reject cases, assign technicians with budget, and inspect finished repairs.
  - **Technician (`technician`)**: View assigned work orders, start repairs, upload after-repair photos, and add completion notes.
- **Damage Analysis Service (`app/ai_service.py`)**
  - Separates damage classification, severity, budget/day estimates, and bounding-box logic into its own class (`RoadDamageAIService`) so a real vision model like YOLO can be swapped in later without changing the web routes.
- **SQLite Database (6 Tables)**
  - Uses `users`, `departments`, `damage_reports`, `ai_reports`, `work_orders`, and `feedbacks`. Demo data is created automatically on first run.
- **Basic Security & Validation**
  - Hashes user passwords with PBKDF2-SHA256, hides password hashes from API responses, validates uploaded image extensions, and blocks duplicate approvals/reviews.

## Tech Stack

- **Backend**: Python, FastAPI, Uvicorn, Pydantic, Jinja2, Pillow
- **Database**: SQLite
- **Frontend**: HTML5, Tailwind CSS, Vanilla JavaScript, Leaflet.js, Chart.js, D3.js
- **Deploy**: Dockerfile, `render.yaml`, `Procfile`

## How to Run

```bash
pip install -r requirements.txt
python run.py
```

Open `http://localhost:8000` (API docs at `http://localhost:8000/docs`).

## Tests

```bash
python -m unittest discover -s tests -v
```

## Demo Accounts

Password for all demo accounts is `1234` (or click the Quick Login buttons):
- Citizen: `somchai`
- Authority: `admin_bma`
- Technician: `mechanic_jack` / `mechanic_sompong`
