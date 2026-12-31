# FixTogether — System Analysis & Design Documentation

Course Specification: **System Analysis and Design (`01418321`)**, Kasetsart University, Sriracha Campus.
This document summarizes the system architecture, data flow, UML models, relational schema, and COCOMO effort estimation implemented in **FixTogether**.

---

## 1. Context Diagram (DFD Level 0)

```mermaid
flowchart LR
    Citizen["Citizen (ประชาชน)"]
    Authority["Authority (หน่วยงานผู้ดูแลพื้นที่)"]
    Technician["Technician (ช่างซ่อมบำรุง)"]
    System(("FixTogether\nRoad-Repair System"))

    Citizen -->|"Register/OTP, Road Report + Photo + GPS, Cancel, Feedback"| System
    System -->|"Case Status, Repair Proof, Notifications"| Citizen

    Authority -->|"Review/Approve/Reject, Assign Budget & Technician, Inspect"| System
    System -->|"KPI Dashboard, GIS Map, AI Severity Report"| Authority

    Technician -->|"Start Work, Upload After-Repair Photo, Repair Notes"| System
    System -->|"Assigned Work Orders, Location & Damage Details"| Technician
```

---

## 2. Data Flow Overview (DFD Level 1)

```mermaid
flowchart TD
    P1["1.0 Auth & OTP\nRegistration"]
    P2["2.0 Report & Damage\nAssessment (AIService)"]
    P3["3.0 Authority Review &\nWork Order Dispatch"]
    P4["4.0 Field Repair &\nInspection"]
    P5["5.0 Citizen Feedback &\nKPI Analytics"]

    D1[("D1: users")]
    D2[("D2: damage_reports")]
    D3[("D3: ai_reports")]
    D4[("D4: departments")]
    D5[("D5: work_orders")]
    D6[("D6: feedbacks")]

    P1 <--> D1
    P2 --> D2
    P2 --> D3
    P3 <--> D2
    P3 --> D5
    P3 -.-> D4
    P4 <--> D5
    P4 --> D2
    P5 --> D6
    P5 -.-> D2
    P5 -.-> D3
```

---

## 3. UML State Diagram — Case Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PendingReview: Citizen submits report
    PendingReview: รอตรวจสอบ
    CaseCreated: เคสถูกสร้าง
    Rejected: ปฏิเสธเคส
    Cancelled: ยกเลิกเคส
    Assigned: มอบหมายงานแล้ว
    InProgress: กำลังดำเนินการซ่อม
    UnderInspection: รอตรวจรับงาน
    RevisionRequired: สั่งแก้ไขงาน
    Closed: ปิดงานซ่อมบำรุง

    PendingReview --> Rejected: Authority rejects
    PendingReview --> Cancelled: Citizen cancels
    PendingReview --> CaseCreated: Authority approves case
    PendingReview --> Assigned: Approve & assign technician
    CaseCreated --> Assigned: Assign technician & budget
    CaseCreated --> Cancelled: Citizen / Authority cancels
    Assigned --> InProgress: Technician starts repair
    InProgress --> UnderInspection: Technician uploads proof
    UnderInspection --> RevisionRequired: Inspection fails
    RevisionRequired --> UnderInspection: Re-submit after rework
    UnderInspection --> Closed: Inspection passes
    Closed --> [*]: Citizen submits rating (1-5)
```

---

## 4. UML Sequence Diagram — End-to-End Repair Workflow

```mermaid
sequenceDiagram
    actor Citizen
    participant API as FastAPI Backend
    participant AI as RoadDamageAIService
    participant DB as SQLite (6 Tables)
    actor Authority
    actor Technician

    Citizen->>API: POST /api/cases (photo, GPS, description)
    API->>AI: analyze_image(image_path, description)
    AI-->>API: damage_type, severity, budget, bounding boxes
    API->>DB: INSERT damage_reports + ai_reports
    API-->>Citizen: 200 OK (case_id, ai_result)

    Authority->>API: POST /api/cases/{id}/approve (technician_id, budget)
    API->>DB: UPDATE status & INSERT work_orders
    API-->>Authority: 200 OK (work_order_id)

    Technician->>API: POST /api/work-orders/{wo_id}/start
    Technician->>API: POST /api/work-orders/{wo_id}/submit (after photo, notes)
    API->>DB: UPDATE work_orders & damage_reports ('รอตรวจรับงาน')

    Authority->>API: POST /api/work-orders/{wo_id}/inspect (decision='pass')
    API->>DB: UPDATE status ('ปิดงานซ่อมบำรุง')

    Citizen->>API: POST /api/cases/{id}/feedback (rating 1-5, comments)
    API->>DB: INSERT feedbacks
```

---

## 5. Relational Database Schema (ER Diagram — 6 Tables)

```mermaid
erDiagram
    users ||--o{ damage_reports : "reports (reporter_id)"
    users ||--o{ work_orders : "executes (technician_id)"
    users ||--o{ feedbacks : "submits (user_id)"
    damage_reports ||--|| ai_reports : "assessed_by (case_id)"
    damage_reports ||--o| work_orders : "dispatches (case_id)"
    damage_reports ||--o| feedbacks : "rated_by (case_id)"

    users {
        TEXT user_id PK
        TEXT citizen_id UK
        TEXT username UK
        TEXT password
        TEXT full_name
        TEXT role
    }
    departments {
        TEXT dept_id PK
        TEXT dept_name
        TEXT area_name
    }
    damage_reports {
        TEXT case_id PK
        TEXT reporter_id FK
        TEXT image_url
        REAL latitude
        REAL longitude
        TEXT status
    }
    ai_reports {
        TEXT ai_report_id PK
        TEXT case_id FK
        TEXT damage_type
        TEXT severity_level
        REAL estimated_budget
        REAL confidence_score
    }
    work_orders {
        TEXT work_order_id PK
        TEXT case_id FK
        TEXT technician_id FK
        REAL approved_budget
        TEXT status
        TEXT after_image_url
    }
    feedbacks {
        TEXT feedback_id PK
        TEXT case_id FK
        TEXT user_id FK
        INTEGER rating
        TEXT comments
    }
```

---

## 6. Basic COCOMO Estimation Summary (Organic Mode)

Using the **Basic COCOMO (Organic)** model suitable for a small academic full-stack web team:

- Formula: Effort $E = 2.4 \times (\text{KLOC})^{1.05}$ person-months, Development Time $D = 2.5 \times E^{0.38}$ months.

| Metric | Estimate | Notes |
| :--- | :--- | :--- |
| Estimated Code Size | ~3.0 KLOC | FastAPI backend, SQLite schema/seed, Jinja2/Tailwind/JS frontend |
| Mode | Organic | Small team, well-understood web domain |
| Effort ($E$) | ~7.6 person-months | Across requirements, SA diagrams, full-stack dev, and testing |
| Schedule ($D$) | ~5.4 months | Fits within a 1-semester capstone / SA project timeline |
| Average Team Size ($E / D$) | ~1.4 – 2 developers | Matches student project team scope |
