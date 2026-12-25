"""Ayarların varsayılanları ve denetimi. Home Assistant'a bağlı değildir."""

import re

KIMLIK = re.compile(r"^[a-z0-9_]{1,32}$")
SENSOR = re.compile(r"^sensor\.[a-z0-9_]+$")
RENKLER = ("kip", "turkuaz", "mavi", "mor", "yesil")
DUZENLER = ("genis", "sade")
KIPLER = ("heat", "cool", "auto", "dry", "fan_only")
FANLAR = ("auto", "low", "medium", "high")
EN_COK_KLIMA = 12
EN_COK_HAZIR = 8


class AyarHatasi(Exception):
    """Geçersiz ayar."""


def varsayilan() -> dict:
    """Yeni kurulumun ayarları."""
    return {
        "klimalar": [],
        "gorunum": {
            "renk": "kip",
            "duzen": "genis",
            "oda_sicakligi": True,
            "hazir_goster": True,
        },
        "hazir": [
            {"ad": "Kış", "kip": "heat", "derece": 24, "fan": "auto"},
            {"ad": "Yaz", "kip": "cool", "derece": 24, "fan": "auto"},
        ],
    }


def _iste(kosul: bool, metin: str) -> None:
    if not kosul:
        raise AyarHatasi(metin)


def _metin(deger, en_cok: int = 40) -> str:
    _iste(isinstance(deger, str), "Metin bekleniyordu.")
    deger = deger.strip()
    _iste(
        0 < len(deger) <= en_cok and all(ord(c) >= 32 for c in deger),
        f"Ad boş olamaz ve en fazla {en_cok} karakter olabilir.",
    )
    return deger


def _sensor(deger) -> str:
    if deger in (None, ""):
        return ""
    _iste(isinstance(deger, str) and bool(SENSOR.match(deger)), "Sensör adı geçersiz.")
    return deger


def denetle_klimalar(liste) -> list[dict]:
    """Klima listesini denetler, yalnızca bilinen alanları döndürür."""
    _iste(isinstance(liste, list) and len(liste) <= EN_COK_KLIMA, "Klima listesi geçersiz.")
    sonuc, gorulen = [], set()
    for k in liste:
        _iste(isinstance(k, dict), "Klima kaydı geçersiz.")
        kimlik = k.get("id")
        _iste(isinstance(kimlik, str) and bool(KIMLIK.match(kimlik)), "Klima kimliği geçersiz.")
        _iste(kimlik not in gorulen, "Aynı klima iki kez eklenmiş.")
        gorulen.add(kimlik)
        tuya_id = k.get("tuya_id")
        _iste(
            isinstance(tuya_id, str) and 0 < len(tuya_id) <= 64 and tuya_id.isalnum(),
            "Her klima için bir Tuya kumandası seçin.",
        )
        sonuc.append(
            {
                "id": kimlik,
                "ad": _metin(k.get("ad")),
                "tuya_id": tuya_id,
                "sicaklik": _sensor(k.get("sicaklik")),
                "nem": _sensor(k.get("nem")),
                "gizli": k.get("gizli") is True,
            }
        )
    return sonuc


def denetle_gorunum(g) -> dict:
    """Kişiselleştirme ayarlarını denetler."""
    _iste(isinstance(g, dict), "Görünüm ayarı geçersiz.")
    _iste(g.get("renk") in RENKLER, "Renk seçimi geçersiz.")
    _iste(g.get("duzen") in DUZENLER, "Düzen seçimi geçersiz.")
    for alan in ("oda_sicakligi", "hazir_goster"):
        _iste(isinstance(g.get(alan), bool), "Görünüm ayarı geçersiz.")
    return {a: g[a] for a in ("renk", "duzen", "oda_sicakligi", "hazir_goster")}


def denetle_hazir(liste) -> list[dict]:
    """Hazır ayar düğmelerini denetler."""
    _iste(isinstance(liste, list) and len(liste) <= EN_COK_HAZIR, "En fazla 8 hazır ayar olabilir.")
    sonuc = []
    for h in liste:
        _iste(isinstance(h, dict), "Hazır ayar geçersiz.")
        derece = h.get("derece")
        _iste(
            isinstance(derece, int) and not isinstance(derece, bool) and 16 <= derece <= 30,
            "Hazır ayar sıcaklığı 16 ile 30 arasında olmalı.",
        )
        _iste(h.get("kip") in KIPLER and h.get("fan") in FANLAR, "Hazır ayar kipi geçersiz.")
        sonuc.append(
            {"ad": _metin(h.get("ad"), 20), "kip": h["kip"], "derece": derece, "fan": h["fan"]}
        )
    return sonuc
