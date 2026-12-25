"""Kızılötesi kumandalı klimalar için climate varlıkları."""

import json

from homeassistant.components.climate import (
    ATTR_FAN_MODE,
    ATTR_HVAC_MODE,
    FAN_AUTO,
    FAN_HIGH,
    FAN_LOW,
    FAN_MEDIUM,
    ClimateEntityFeature,
    HVACMode,
    RestoreClimate,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
    DOMAIN,
    DURUM_FAN,
    DURUM_GUC,
    DURUM_KIP,
    DURUM_SICAKLIK,
    KOD_AC,
    KOD_FAN,
    KOD_KAPAT,
    KOD_KIP,
    KOD_SICAKLIK,
)
from .kopru import KomutHatasi

KIP = {
    0: HVACMode.COOL,
    1: HVACMode.HEAT,
    2: HVACMode.AUTO,
    3: HVACMode.FAN_ONLY,
    4: HVACMode.DRY,
}
KIP_NO = {v: k for k, v in KIP.items()}
FAN = {0: FAN_AUTO, 1: FAN_LOW, 2: FAN_MEDIUM, 3: FAN_HIGH}
FAN_NO = {v: k for k, v in FAN.items()}
VARSAYILAN_DERECE = 24


def _tam(deger) -> int | None:
    try:
        return int(float(deger))
    except (TypeError, ValueError):
        return None


def _acik(deger) -> bool:
    if isinstance(deger, str):
        return deger.strip().lower() in ("1", "true", "on")
    return bool(deger)


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Ayarlardaki her klima için bir varlık oluşturur."""
    async_add_entities(Klima(entry.runtime_data, k) for k in entry.options["klimalar"])


class Klima(RestoreClimate):
    """Tuya kızılötesi vericisinin arkasındaki klima.

    Kızılötesi tek yönlüdür: klimanın gerçek durumu okunamaz. Gösterilen durum,
    son gönderilen komut ve Tuya uygulamasından gelen bildirimlerdir. Kapatma
    dışındaki her komut klimayı açar; bu yüzden kapalıyken yapılan ayarlar
    saklanır ve klima açılınca gönderilir.
    """

    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False
    _attr_assumed_state = True
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 1.0
    _attr_hvac_modes = [HVACMode.OFF, *KIP.values()]
    _attr_fan_modes = list(FAN_NO)
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.FAN_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    _unrecorded_attributes = frozenset({"kumanda", "son_kip", "bekleyen"})

    def __init__(self, kopru, ayar: dict) -> None:
        self._kopru = kopru
        self._ayar = ayar
        self._tuya_id = ayar["tuya_id"]
        self._guc = False
        self._kip = HVACMode.HEAT
        self._derece = VARSAYILAN_DERECE
        self._fan = FAN_AUTO
        self._bekleyen: dict[str, int] = {}
        self._attr_unique_id = ayar["id"]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, ayar["id"])},
            name=f"{ayar['ad']} Klima",
            model="Tuya kızılötesi kumandalı klima",
        )
        self._attr_min_temp, self._attr_max_temp = self._aralik()

    def _aralik(self) -> tuple[int, int]:
        for _, aygit in self._kopru.aygitlar(self._tuya_id):
            try:
                d = json.loads(aygit.function[KOD_SICAKLIK].values)
                return int(d["min"]), int(d["max"])
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
        return 16, 30

    async def async_added_to_hass(self) -> None:
        """Son bilinen durumu geri yükler ve bildirimleri dinler."""
        await super().async_added_to_hass()
        if (son := await self.async_get_last_state()) is not None:
            self._geri_yukle(son)
        self._kopru.varliklar[self._ayar["id"]] = self
        self.async_on_remove(lambda: self._kopru.varliklar.pop(self._ayar["id"], None))
        self.async_on_remove(self._kopru.dinle(self._tuya_id, self._bildirim))
        sensorler = [s for s in (self._ayar["sicaklik"], self._ayar["nem"]) if s]
        if sensorler:
            self.async_on_remove(
                async_track_state_change_event(self.hass, sensorler, self._sensor_degisti)
            )
            self._sensorleri_oku()

    def _geri_yukle(self, son) -> None:
        if son.state in KIP_NO:
            self._guc, self._kip = True, HVACMode(son.state)
        elif son.attributes.get("son_kip") in KIP_NO:
            self._kip = HVACMode(son.attributes["son_kip"])
        if son.attributes.get(ATTR_FAN_MODE) in FAN_NO:
            self._fan = son.attributes[ATTR_FAN_MODE]
        derece = _tam(son.attributes.get(ATTR_TEMPERATURE))
        if derece is not None and self.min_temp <= derece <= self.max_temp:
            self._derece = derece
        for kod in son.attributes.get("bekleyen") or ():
            if kod == KOD_SICAKLIK:
                self._bekleyen[kod] = self._derece
            elif kod == KOD_FAN:
                self._bekleyen[kod] = FAN_NO[self._fan]

    # ---------- Görünen durum ----------
    @property
    def available(self) -> bool:
        """Verici Tuya'da çevrimiçi mi."""
        return self._kopru.cevrimici(self._tuya_id)

    @property
    def hvac_mode(self) -> HVACMode:
        """Çalışma kipi."""
        return self._kip if self._guc else HVACMode.OFF

    @property
    def native_target_temperature(self) -> float:
        """Hedef sıcaklık (bekleyen ayar varsa o)."""
        return float(self._bekleyen.get(KOD_SICAKLIK, self._derece))

    @property
    def fan_mode(self) -> str:
        """Fan hızı (bekleyen ayar varsa o)."""
        return FAN[self._bekleyen[KOD_FAN]] if KOD_FAN in self._bekleyen else self._fan

    @property
    def extra_state_attributes(self) -> dict:
        """Karta ve geri yüklemeye gereken ek bilgiler."""
        return {
            "kumanda": self._kopru.ad(self._tuya_id),
            "son_kip": self._kip.value,
            "bekleyen": sorted(self._bekleyen),
        }

    def _sensorleri_oku(self) -> None:
        def oku(varlik):
            durum = self.hass.states.get(varlik) if varlik else None
            try:
                return float(durum.state)
            except (AttributeError, ValueError):
                return None

        self._attr_native_current_temperature = oku(self._ayar["sicaklik"])
        self._attr_current_humidity = oku(self._ayar["nem"])

    @callback
    def _sensor_degisti(self, _olay) -> None:
        self._sensorleri_oku()
        self.async_write_ha_state()

    @callback
    def _bildirim(self, durum: dict, komut: tuple | None) -> None:
        """Tuya bildirimi veya kabul edilen komut sonrası durumu günceller."""
        if komut:
            kod, deger = komut
            self._guc = kod != KOD_KAPAT
            if kod == KOD_KIP:
                self._kip = KIP[deger]
            elif kod == KOD_SICAKLIK:
                self._derece = deger
            elif kod == KOD_FAN:
                self._fan = FAN[deger]
        if DURUM_GUC in durum:
            self._guc = _acik(durum[DURUM_GUC])
        self._kip = KIP.get(_tam(durum.get(DURUM_KIP)), self._kip)
        self._fan = FAN.get(_tam(durum.get(DURUM_FAN)), self._fan)
        derece = _tam(durum.get(DURUM_SICAKLIK))
        if derece is not None and self.min_temp <= derece <= self.max_temp:
            self._derece = derece
        self.async_write_ha_state()

    @callback
    def durumu_duzelt(self, acik: bool) -> None:
        """Komut göndermeden açık/kapalı bilgisini düzeltir (klima kendi kumandasıyla kullanılmışsa)."""
        self._guc = acik
        self.async_write_ha_state()

    # ---------- Komutlar ----------
    async def _gonder(self, kod: str, deger) -> None:
        try:
            await self._kopru.gonder(self._tuya_id, kod, deger)
        except KomutHatasi as err:
            raise HomeAssistantError(f"{self._ayar['ad']}: {err}") from err

    async def _bekleyenleri_gonder(self) -> None:
        for kod in (KOD_SICAKLIK, KOD_FAN):
            if kod in self._bekleyen:
                try:
                    await self._gonder(kod, self._bekleyen.pop(kod))
                finally:
                    self.async_write_ha_state()

    async def async_turn_on(self) -> None:
        """Son kullanılan kiple açar."""
        await self._gonder(KOD_AC, KOD_AC)
        await self._bekleyenleri_gonder()

    async def async_turn_off(self) -> None:
        """Kapatır."""
        await self._gonder(KOD_KAPAT, KOD_KAPAT)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Kipi seçer; klima kapalıysa bu komut onu açar."""
        if hvac_mode == HVACMode.OFF:
            await self.async_turn_off()
            return
        await self._gonder(KOD_KIP, KIP_NO[hvac_mode])
        await self._bekleyenleri_gonder()

    async def async_set_temperature(self, **kwargs) -> None:
        """Hedef sıcaklığı ayarlar."""
        if (kip := kwargs.get(ATTR_HVAC_MODE)) is not None:
            await self.async_set_hvac_mode(HVACMode(kip))
        if (derece := kwargs.get(ATTR_TEMPERATURE)) is not None:
            await self._ayarla(KOD_SICAKLIK, round(derece))

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        """Fan hızını ayarlar."""
        await self._ayarla(KOD_FAN, FAN_NO[fan_mode])

    async def _ayarla(self, kod: str, deger: int) -> None:
        if self._guc:
            await self._gonder(kod, deger)
        else:
            self._bekleyen[kod] = deger
            self.async_write_ha_state()
