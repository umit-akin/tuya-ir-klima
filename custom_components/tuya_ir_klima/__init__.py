"""Tuya IR Klima: Tuya kızılötesi vericilerindeki klima kumandalarını Home Assistant klimasına çevirir."""

from datetime import timedelta

from homeassistant.const import Platform
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.event import async_track_time_interval

from . import websocket
from .const import DOMAIN
from .kopru import TuyaKopru

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.CLIMATE]
YOKLAMA = timedelta(seconds=30)


async def async_setup(hass, config) -> bool:
    """WebSocket komutlarını tanıtır."""
    websocket.kaydet(hass)
    return True


async def async_setup_entry(hass, entry) -> None:
    """Tuya oturumuna bağlanır ve klimaları oluşturur."""
    klimalar = entry.options["klimalar"]
    kopru = TuyaKopru(hass, [k["tuya_id"] for k in klimalar])
    entry.runtime_data = kopru
    _eskileri_sil(hass, entry, {k["id"] for k in klimalar})
    await kopru.baglan()
    entry.async_on_unload(kopru.ayril)
    entry.async_on_unload(async_track_time_interval(hass, kopru.baglan, YOKLAMA))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(hass, entry) -> None:
    """Klimaları kaldırır."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)


def _eskileri_sil(hass, entry, kalan: set[str]) -> None:
    """Listeden çıkarılan klimaların aygıt kaydını siler."""
    kayit = dr.async_get(hass)
    for aygit in dr.async_entries_for_config_entry(kayit, entry.entry_id):
        if not any(alan == DOMAIN and kimlik in kalan for alan, kimlik in aygit.identifiers):
            kayit.async_remove_device(aygit.id)
