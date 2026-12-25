"""Klima kartının kullandığı WebSocket komutları."""

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import callback

from .ayar import AyarHatasi, denetle_gorunum, denetle_hazir, denetle_klimalar
from .const import DOMAIN, KOD_AC, KOD_FAN, KOD_KAPAT, KOD_KIP, KOD_SICAKLIK, KODLAR, SURUM
from .kopru import KomutHatasi

DENETIM = {
    "klimalar": denetle_klimalar,
    "gorunum": denetle_gorunum,
    "hazir": denetle_hazir,
}
SINIR = {KOD_KIP: (0, 4), KOD_SICAKLIK: (16, 30), KOD_FAN: (0, 3)}


def kaydet(hass) -> None:
    """Komutları tanıtır."""
    for komut in (ws_ayar, ws_ayar_kaydet, ws_gelistirici, ws_dene, ws_duzelt):
        websocket_api.async_register_command(hass, komut)


def _giris(hass, connection, msg):
    """Yüklü kurulumu döndürür; yoksa hatayı bildirip None döndürür."""
    for giris in hass.config_entries.async_entries(DOMAIN):
        if giris.state is ConfigEntryState.LOADED:
            return giris
    connection.send_error(msg["id"], "yuklu_degil", "Tuya IR Klima entegrasyonu yüklü değil.")
    return None


def _ozet(giris) -> dict:
    kopru = giris.runtime_data
    return {
        "surum": SURUM,
        "gorunum": giris.options["gorunum"],
        "hazir": giris.options["hazir"],
        "klimalar": [
            {**k, "entity_id": getattr(kopru.varliklar.get(k["id"]), "entity_id", None)}
            for k in giris.options["klimalar"]
        ],
    }


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/ayar"})
@callback
def ws_ayar(hass, connection, msg):
    """Kartın çizimi için gereken ayarlar."""
    if giris := _giris(hass, connection, msg):
        connection.send_result(msg["id"], _ozet(giris))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/ayar_kaydet",
        vol.Optional("klimalar"): list,
        vol.Optional("gorunum"): dict,
        vol.Optional("hazir"): list,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_ayar_kaydet(hass, connection, msg):
    """Verilen bölümleri denetleyip kaydeder."""
    if not (giris := _giris(hass, connection, msg)):
        return
    try:
        yeni = {ad: islev(msg[ad]) for ad, islev in DENETIM.items() if ad in msg}
    except AyarHatasi as err:
        connection.send_error(msg["id"], "gecersiz_ayar", str(err))
        return
    klima_degisti = "klimalar" in yeni and yeni["klimalar"] != giris.options["klimalar"]
    hass.config_entries.async_update_entry(giris, options={**giris.options, **yeni})
    if klima_degisti:
        await hass.config_entries.async_reload(giris.entry_id)
        if not (giris := _giris(hass, connection, msg)):
            return
    connection.send_result(msg["id"], _ozet(giris))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/gelistirici"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_gelistirici(hass, connection, msg):
    """Bağlantı durumu, kumandalar ve komut günlüğü."""
    if giris := _giris(hass, connection, msg):
        connection.send_result(msg["id"], await giris.runtime_data.dokum())


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/dene",
        vol.Required("tuya_id"): str,
        vol.Required("kod"): vol.In(KODLAR),
        vol.Optional("deger"): int,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_dene(hass, connection, msg):
    """Seçilen kumandaya tek komut gönderir."""
    if not (giris := _giris(hass, connection, msg)):
        return
    kod, deger = msg["kod"], msg.get("deger")
    if kod in (KOD_AC, KOD_KAPAT):
        deger = kod
    elif deger is None or not SINIR[kod][0] <= deger <= SINIR[kod][1]:
        connection.send_error(msg["id"], "gecersiz_deger", "Komut değeri sınırların dışında.")
        return
    try:
        ms = await giris.runtime_data.gonder(msg["tuya_id"], kod, deger)
    except KomutHatasi as err:
        connection.send_error(msg["id"], "komut_hatasi", str(err))
    else:
        connection.send_result(msg["id"], {"ms": ms})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/duzelt",
        vol.Required("id"): str,
        vol.Required("acik"): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_duzelt(hass, connection, msg):
    """Komut göndermeden açık/kapalı bilgisini düzeltir."""
    if not (giris := _giris(hass, connection, msg)):
        return
    if (varlik := giris.runtime_data.varliklar.get(msg["id"])) is None:
        connection.send_error(msg["id"], "bulunamadi", "Klima bulunamadı.")
        return
    varlik.durumu_duzelt(msg["acik"])
    connection.send_result(msg["id"])
