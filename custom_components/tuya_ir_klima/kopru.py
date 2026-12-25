"""Home Assistant'ın hazır Tuya oturumu üzerinden sanal klima kumandalarına erişim.

Ayrı hesap veya anahtar kullanmaz. Aynı aygıtı gören birden fazla Tuya oturumu
varsa biri yanıt vermediğinde sıradaki denenir.
"""

import asyncio
from collections import deque
from datetime import datetime, timezone
import logging
import time

from .const import KATEGORI_KLIMA, KATEGORI_VERICI, TUYA

_LOGGER = logging.getLogger(__name__)

# Verici bir kareyi bitirmeden ikincisi yollanırsa klima ikisini de kaçırabilir.
ARALIK = 1.0
ZAMAN_ASIMI = 15

# Tuya'nın komutun kendisine verdiği ret yanıtları; başka oturumla denemek sonucu değiştirmez.
RET = {
    "2050": "Klimanın kod kitaplığında bu ayar birleşimi yok. Başka bir fan hızı veya sıcaklık deneyin.",
    "2001": "Kızılötesi verici çevrimdışı. Fişini ve Wi-Fi bağlantısını kontrol edin.",
    "2008": "Tuya bu komutu bu kumanda için kabul etmiyor.",
    "1109": "Tuya komut değerini geçersiz buldu.",
    "1106": "Tuya hesabının bu kumandaya komut verme izni yok.",
}


class KomutHatasi(Exception):
    """Kullanıcıya gösterilebilir komut hatası."""


class _Dinleyici:
    """Tuya oturumunun bildirimlerini köprüye taşır (Tuya'nın kendi iş parçacığında çalışır)."""

    def __init__(self, kopru: "TuyaKopru") -> None:
        self._kopru = kopru

    def update_device(self, device, updated_status_properties=None, dp_timestamps=None):
        durum = {k: device.status.get(k) for k in updated_status_properties or ()}
        self._kopru.hass.loop.call_soon_threadsafe(
            self._kopru.bildirim_geldi, device.id, durum
        )

    def add_device(self, device):
        self._kopru.hass.loop.call_soon_threadsafe(self._kopru.bildirim_geldi, device.id, {})

    def remove_device(self, device_id):
        self._kopru.hass.loop.call_soon_threadsafe(self._kopru.bildirim_geldi, device_id, {})


class TuyaKopru:
    """Klima varlıkları ile Tuya oturumları arasındaki tek geçit."""

    def __init__(self, hass, izlenen: list[str]) -> None:
        self.hass = hass
        self.gunluk: deque[dict] = deque(maxlen=60)
        self.varliklar: dict[str, object] = {}
        self._izlenen = set(izlenen)
        self._dinleyici = _Dinleyici(self)
        self._bagli: list = []
        self._geri_cagri: dict[str, set] = {}
        self._kilitler: dict[str, asyncio.Lock] = {}
        self._son_gonderim: dict[str, float] = {}
        self._odalar: dict[str, str] = {}
        self._cevrimici: dict[str, bool] = {}

    # ---------- Oturumlar ----------
    def yoneticiler(self) -> list:
        """Yüklü Tuya oturumlarının yöneticileri."""
        sonuc = []
        for giris in self.hass.config_entries.async_loaded_entries(TUYA):
            yonetici = getattr(getattr(giris, "runtime_data", None), "manager", None)
            if yonetici is not None:
                sonuc.append(yonetici)
        return sonuc

    def aygitlar(self, tuya_id: str) -> list[tuple]:
        """Aygıtı gören oturumlar; çevrimiçi görenler önce."""
        bulunan = [
            (y, y.device_map[tuya_id]) for y in self.yoneticiler() if tuya_id in y.device_map
        ]
        return sorted(bulunan, key=lambda x: not x[1].online)

    def cevrimici(self, tuya_id: str) -> bool:
        """Kumanda şu anda komut alabilir mi."""
        return any(a.online for _, a in self.aygitlar(tuya_id))

    def ad(self, tuya_id: str) -> str:
        """Kumandanın Tuya uygulamasındaki adı."""
        bulunan = self.aygitlar(tuya_id)
        return bulunan[0][1].name if bulunan else ""

    async def baglan(self, _simdi=None) -> None:
        """Bildirimlere abone olur. Tekrar çağrılması zararsızdır (Tuya yeniden yüklenebilir)."""
        yoneticiler = self.yoneticiler()
        self._bagli = [y for y in self._bagli if y in yoneticiler]
        for y in yoneticiler:
            if y not in self._bagli:
                y.add_device_listener(self._dinleyici)
                self._bagli.append(y)
            await self.hass.async_add_executor_job(self._abone_ol, y)
        for tuya_id in self._izlenen:
            simdiki = self.cevrimici(tuya_id)
            if self._cevrimici.get(tuya_id) != simdiki:
                self._cevrimici[tuya_id] = simdiki
                self._haber_ver(tuya_id, {})

    def _abone_ol(self, yonetici) -> None:
        """Çekirdek yalnızca varlığı olan aygıtları dinler; klima kumandalarını ekler."""
        mq = getattr(yonetici, "mq", None)
        for tuya_id in self._izlenen:
            aygit = yonetici.device_map.get(tuya_id)
            if aygit is None:
                continue
            aygit.set_up = True
            if mq is None or any(a.id == tuya_id for a in mq.device):
                continue
            if mq.client is None or mq.mq_config is None:
                mq.device.append(aygit)
            else:
                mq.subscribe_device(tuya_id, aygit)

    def ayril(self) -> None:
        """Oturumlardan ayrılır."""
        for y in self._bagli:
            y.device_listeners.discard(self._dinleyici)
        self._bagli.clear()

    # ---------- Bildirimler ----------
    def dinle(self, tuya_id: str, islev):
        """Kumandanın durum değişikliklerini dinler; bırakma işlevini döndürür."""
        self._geri_cagri.setdefault(tuya_id, set()).add(islev)
        return lambda: self._geri_cagri[tuya_id].discard(islev)

    def _haber_ver(self, tuya_id: str, durum: dict, komut: tuple | None = None) -> None:
        for islev in list(self._geri_cagri.get(tuya_id, ())):
            islev(durum, komut)

    def bildirim_geldi(self, tuya_id: str, durum: dict) -> None:
        """Buluttan gelen durum (olay döngüsünde çalışır)."""
        if tuya_id not in self._izlenen:
            return
        self._cevrimici[tuya_id] = self.cevrimici(tuya_id)
        if durum:
            self._yaz(tuya_id, "gelen", ", ".join(f"{k}={v}" for k, v in durum.items()), "bildirim")
        self._haber_ver(tuya_id, durum)

    def _yaz(self, tuya_id: str, yon: str, komut: str, sonuc: str, ms: int | None = None) -> None:
        self.gunluk.appendleft(
            {
                "zaman": datetime.now(timezone.utc).isoformat(),
                "kumanda": self.ad(tuya_id) or tuya_id[:6],
                "yon": yon,
                "komut": komut,
                "sonuc": sonuc,
                "ms": ms,
            }
        )

    # ---------- Komut ----------
    async def gonder(self, tuya_id: str, kod: str, deger) -> int:
        """Tek komut gönderir, geçen süreyi (ms) döndürür. Tuya kabul etmezse KomutHatasi."""
        async with self._kilitler.setdefault(tuya_id, asyncio.Lock()):
            bekle = self._son_gonderim.get(tuya_id, -ARALIK) + ARALIK - time.monotonic()
            if bekle > 0:
                await asyncio.sleep(bekle)
            basla = time.monotonic()
            hata = await self._dene(tuya_id, kod, deger)
            self._son_gonderim[tuya_id] = time.monotonic()
            ms = round((time.monotonic() - basla) * 1000)
            komut = kod if kod == deger else f"{kod}={deger}"
            self._yaz(tuya_id, "giden", komut, hata or "kabul edildi", ms)
            if hata:
                raise KomutHatasi(hata)
            self._haber_ver(tuya_id, {}, (kod, deger))
            return ms

    async def _dene(self, tuya_id: str, kod: str, deger) -> str | None:
        """Komutu sırayla oturumlardan yollar; başarılıysa None, değilse hata metni."""
        adaylar = self.aygitlar(tuya_id)
        if not adaylar:
            return "Bu kumanda Tuya oturumunda bulunamadı. Tuya entegrasyonunu yeniden yükleyin."
        # Çekirdeğin send_commands işlevi 10 sn içindeki aynı komutu sessizce yutar ve
        # HTTP hatasını bildirmez; bu yüzden aynı adrese doğrudan yazılıyor.
        yol = f"/v1.1/m/thing/{tuya_id}/commands"
        govde = {"commands": [{"code": kod, "value": deger}]}
        hata = "Tuya sunucusu komutu işlemedi."
        for yonetici, _ in adaylar:
            try:
                yanit = await asyncio.wait_for(
                    self.hass.async_add_executor_job(yonetici.customer_api.post, yol, None, govde),
                    ZAMAN_ASIMI,
                )
            except TimeoutError:
                hata = f"Tuya sunucusu {ZAMAN_ASIMI} saniyede yanıt vermedi."
            except Exception as err:  # noqa: BLE001 - SDK farklı türlerde hata fırlatıyor
                ret = str(getattr(err, "error_code", ""))
                if ret in RET:
                    return RET[ret]
                hata = f"Tuya komutu reddetti (kod {ret})." if ret else "Tuya sunucusuna ulaşılamadı."
                _LOGGER.warning("Klima komutu %s gönderilemedi: %s", kod, type(err).__name__)
            else:
                if yanit and yanit.get("success"):
                    return None
        return hata

    # ---------- Geliştirici menüsü ----------
    async def _oda(self, yonetici, tuya_id: str) -> str:
        """Aygıtın Tuya uygulamasındaki odası."""
        if tuya_id not in self._odalar:
            try:
                oda = await asyncio.wait_for(
                    self.hass.async_add_executor_job(yonetici.query_room_by_device, tuya_id), 8
                )
            except Exception:  # noqa: BLE001 - oda adı yalnızca bilgi amaçlı
                return ""
            self._odalar[tuya_id] = oda.name if oda else ""
        return self._odalar[tuya_id]

    async def dokum(self) -> dict:
        """Oturumların, kumandaların ve vericilerin özeti."""
        yoneticiler = self.yoneticiler()
        gorulen: dict[str, tuple] = {}
        for y in yoneticiler:
            for a in y.device_map.values():
                if a.category in (KATEGORI_KLIMA, KATEGORI_VERICI):
                    gorulen.setdefault(a.id, (y, a))
        odalar = await asyncio.gather(*(self._oda(y, a.id) for y, a in gorulen.values()))
        satirlar = [
            {
                "tuya_id": a.id,
                "ad": a.name,
                "tur": "klima" if a.category == KATEGORI_KLIMA else "verici",
                "cevrimici": self.cevrimici(a.id),
                "oda": oda,
                "durum": {k: v for k, v in a.status.items() if isinstance(v, (str, int, float, bool))},
            }
            for (_, a), oda in zip(gorulen.values(), odalar)
        ]
        return {
            "oturumlar": [
                {
                    "bildirim": bool(
                        y.mq is not None and y.mq.client is not None and y.mq.client.is_connected()
                    ),
                    "aygit": len(y.device_map),
                }
                for y in yoneticiler
            ],
            "kumandalar": [s for s in satirlar if s["tur"] == "klima"],
            "vericiler": [s for s in satirlar if s["tur"] == "verici"],
            "gunluk": list(self.gunluk),
        }
