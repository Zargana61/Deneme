from unittest.mock import Mock, patch

from tools.set_sa_password import set_sa_password, validate_password


def test_validate_password_requires_strong_secret():
    assert validate_password("zayıf")
    assert validate_password("ShortPassword123!") == []
    assert validate_password("shortpassword123!")


def test_set_sa_password_updates_account_and_role_without_plaintext_sql():
    connection = Mock()
    cursor = connection.cursor.return_value
    cursor.fetchone.side_effect = [
        {"User_Id": 8, "KullaniciAdi": "sa", "YetkiKodu": "USER", "Aktifmi": 1},
        {"adet": 1},
    ]
    with patch("tools.set_sa_password.mysql.connector.connect", return_value=connection), patch(
        "tools.set_sa_password.generate_password_hash", return_value="scrypt:hash"
    ):
        user_id = set_sa_password("sa", "StrongPassword123!")

    assert user_id == 8
    connection.commit.assert_called_once()
    sql_calls = [call.args[0] for call in cursor.execute.call_args_list]
    assert any("UPDATE Tbl_900_Kullanicilar" in sql for sql in sql_calls)
    assert any("INSERT INTO Tbl_900_KullaniciRol" in sql for sql in sql_calls)
    assert all("StrongPassword123!" not in sql for sql in sql_calls)


def test_set_sa_password_rolls_back_on_unknown_user():
    connection = Mock()
    cursor = connection.cursor.return_value
    cursor.fetchone.return_value = None
    with patch("tools.set_sa_password.mysql.connector.connect", return_value=connection):
        try:
            set_sa_password("olmayan", "StrongPassword123!")
        except RuntimeError as exc:
            assert "Kullanıcı bulunamadı" in str(exc)
        else:
            raise AssertionError("Bilinmeyen kullanıcı için hata bekleniyordu")
    connection.rollback.assert_called_once()
