import os
import shutil
import uuid
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.database import get_db, init_db

# ตั้งค่า path สำหรับไฟล์ static, templates และโฟลเดอร์เก็บรูปอัปโหลด
BASE_DIR = os.path.dirname(__file__)
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
UPLOADS_DIR = os.path.join(STATIC_DIR, "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

# สร้างฐานข้อมูลและข้อมูลตัวอย่างทันทีที่เปิดแอป
init_db()

app = FastAPI(title="FixTogether - ระบบแจ้งซ่อมถนน")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)


# =========================================================
# 1. Helper Functions (ฟังก์ชันช่วยทำงาน)
# =========================================================
def classify_damage(description: str, image_name: str = ""):
    """
    ช่วยจัดประเภทความเสียหายและประเมินงบประมาณเบื้องต้นจากคำสำคัญ (Rule-based)
    * ออกแบบแยกเป็นฟังก์ชันไว้ เพื่อในอนาคตสามารถเปลี่ยนไปเรียกโมเดล AI จริงได้ง่าย
    """
    text = f"{description} {image_name}".lower()

    if "แตก" in text or "crack" in text:
        return "ผิวถนนแตกร้าว", "ปานกลาง", 10000
    elif "ทรุด" in text or "แอ่ง" in text or "depression" in text:
        return "ผิวทางทรุดตัว", "สูง", 22000
    elif "ลึก" in text or "อันตราย" in text or "พัง" in text:
        return "หลุมบ่อขนาดใหญ่ (เร่งด่วน)", "วิกฤต", 30000
    else:
        return "หลุมบ่อบนผิวจราจร", "ปานกลาง", 12000


def save_uploaded_image(file: UploadFile, prefix: str) -> str:
    """บันทึกรูปภาพที่อัปโหลดลงโฟลเดอร์ static/uploads แล้วคืนค่า URL"""
    ext = os.path.splitext(file.filename)[1] or ".jpg"
    filename = f"{prefix}_{uuid.uuid4().hex[:8]}{ext}"
    save_path = os.path.join(UPLOADS_DIR, filename)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return f"/static/uploads/{filename}"


# =========================================================
# 2. Request Models (รูปแบบข้อมูล JSON ที่รับจากหน้าเว็บ)
# =========================================================
class LoginBody(BaseModel):
    username: str
    password: str


class RegisterBody(BaseModel):
    username: str
    password: str
    full_name: str


class AssignBody(BaseModel):
    technician_id: int


class ReviewBody(BaseModel):
    decision: str  # "pass" หรือ "revise"


class FeedbackBody(BaseModel):
    rating: int
    feedback: str = ""


# =========================================================
# 3. หน้าเว็บหลัก (Frontend)
# =========================================================
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={})


# =========================================================
# 4. ระบบสมาชิก (Login / Register)
# =========================================================
@app.post("/api/login")
def login(body: LoginBody):
    conn = get_db()
    user = conn.execute(
        "SELECT id, username, full_name, role FROM users WHERE username = ? AND password = ?",
        (body.username.strip(), body.password.strip()),
    ).fetchone()
    conn.close()

    if not user:
        raise HTTPException(status_code=401, detail="ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง")

    return {"user": dict(user)}


@app.post("/api/register")
def register(body: RegisterBody):
    username = body.username.strip()
    full_name = body.full_name.strip()
    password = body.password.strip()

    if not username or not full_name or not password:
        raise HTTPException(status_code=400, detail="กรุณากรอกข้อมูลให้ครบทุกช่อง")

    conn = get_db()
    exists = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    if exists:
        conn.close()
        raise HTTPException(status_code=400, detail="ชื่อผู้ใช้นี้มีในระบบแล้ว")

    cur = conn.execute(
        "INSERT INTO users (username, password, full_name, role) VALUES (?, ?, ?, 'citizen')",
        (username, password, full_name),
    )
    conn.commit()
    user = conn.execute(
        "SELECT id, username, full_name, role FROM users WHERE id = ?",
        (cur.lastrowid,),
    ).fetchone()
    conn.close()

    return {"user": dict(user)}


@app.get("/api/technicians")
def get_technicians():
    """ดึงรายชื่อทีมช่างทั้งหมด สำหรับให้เจ้าหน้าที่เลือกมอบหมายงาน"""
    conn = get_db()
    rows = conn.execute(
        "SELECT id, full_name FROM users WHERE role = 'technician'"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# =========================================================
# 5. สถิติ Dashboard
# =========================================================
@app.get("/api/stats")
def get_stats():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
    pending = conn.execute("SELECT COUNT(*) FROM reports WHERE status = 'รอตรวจสอบ'").fetchone()[0]
    in_progress = conn.execute(
        "SELECT COUNT(*) FROM reports WHERE status IN ('กำลังซ่อม', 'รอตรวจรับ')"
    ).fetchone()[0]
    completed = conn.execute("SELECT COUNT(*) FROM reports WHERE status = 'เสร็จสิ้น'").fetchone()[0]
    conn.close()

    return {
        "total": total,
        "pending": pending,
        "in_progress": in_progress,
        "completed": completed,
    }


# =========================================================
# 6. จัดการรายการแจ้งซ่อม (CRUD + Workflow)
# =========================================================
@app.get("/api/reports")
def list_reports(
    status: Optional[str] = None,
    reporter_id: Optional[int] = None,
    technician_id: Optional[int] = None,
):
    """ดึงรายการแจ้งซ่อมทั้งหมด สามารถกรองตามสถานะ ผู้แจ้ง หรือช่างได้"""
    conn = get_db()
    query = """
        SELECT r.*,
               u1.full_name AS reporter_name,
               u2.full_name AS technician_name
        FROM reports r
        LEFT JOIN users u1 ON r.reporter_id = u1.id
        LEFT JOIN users u2 ON r.technician_id = u2.id
        WHERE 1=1
    """
    params = []

    if status:
        query += " AND r.status = ?"
        params.append(status)
    if reporter_id:
        query += " AND r.reporter_id = ?"
        params.append(reporter_id)
    if technician_id:
        query += " AND r.technician_id = ?"
        params.append(technician_id)

    query += " ORDER BY r.id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/reports")
def create_report(
    reporter_id: int = Form(...),
    location: str = Form(...),
    description: str = Form(...),
    image: Optional[UploadFile] = File(None),
    sample_image: Optional[str] = Form(None),
):
    """ประชาชนสร้างรายการแจ้งซ่อมถนนใหม่"""
    if image and image.filename:
        image_url = save_uploaded_image(image, "before")
        img_name = image.filename
    elif sample_image:
        image_url = sample_image
        img_name = sample_image
    else:
        image_url = "/static/sample_images/pothole_1.jpg"
        img_name = "pothole_1.jpg"

    # ประเมินประเภทความเสียหาย ความรุนแรง และงบประมาณเบื้องต้น
    damage_type, severity, budget = classify_damage(description, img_name)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    conn = get_db()
    cur = conn.execute(
        """
        INSERT INTO reports (
            location, description, damage_type, severity, estimated_budget,
            before_image, status, reporter_id, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, 'รอตรวจสอบ', ?, ?)
        """,
        (location.strip(), description.strip(), damage_type, severity, budget, image_url, reporter_id, now),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()

    return {"id": new_id, "damage_type": damage_type, "severity": severity, "estimated_budget": budget}


@app.delete("/api/reports/{report_id}")
def delete_report(report_id: int):
    """ประชาชนลบ/ยกเลิกรายการแจ้งซ่อม (ทำได้เฉพาะเคสที่ยัง 'รอตรวจสอบ')"""
    conn = get_db()
    report = conn.execute("SELECT status FROM reports WHERE id = ?", (report_id,)).fetchone()
    if not report:
        conn.close()
        raise HTTPException(status_code=404, detail="ไม่พบรายการแจ้งซ่อม")
    if report["status"] != "รอตรวจสอบ":
        conn.close()
        raise HTTPException(status_code=400, detail="ยกเลิกได้เฉพาะเคสที่ยังรอตรวจสอบเท่านั้น")

    conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))
    conn.commit()
    conn.close()
    return {"message": "ยกเลิกรายการเรียบร้อยแล้ว"}


@app.post("/api/reports/{report_id}/assign")
def assign_technician(report_id: int, body: AssignBody):
    """เจ้าหน้าที่มอบหมายงานให้ช่าง -> เปลี่ยนสถานะเป็น 'กำลังซ่อม'"""
    conn = get_db()
    conn.execute(
        "UPDATE reports SET technician_id = ?, status = 'กำลังซ่อม' WHERE id = ?",
        (body.technician_id, report_id),
    )
    conn.commit()
    conn.close()
    return {"message": "มอบหมายงานให้ช่างเรียบร้อยแล้ว"}


@app.post("/api/reports/{report_id}/reject")
def reject_report(report_id: int):
    """เจ้าหน้าที่ปฏิเสธเคส -> เปลี่ยนสถานะเป็น 'ปฏิเสธ'"""
    conn = get_db()
    conn.execute("UPDATE reports SET status = 'ปฏิเสธ' WHERE id = ?", (report_id,))
    conn.commit()
    conn.close()
    return {"message": "ปฏิเสธเคสเรียบร้อยแล้ว"}


@app.post("/api/reports/{report_id}/submit")
def submit_repair(
    report_id: int,
    repair_note: str = Form(...),
    image: Optional[UploadFile] = File(None),
    sample_image: Optional[str] = Form(None),
):
    """ช่างส่งงานซ่อมพร้อมรูปหลังซ่อม -> เปลี่ยนสถานะเป็น 'รอตรวจรับ'"""
    if image and image.filename:
        after_url = save_uploaded_image(image, "after")
    elif sample_image:
        after_url = sample_image
    else:
        after_url = "/static/sample_images/pothole_1_repaired.jpg"

    conn = get_db()
    conn.execute(
        "UPDATE reports SET after_image = ?, repair_note = ?, status = 'รอตรวจรับ' WHERE id = ?",
        (after_url, repair_note.strip(), report_id),
    )
    conn.commit()
    conn.close()
    return {"message": "ส่งมอบงานซ่อมเรียบร้อยแล้ว รอเจ้าหน้าที่ตรวจรับ"}


@app.post("/api/reports/{report_id}/review")
def review_repair(report_id: int, body: ReviewBody):
    """เจ้าหน้าที่ตรวจรับงาน: ผ่าน ('เสร็จสิ้น') หรือ ส่งกลับแก้ ('กำลังซ่อม')"""
    new_status = "เสร็จสิ้น" if body.decision == "pass" else "กำลังซ่อม"
    conn = get_db()
    conn.execute("UPDATE reports SET status = ? WHERE id = ?", (new_status, report_id))
    conn.commit()
    conn.close()
    return {"message": f"อัปเดตสถานะเป็น '{new_status}' เรียบร้อยแล้ว"}


@app.post("/api/reports/{report_id}/feedback")
def submit_feedback(report_id: int, body: FeedbackBody):
    """ประชาชนให้คะแนนความพึงพอใจ (1-5 ดาว) หลังงานเสร็จสิ้น"""
    conn = get_db()
    conn.execute(
        "UPDATE reports SET rating = ?, feedback = ? WHERE id = ?",
        (body.rating, body.feedback.strip(), report_id),
    )
    conn.commit()
    conn.close()
    return {"message": "ขอบคุณสำหรับการประเมินความพึงพอใจ"}
