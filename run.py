import uvicorn
from app.database import init_db

if __name__ == "__main__":
    # สร้างตารางและข้อมูลตัวอย่าง (ถ้ายังไม่มี)
    init_db()

    print("==============================================")
    print("  FixTogether - ระบบแจ้งซ่อมถนน (Web App)")
    print("  เปิดเว็บที่: http://localhost:8000")
    print("  บัญชีทดสอบ (รหัสผ่านทุกบัญชี: 1234):")
    print("   - ประชาชน:   somchai")
    print("   - เจ้าหน้าที่: admin")
    print("   - ทีมช่าง:    tech1 / tech2")
    print("==============================================")

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
