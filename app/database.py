import os
import sqlite3
from datetime import datetime

# เก็บไฟล์ฐานข้อมูล SQLite ไว้ในโฟลเดอร์ app/
DB_PATH = os.path.join(os.path.dirname(__file__), "fixtogether.db")


def get_db():
    """เปิดการเชื่อมต่อฐานข้อมูล SQLite และคืนค่าแถวเป็นแบบ dict (sqlite3.Row)"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """สร้างตาราง users และ reports พร้อมใส่ข้อมูลตัวอย่างหากยังไม่มีข้อมูล"""
    conn = get_db()
    cur = conn.cursor()

    # ตารางที่ 1: ผู้ใช้งาน (ประชาชน, เจ้าหน้าที่, ช่าง)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL  -- 'citizen', 'authority', 'technician'
        )
    """)

    # ตารางที่ 2: รายการแจ้งซ่อมถนน
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            description TEXT NOT NULL,
            damage_type TEXT NOT NULL,
            severity TEXT NOT NULL,          -- 'ปานกลาง', 'สูง', 'วิกฤต'
            estimated_budget INTEGER NOT NULL,
            before_image TEXT NOT NULL,
            after_image TEXT,
            status TEXT NOT NULL,            -- 'รอตรวจสอบ', 'กำลังซ่อม', 'รอตรวจรับ', 'เสร็จสิ้น', 'ปฏิเสธ'
            reporter_id INTEGER NOT NULL,
            technician_id INTEGER,
            repair_note TEXT,
            rating INTEGER,
            feedback TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (reporter_id) REFERENCES users(id),
            FOREIGN KEY (technician_id) REFERENCES users(id)
        )
    """)

    # ถ้ายังไม่มีผู้ใช้ในระบบ ให้สร้างข้อมูลตัวอย่าง (Seed Data)
    user_count = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        seed_demo_data(cur)

    conn.commit()
    conn.close()


def seed_demo_data(cur):
    """ใส่ข้อมูลตัวอย่างสำหรับทดสอบและพรีเซนต์"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # 1. บัญชีตัวอย่าง 4 บัญชี (รหัสผ่านทุกบัญชีคือ 1234)
    users = [
        ("somchai", "1234", "นายสมชาย ใจดี", "citizen"),
        ("admin", "1234", "น.ส.วิภาดา (เจ้าหน้าที่เขต)", "authority"),
        ("tech1", "1234", "นายเอกชัย (ทีมช่าง 1)", "technician"),
        ("tech2", "1234", "นายสมพงษ์ (ทีมช่าง 2)", "technician"),
    ]
    cur.executemany(
        "INSERT INTO users (username, password, full_name, role) VALUES (?, ?, ?, ?)",
        users,
    )

    # 2. เคสตัวอย่าง 5 เคส ครบทุกสถานะ (id 1 = somchai, 3 = tech1, 4 = tech2)
    reports = [
        (
            "ถ.พหลโยธิน หน้าสวนจตุจักร",
            "หลุมบ่อลึกกลางเลนซ้าย รถต้องหักหลบ เสี่ยงเกิดอุบัติเหตุ",
            "หลุมบ่อบนผิวจราจร",
            "สูง",
            15000,
            "/static/sample_images/pothole_1.jpg",
            "/static/sample_images/pothole_1_repaired.jpg",
            "เสร็จสิ้น",
            1,
            3,
            "ลงยางมะตอยผสมร้อนและบดอัดเรียบร้อยแล้ว",
            5,
            "ซ่อมไวมากครับ ถนนเรียบปลอดภัยแล้ว",
            now,
        ),
        (
            "ถ.สุขุมวิท ซอย 21 (อโศก)",
            "ผิวถนนแตกลายงาเป็นบริเวณกว้าง มีเศษหินกระเด็น",
            "ผิวถนนแตกร้าว",
            "ปานกลาง",
            10000,
            "/static/sample_images/crack_1.jpg",
            None,
            "กำลังซ่อม",
            1,
            3,
            None,
            None,
            None,
            now,
        ),
        (
            "ถ.พระราม 4 หน้าสวนลุมพินี",
            "ถนนทรุดตัวเป็นแอ่งกว้าง ฝนตกน้ำขัง",
            "ผิวทางทรุดตัว",
            "สูง",
            22000,
            "/static/sample_images/depression_1.jpg",
            "/static/sample_images/depression_1_repaired.jpg",
            "รอตรวจรับ",
            1,
            4,
            "ปรับระดับพื้นและลาดยางใหม่เรียบร้อย พร้อมตรวจรับครับ",
            None,
            None,
            now,
        ),
        (
            "ถ.วิภาวดีรังสิต ใกล้แยกลาดพร้าว",
            "หลุมลึกใต้สะพานลอย กลางคืนมองไม่เห็น อันตรายมาก",
            "หลุมบ่อขนาดใหญ่ (เร่งด่วน)",
            "วิกฤต",
            30000,
            "/static/sample_images/pothole_1.jpg",
            None,
            "รอตรวจสอบ",
            1,
            None,
            None,
            None,
            None,
            now,
        ),
        (
            "ถ.รัชดาภิเษก หน้าโรงเรียนเตรียมอุดมฯ",
            "หลุมหน้าทางม้าลาย เด็กนักเรียนเดินข้ามลำบาก",
            "หลุมบ่อบนผิวจราจร",
            "สูง",
            15000,
            "/static/sample_images/pothole_1.jpg",
            "/static/sample_images/repair_asphalt_hotmix.jpg",
            "เสร็จสิ้น",
            1,
            3,
            "ซ่อมผิวถนนและตีเส้นทางม้าลายใหม่เรียบร้อย",
            None,  # ยังไม่รีวิว เพื่อให้ลองกดให้คะแนนได้
            None,
            now,
        ),
    ]

    cur.executemany(
        """
        INSERT INTO reports (
            location, description, damage_type, severity, estimated_budget,
            before_image, after_image, status, reporter_id, technician_id,
            repair_note, rating, feedback, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        reports,
    )
