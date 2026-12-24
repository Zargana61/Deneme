from cari.services import cari_audit_operation_label


def test_known_audit_operation_codes_are_turkish():
    assert cari_audit_operation_label("CONTACT_CHANNEL_VERIFY") == "İletişim kanalı doğrulandı"
    assert cari_audit_operation_label("CONTACT_PERSON_CREATE") == "Firma kontağı eklendi"
    assert cari_audit_operation_label("ADDRESS_UPDATE") == "Adres güncellendi"
    assert cari_audit_operation_label("UPDATE") == "Cari kartı güncellendi"


def test_unknown_audit_operation_code_never_leaks_technical_code():
    assert cari_audit_operation_label("NEW_FUTURE_OPERATION") == "Değişiklik kaydı"
    assert cari_audit_operation_label(None) == "Değişiklik kaydı"
