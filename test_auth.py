import os
import tempfile
import unittest

import app as app_module
import database


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_crk_memory.db")
        self.original_db_path = database.DB_PATH
        database.DB_PATH = self.db_path
        database.init_db()

    def tearDown(self):
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_register_accepts_gmail_account(self):
        client = app_module.app.test_client()

        response = client.post(
            "/register",
            json={"email": "cliente@gmail.com", "password": "CRK-Portal-2026!"},
        )

        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["user"]["email"], "cliente@gmail.com")

    def test_register_rejects_non_gmail_email(self):
        client = app_module.app.test_client()

        response = client.post(
            "/register",
            json={"email": "cliente@yahoo.com", "password": "CRK-Portal-2026!"},
        )

        self.assertEqual(response.status_code, 400)
        data = response.get_json()
        self.assertFalse(data["success"])
        self.assertIn("Gmail", data["error"])


if __name__ == "__main__":
    unittest.main()
