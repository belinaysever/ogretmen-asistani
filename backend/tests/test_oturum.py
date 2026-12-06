"""Gerçek kimlik doğrulama: şifre, imzalı oturum anahtarı, süre, kilit (rapor §4, §9)."""
import pytest

from app.api.routes import kullanicilar
from app.core import guvenlik
from app.core.config import settings
from app.models import DenetimKaydi
from app.seed import DEMO_SIFRE


@pytest.fixture()
def uretim_kimligi(monkeypatch):
    """Başlıkla kimlik kısa yolunu kapatır (üretim davranışı)."""
    monkeypatch.setattr(settings, "gelistirme_kimlik_basligi", False)
    kullanicilar._hatalar.clear()


def _giris(client, ad="ayse", sifre=DEMO_SIFRE):
    return client.post("/oturum/giris", json={"kullanici_adi": ad, "sifre": sifre})


def test_sifre_ozeti():
    h = guvenlik.sifre_hashle("gizli")
    assert "gizli" not in h and guvenlik.sifre_dogrula("gizli", h)
    assert not guvenlik.sifre_dogrula("Gizli", h) and not guvenlik.sifre_dogrula("x", "bozuk")
    assert guvenlik.sifre_hashle("gizli") != h  # tuz her seferinde farklı


def test_giris_ve_anahtarla_erisim(client, uretim_kimligi):
    r = _giris(client)
    assert r.status_code == 200 and r.json()["kullanici"]["rol"] == "ogretmen"
    tok = r.json()["token"]
    assert client.get("/dersler", headers={"Authorization": f"Bearer {tok}"}).status_code == 200
    assert client.get("/dersler").status_code == 401


def test_baslikla_kimlik_taklidi_uretimde_calismaz(client, uretim_kimligi):
    assert client.get("/dersler", headers={"X-Kullanici-Id": "1"}).status_code == 401


def test_hatali_sifre_ve_kilit(client, db, uretim_kimligi):
    for _ in range(5):
        assert _giris(client, sifre="yanlis").status_code == 401
    assert _giris(client).status_code == 429  # doğru şifre de kilit süresince reddedilir
    assert db.query(DenetimKaydi).filter_by(islem="oturum_ac", sonuc="reddedildi").count() == 5
    # Çift denetim kaydı yazılmamalı (global 401 handler tekrar yazmamalı)
    assert db.query(DenetimKaydi).filter_by(sonuc="reddedildi").count() == 5


def test_kullanici_adi_ifsa_edilmez(client, uretim_kimligi):
    a = _giris(client, ad="olmayan").json()["detail"]
    b = _giris(client, sifre="yanlis").json()["detail"]
    assert a == b


def test_sahte_ve_suresi_dolmus_anahtar(client, uretim_kimligi):
    tok = guvenlik.token_uret(1)
    bas, yuk, imza = tok.split(".")
    yuk_sahte = guvenlik._b64(b'{"sub":"3","exp":9999999999}')  # rolü yönetici olan kullanıcıya geçiş
    sahte = f"{bas}.{yuk_sahte}.{imza}"
    assert client.get("/ben", headers={"Authorization": f"Bearer {sahte}"}).status_code == 401
    eski = guvenlik.token_uret(1, sure_dakika=-1)
    assert client.get("/ben", headers={"Authorization": f"Bearer {eski}"}).status_code == 401


def test_kapatilan_hesap_aninda_duser(client, db, uretim_kimligi):
    from app.models import Kullanici

    tok = _giris(client).json()["token"]
    k = db.get(Kullanici, 1)
    k.aktif = False
    db.commit()
    assert client.get("/ben", headers={"Authorization": f"Bearer {tok}"}).status_code == 401
