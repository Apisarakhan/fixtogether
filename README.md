# FixTogether — Smart Road-Damage Reporting & Maintenance Platform

Full-stack road-damage reporting, GIS mapping, and work-order tracking web application built with **Python (FastAPI)**, **SQLite**, **Tailwind CSS**, **Leaflet.js**, **Chart.js**, and **D3.js**.

Developed alongside a System Analysis & Design specification (`01418321`, Kasetsart University, Sriracha Campus) covering DFD Level 0–1, UML diagrams (State, Sequence), ER schema, and COCOMO estimation — see [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md).

## Key Features

- **Three User Roles & Complete Lifecycle**
  - **Citizen (`citizen`)**: Submit road-damage reports with photos and map pins (with reverse geocoding), track repair progress, cancel pending cases, and submit post-repair ratings/feedback.
  - **Authority (`authority`)**: Monitor KPIs and **Chart.js** analytics, inspect pins on an interactive **Leaflet** map, approve/reject cases, assign technicians with budget approval, and inspect completed work orders.
  - **Technician (`technician`)**: View assigned work orders, start repairs, upload after-repair photos, and submit completion notes.
- **Pluggable Damage Analysis Module (`app/ai_service.py`)**
  - `RoadDamageAIService` classifies damage type, severity, budget/duration estimates, and bounding-box coordinates for Canvas overlay in an isolated service class so a production vision model (e.g., YOLO) can be plugged in without rewriting the web app.
- **Interactive UI & Mapping**
  - Responsive Tailwind CSS interface with interactive Leaflet map, Chart.js analytics charts, D3.js globe visualization, and OTP registration flow.
- **6-Table Relational SQLite Schema**
  - `users`, `departments`, `damage_reports`, `ai_reports`, `work_orders`, and `feedbacks` — auto-initialized and seeded on first startup.

## Tech Stack

- **Backend**: Python, FastAPI, Uvicorn, Pydantic, Jinja2, Pillow
- **Database**: SQLite (auto-seeded demo dataset)
- **Frontend**: HTML5, Tailwind CSS, Vanilla JavaScript, Leaflet.js, Chart.js, D3.js
- **Deployment**: Dockerfile, `render.yaml`, `Procfile`

## Running Locally

```bash
pip install -r requirements.txt
python run.py
```

Open `http://localhost:8000` in your browser (interactive API docs at `http://localhost:8000/docs`).

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Demo Accounts (password: `1234`, or use Quick Login buttons)
- Citizen: `somchai`
- Authority: `admin_bma`
- Technician: `mechanic_jack` / `mechanic_sompong`
