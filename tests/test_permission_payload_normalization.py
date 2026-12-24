import unittest
from unittest.mock import Mock, patch

from services.permission_service import update_user_permission


class PermissionPayloadNormalizationTests(unittest.TestCase):
    def test_ui_column_names_are_accepted_and_saved_as_enabled(self):
        fake_conn = Mock()
        fake_cursor = fake_conn.cursor.return_value
        payload = {
            "Goruntule": 1,
            "Ekle": 1,
            "Guncelle": 1,
            "Sil": 1,
            "Export": 1,
            "Rapor": 1,
        }

        with patch("services.permission_service.get_db_connection", return_value=fake_conn):
            result = update_user_permission(9, "CARI", payload, 1)

        self.assertTrue(result["success"])
        self.assertEqual(
            result["permissions"],
            {
                "Goruntule": 1,
                "Ekle": 1,
                "Guncelle": 1,
                "Sil": 1,
                "Export": 1,
                "Rapor": 1,
            },
        )
        params = fake_cursor.execute.call_args[0][1]
        self.assertEqual(params[0:8], (9, "CARI", 1, 1, 1, 1, 1, 1))
        fake_conn.commit.assert_called_once()

    def test_uppercase_action_codes_remain_supported(self):
        fake_conn = Mock()
        fake_cursor = fake_conn.cursor.return_value
        payload = {"GORUNTULE": 1, "EKLE": 1}

        with patch("services.permission_service.get_db_connection", return_value=fake_conn):
            result = update_user_permission(9, "CARI", payload, 1)

        self.assertTrue(result["success"])
        self.assertEqual(result["permissions"]["Goruntule"], 1)
        self.assertEqual(result["permissions"]["Ekle"], 1)
        params = fake_cursor.execute.call_args[0][1]
        self.assertEqual(params[0:5], (9, "CARI", 1, 1, 0))


if __name__ == "__main__":
    unittest.main()
