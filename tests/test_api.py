import os
import tempfile
import unittest
from fastapi.testclient import TestClient

import app.database as database
import app.seed_data as seed_data
from app.main import app


class FixTogetherWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.test_db = os.path.join(self.tmp_dir.name, "test_fixtogether.db")
        database.DB_PATH = self.test_db
        seed_data.seed()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.tmp_dir.cleanup()

    def test_health_home_and_dashboard_stats(self):
        res_home = self.client.get("/")
        self.assertEqual(res_home.status_code, 200)

        res_stats = self.client.get("/api/dashboard/stats")
        self.assertEqual(res_stats.status_code, 200)
        stats = res_stats.json()
        self.assertGreaterEqual(stats["total_cases"], 12)
        self.assertIn("severity_dist", stats)

    def test_login_verifies_hashed_password_and_hides_password(self):
        conn = database.get_db_connection()
        stored_pw = conn.execute("SELECT password FROM users WHERE username = 'somchai'").fetchone()["password"]
        conn.close()
        self.assertTrue(stored_pw.startswith("pbkdf2_sha256$"))

        ok = self.client.post("/api/auth/login", json={"username": "somchai", "password": "1234"})
        self.assertEqual(ok.status_code, 200)
        self.assertNotIn("password", ok.json()["user"])
        self.assertEqual(ok.json()["user"]["role"], "citizen")

        bad = self.client.post("/api/auth/login", json={"username": "somchai", "password": "wrong"})
        self.assertEqual(bad.status_code, 401)

    def test_end_to_end_three_role_repair_lifecycle(self):
        # 1. Citizen creates a road damage report
        create_res = self.client.post(
            "/api/cases",
            data={
                "reporter_id": "U001",
                "reporter_name": "นายสมชาย รักสะอาด",
                "description": "ถนนทรุดตัวเป็นแอ่งลึก หน้าปากซอย",
                "latitude": "13.7563",
                "longitude": "100.5018",
                "location_address": "ถนนสุขุมวิท กรุงเทพฯ",
                "sample_image_url": "/static/sample_images/depression_1.jpg",
            },
        )
        self.assertEqual(create_res.status_code, 200)
        case_id = create_res.json()["case_id"]
        self.assertIn("ai_result", create_res.json())

        # 2. Authority approves and assigns a technician
        approve_res = self.client.post(
            f"/api/cases/{case_id}/approve",
            json={"technician_id": "U003", "approved_budget": 18500.0},
        )
        self.assertEqual(approve_res.status_code, 200)
        wo_id = approve_res.json()["work_order_id"]

        # Duplicate approval should return 400 (not 500)
        dup_res = self.client.post(
            f"/api/cases/{case_id}/approve",
            json={"technician_id": "U003", "approved_budget": 18500.0},
        )
        self.assertEqual(dup_res.status_code, 400)

        # 3. Technician starts and submits repair proof
        self.assertEqual(self.client.post(f"/api/work-orders/{wo_id}/start").status_code, 200)
        submit_res = self.client.post(
            f"/api/work-orders/{wo_id}/submit",
            data={
                "repair_notes": "ปรับระดับและปูยางมะตอยเรียบร้อย",
                "sample_after_image_url": "/static/sample_images/depression_1_repaired.jpg",
            },
        )
        self.assertEqual(submit_res.status_code, 200)

        # 4. Authority inspects and passes work order
        inspect_res = self.client.post(
            f"/api/work-orders/{wo_id}/inspect",
            json={"decision": "pass", "notes": "เรียบร้อยตามมาตรฐาน"},
        )
        self.assertEqual(inspect_res.status_code, 200)

        # 5. Citizen submits feedback (invalid rating rejected, valid accepted, duplicate rejected)
        bad_rating = self.client.post(
            f"/api/cases/{case_id}/feedback",
            json={"user_id": "U001", "user_name": "นายสมชาย", "rating": 9, "comments": "เกินช่วง"},
        )
        self.assertEqual(bad_rating.status_code, 400)

        good_fb = self.client.post(
            f"/api/cases/{case_id}/feedback",
            json={"user_id": "U001", "user_name": "นายสมชาย", "rating": 5, "comments": "ซ่อมไวมาก"},
        )
        self.assertEqual(good_fb.status_code, 200)

        dup_fb = self.client.post(
            f"/api/cases/{case_id}/feedback",
            json={"user_id": "U001", "user_name": "นายสมชาย", "rating": 4, "comments": "ซ้ำ"},
        )
        self.assertEqual(dup_fb.status_code, 400)

    def test_invalid_file_upload_extension_rejected(self):
        res = self.client.post(
            "/api/cases",
            data={
                "reporter_id": "U001",
                "reporter_name": "นายสมชาย รักสะอาด",
                "description": "ทดสอบอัปโหลดไฟล์ที่ไม่ใช่รูป",
                "latitude": "13.75",
                "longitude": "100.50",
                "location_address": "กรุงเทพฯ",
            },
            files={"image": ("malicious.exe", b"not-an-image", "application/octet-stream")},
        )
        self.assertEqual(res.status_code, 400)


if __name__ == "__main__":
    unittest.main()
