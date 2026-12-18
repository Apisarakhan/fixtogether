# FixTogether

Full-stack road-damage reporting and maintenance tracking web application built with **Python (FastAPI)**, **SQLite**, and **HTML / Tailwind CSS / JavaScript**.

Developed alongside a System Analysis & Design specification (`01418321`, Kasetsart University, Sriracha Campus) covering DFD Level 0–2, UML diagrams (Use Case, Activity, State, Sequence), and COCOMO estimation.

## Features

- **Three User Roles**
  - **Citizen (`citizen`)**: Submit road-damage reports with photos, track repair progress, cancel pending requests, and submit ratings/feedback after completion.
  - **Authority (`authority`)**: View dashboard statistics, filter reports by status, assign technicians, reject invalid reports, and approve or request revisions on completed work.
  - **Technician (`technician`)**: View assigned work orders, upload after-repair photos, and add maintenance notes.
- **End-to-End Repair Workflow (5 Statuses)**
  - `รอตรวจสอบ` -> `กำลังซ่อม` -> `รอตรวจรับ` -> `เสร็จสิ้น` (with support for rejection and revision loops).
- **Modular Damage Classification**
  - `classify_damage()` categorizes damage type, severity, and preliminary budget estimate in a standalone helper function so an external vision model (e.g., YOLO) can be plugged in later without rewriting the web app.
- **Full CRUD REST API**
  - `POST /api/register`, `POST /api/login`
  - `GET /api/reports`, `POST /api/reports`, `DELETE /api/reports/{id}`, `GET /api/stats`
  - `POST /api/reports/{id}/assign`, `/submit`, `/review`, `/feedback`

## Tech Stack

- **Backend**: Python, FastAPI, Uvicorn, Pydantic, Jinja2
- **Database**: SQLite (`users`, `reports` with foreign keys)
- **Frontend**: HTML, Tailwind CSS, Vanilla JavaScript (`fetch` API & `FormData`)
- **Deployment**: Dockerfile, `render.yaml`, `Procfile`

## Project Structure

```text
.
├── run.py                    # Local server entrypoint (port 8000)
├── requirements.txt
├── Dockerfile
├── render.yaml
└── app/
    ├── main.py               # FastAPI routes, file uploads & damage classifier
    ├── database.py           # SQLite schema & demo seed data
    ├── templates/
    │   └── index.html        # UI for Citizen, Authority & Technician roles
    └── static/
        ├── app.js            # Frontend API calls & interactive UI logic
        └── sample_images/    # Before/after road-damage sample photos
```

## Running Locally

```bash
pip install -r requirements.txt
python run.py
```

Open `http://localhost:8000` in your browser (interactive API docs available at `http://localhost:8000/docs`).

The SQLite database and demo accounts are created automatically on first run (default password: `1234`):
- Citizen: `somchai`
- Authority: `admin`
- Technician: `tech1` / `tech2`
