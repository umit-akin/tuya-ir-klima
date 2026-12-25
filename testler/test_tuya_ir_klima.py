"""Tuya IR Klima testleri: sahte Tuya oturumu ve en küçük Home Assistant taklidi ile.

Çalıştırma: `await hepsi(klasor)`; klasor, custom_components'i içeren dizindir.
Gerçek cihaza komut göndermez.
"""

import asyncio
from enum import Enum, IntFlag
import json
import sys
import threading
import types


# ---------- Home Assistant taklidi ----------
def _modul(ad, **icerik):
    m = types.ModuleType(ad)
    m.__dict__.update(icerik)
    m.__path__ = []
    sys.modules[ad] = m
    ust, _, son = ad.rpartition(".")
    if ust:
        setattr(sys.modules[ust], son, m)
    return m


class HVACMode(str, Enum):
    OFF = "off"
    HEAT = "heat"
    COOL = "cool"
    AUTO = "auto"
    FAN_ONLY = "fan_only"
    DRY = "dry"


class Ozellik(IntFlag):
    TARGET_TEMPERATURE = 1
    FAN_MODE = 8
    TURN_OFF = 128
    TURN_ON = 256


class HomeAssistantError(Exception):
    pass


class TemelKlima:
    hass = None
    son_durum = None
    yazim = 0

    @property
    def min_temp(self):
        return self._attr_min_temp

    @property
    def max_temp(self):
        return self._attr_max_temp

    async def async_added_to_hass(self):
        self._birak = []

    def async_on_remove(self, islev):
        self._birak.append(islev)

    async def async_get_last_state(self):
        return self.son_durum

    def async_write_ha_state(self):
        self.yazim += 1


def taklit_kur():
    class Durum(Enum):
        LOADED = "loaded"

    class Akis:
        def __init_subclass__(cls, **kw):
            pass

    def oldugu_gibi(f):
        return f

    ws = dict(
        websocket_command=lambda sema: (lambda f: setattr(f, "sema", sema) or f),
        require_admin=oldugu_gibi,
        async_response=oldugu_gibi,
        async_register_command=lambda hass, f: hass.komutlar.append(f),
    )
    _modul("homeassistant")
    _modul("homeassistant.components")
    _modul("homeassistant.components.climate", ATTR_FAN_MODE="fan_mode", ATTR_HVAC_MODE="hvac_mode",
           FAN_AUTO="auto", FAN_LOW="low", FAN_MEDIUM="medium", FAN_HIGH="high",
           ClimateEntityFeature=Ozellik, HVACMode=HVACMode, RestoreClimate=TemelKlima)
    _modul("homeassistant.components.websocket_api", **ws)
    _modul("homeassistant.const", ATTR_TEMPERATURE="temperature",
           UnitOfTemperature=types.SimpleNamespace(CELSIUS="°C"), Platform=types.SimpleNamespace(CLIMATE="climate"))
    _modul("homeassistant.core", callback=oldugu_gibi)
    _modul("homeassistant.exceptions", HomeAssistantError=HomeAssistantError)
    _modul("homeassistant.config_entries", ConfigEntryState=Durum, ConfigFlow=Akis)
    _modul("homeassistant.helpers")
    _modul("homeassistant.helpers.config_validation", config_entry_only_config_schema=lambda d: d)
    _modul("homeassistant.helpers.device_registry", DeviceInfo=dict, async_get=lambda h: h.kayit,
           async_entries_for_config_entry=lambda k, e: list(k.aygitlar))
    _modul("homeassistant.helpers.event",
           async_track_state_change_event=lambda h, ids, f: (lambda: None),
           async_track_time_interval=lambda h, f, s: (lambda: None))
    return Durum


# ---------- Tuya taklidi ----------
class ApiHatasi(Exception):
    def __init__(self, kod):
        super().__init__(kod)
        self.error_code = kod


class Aygit:
    def __init__(self, id, ad, kategori="infrared_ac", online=True):
        self.id, self.name, self.category, self.online = id, ad, kategori, online
        self.product_name = ad
        self.support_local = False
        self.status = {}
        self.function = {"T": types.SimpleNamespace(values=json.dumps({"min": 16, "max": 30, "step": 1}))}


class Mq:
    def __init__(self, bagli=True):
        self.device, self.abone = [], []
        self.mq_config = object() if bagli else None
        self.client = types.SimpleNamespace(is_connected=lambda: True) if bagli else None

    def subscribe_device(self, id, aygit):
        self.device.append(aygit)
        self.abone.append(id)


class Yonetici:
    def __init__(self, aygitlar, mq=None):
        self.device_map = {a.id: a for a in aygitlar}
        self.device_listeners = set()
        self.mq = mq or Mq()
        self.giden, self.hatalar = [], []
        self.customer_api = types.SimpleNamespace(post=self._post)

    def _post(self, yol, params, govde):
        assert params is None
        komutlar = govde["commands"]
        assert len(komutlar) == 1, "Tuya tek istekte tek komut kabul eder"
        self.giden.append((yol, komutlar[0]["code"], komutlar[0]["value"]))
        if self.hatalar:
            h = self.hatalar.pop(0)
            if isinstance(h, Exception):
                raise h
            return h
        return {"success": True, "result": True}

    def add_device_listener(self, d):
        self.device_listeners.add(d)

    def query_room_by_device(self, id):
        return types.SimpleNamespace(name="Salon")

    def bildir(self, id, **durum):
        """Bildirimi, gerçekteki gibi başka iş parçacığından yollar."""
        a = self.device_map[id]
        a.status.update(durum)
        t = threading.Thread(target=lambda: [d.update_device(a, list(durum), {}) for d in list(self.device_listeners)])
        try:
            t.start()
            t.join()
        except RuntimeError:  # tarayıcıda iş parçacığı yok
            for d in list(self.device_listeners):
                d.update_device(a, list(durum), {})


class Hass:
    def __init__(self, yoneticiler, dongu):
        self.loop = dongu
        self.komutlar = []
        self.durumlar = {}
        self.yuklemeler = 0
        self.states = types.SimpleNamespace(get=self.durumlar.get)
        self.kayit = types.SimpleNamespace(aygitlar=[], async_remove_device=lambda i: self.silinen.append(i))
        self.silinen = []
        self.tuya = [types.SimpleNamespace(runtime_data=types.SimpleNamespace(manager=y)) for y in yoneticiler]
        self.girisler = []
        self.config_entries = types.SimpleNamespace(
            async_loaded_entries=lambda alan: self.tuya if alan == "tuya" else [],
            async_entries=lambda alan: self.girisler,
            async_update_entry=lambda g, options: setattr(g, "options", options),
            async_reload=self._yeniden,
        )

    async def _yeniden(self, _id):
        self.yuklemeler += 1

    async def async_add_executor_job(self, f, *a):
        await asyncio.sleep(0)
        return f(*a)


class Baglanti:
    def __init__(self):
        self.sonuc, self.hata = None, None

    def send_result(self, id, s=None):
        self.sonuc = s if s is not None else True

    def send_error(self, id, kod, metin):
        self.hata = (kod, metin)


async def hepsi(klasor):
    """Bütün denemeleri koşar, (geçen, kalan) listesini döndürür."""
    Durum = taklit_kur()
    sys.path.insert(0, klasor)
    from custom_components import tuya_ir_klima
    from custom_components.tuya_ir_klima import ayar, climate, config_flow, kopru, websocket  # noqa: F401

    kopru.ARALIK = 0.02
    gecen, kalan = [], []

    def bak(ad, kosul, ek=""):
        (gecen if kosul else kalan).append(ad if kosul else f"{ad} {ek}")

    K = {"id": "salon", "ad": "Salon", "tuya_id": "abc123", "sicaklik": "sensor.s", "nem": "sensor.n", "gizli": False}

    async def kur(*yoneticiler, son=None, k=K):
        hass = Hass(yoneticiler, asyncio.get_running_loop())
        hass.durumlar["sensor.s"] = types.SimpleNamespace(state="23.9")
        hass.durumlar["sensor.n"] = types.SimpleNamespace(state="unavailable")
        kp = kopru.TuyaKopru(hass, [k["tuya_id"]])
        await kp.baglan()
        v = climate.Klima(kp, k)
        v.hass, v.son_durum = hass, son
        await v.async_added_to_hass()
        return hass, kp, v

    def kodlar(y):
        return [(k, d) for _, k, d in y.giden]

    # 1. Açma, kapatma, adres
    y = Yonetici([Aygit("abc123", "Vestel")])
    _, kp, v = await kur(y)
    bak("ilk durum kapalı", v.hvac_mode == "off" and v.available)
    bak("oda sıcaklığı sensörden", v._attr_native_current_temperature == 23.9 and v._attr_current_humidity is None)
    await v.async_turn_on()
    bak("aç komutu", y.giden == [("/v1.1/m/thing/abc123/commands", "PowerOn", "PowerOn")], str(y.giden))
    bak("açılınca durum", v.hvac_mode == "heat")
    await v.async_turn_off()
    bak("kapat komutu", kodlar(y)[-1] == ("PowerOff", "PowerOff") and v.hvac_mode == "off")

    # 2. Kapalıyken ayar gönderilmez, açılınca gönderilir
    y.giden.clear()
    await v.async_set_temperature(temperature=26.0)
    await v.async_set_fan_mode("high")
    bak("kapalıyken komut yok", not y.giden)
    bak("bekleyen gösterilir", v.native_target_temperature == 26 and v.fan_mode == "high")
    await v.async_set_hvac_mode(HVACMode.COOL)
    bak("kip + bekleyenler", kodlar(y) == [("M", 0), ("T", 26), ("F", 3)], str(kodlar(y)))
    bak("bekleyen kalmaz", not v._bekleyen and v.hvac_mode == "cool" and v.native_target_temperature == 26)
    y.giden.clear()
    await v.async_set_temperature(temperature=22, hvac_mode="heat")
    bak("sıcaklık + kip", kodlar(y) == [("M", 1), ("T", 22)], str(kodlar(y)))
    for kip, no in (("cool", 0), ("heat", 1), ("auto", 2), ("fan_only", 3), ("dry", 4)):
        await v.async_set_hvac_mode(HVACMode(kip))
        bak(f"kip {kip}", kodlar(y)[-1] == ("M", no))

    # 3. Aynı komut hemen tekrarlanabilir (klima kareyi kaçırmış olabilir)
    y.giden.clear()
    await v.async_turn_off()
    await v.async_turn_off()
    bak("aynı komut iki kez gider", len(y.giden) == 2)

    # 4. Ret: durum değişmez, ikinci oturum denenmez, mesaj Türkçe
    y1, y2 = Yonetici([Aygit("abc123", "Vestel")]), Yonetici([Aygit("abc123", "Vestel")])
    _, kp, v = await kur(y1, y2)
    y1.hatalar = [ApiHatasi("2050")]
    try:
        await v.async_set_hvac_mode(HVACMode.DRY)
        bak("ret hatası", False)
    except HomeAssistantError as e:
        bak("ret hatası", "birleşimi yok" in str(e) and "Salon" in str(e), str(e))
    bak("ret sonrası durum aynı", v.hvac_mode == "off" and not y2.giden)
    # 5. Bağlantı hatası ve HTTP hatası: ikinci oturum devreye girer
    y1.hatalar = [ConnectionError()]
    await v.async_turn_on()
    bak("yedek oturum (bağlantı)", len(y2.giden) == 1 and v.hvac_mode != "off")
    y1.hatalar = [None]
    await v.async_turn_off()
    bak("yedek oturum (HTTP)", len(y2.giden) == 2 and v.hvac_mode == "off")
    y1.hatalar, y2.hatalar = [None], [ConnectionError()]
    try:
        await v.async_turn_on()
        bak("iki oturum da hatalı", False)
    except HomeAssistantError:
        bak("iki oturum da hatalı", v.hvac_mode == "off")
    bak("günlük yazılır", kp.gunluk[0]["yon"] == "giden" and kp.gunluk[0]["sonuc"] != "kabul edildi")

    # 6. Bekleyen ayar reddedilirse eski değer gösterilir
    y = Yonetici([Aygit("abc123", "Vestel")])
    _, kp, v = await kur(y)
    await v.async_set_fan_mode("high")
    y.hatalar = [{"success": True}, ApiHatasi("2050")]
    try:
        await v.async_turn_on()
        bak("bekleyen ret", False)
    except HomeAssistantError:
        bak("bekleyen ret", v.fan_mode == "auto" and v.hvac_mode == "heat" and not v._bekleyen)

    # 7. Tuya uygulamasından gelen bildirimler
    bak("bildirim aboneliği", y.mq.abone == ["abc123"] and y.device_map["abc123"].set_up)
    await kp.baglan()
    bak("abonelik tekrarlanmaz", y.mq.abone == ["abc123"] and len(y.device_listeners) == 1)
    y.bildir("abc123", power="1", mode="0", temp="19", wind="2")
    await asyncio.sleep(0.01)
    bak("bildirim uygulanır", (v.hvac_mode, v.native_target_temperature, v.fan_mode) == ("cool", 19, "medium"),
        str((v.hvac_mode, v.native_target_temperature, v.fan_mode)))
    y.bildir("abc123", power="0")
    await asyncio.sleep(0.01)
    bak("kapatma bildirimi", v.hvac_mode == "off" and v._kip == "cool")
    y.bildir("abc123", temp="99", mode="9", wind="x")
    await asyncio.sleep(0.01)
    bak("bozuk değer yok sayılır", v.native_target_temperature == 19 and v._kip == "cool" and v.fan_mode == "medium")

    # 8. Çevrimdışı verici
    y.device_map["abc123"].online = False
    n = v.yazim
    await kp.baglan()
    bak("çevrimdışı algılanır", not v.available and v.yazim > n)

    # 9. MQTT henüz bağlı değilken abonelik sıraya girer
    y = Yonetici([Aygit("abc123", "Vestel")], Mq(bagli=False))
    await kur(y)
    bak("mqtt beklerken sıraya girer", len(y.mq.device) == 1 and not y.mq.abone)
    # 10. Tuya yüklü değilken
    hass, kp, v = await kur()
    bak("tuya yokken kullanılamaz", not v.available and (v.min_temp, v.max_temp) == (16, 30))
    try:
        await v.async_turn_on()
        bak("tuya yokken hata", False)
    except HomeAssistantError as e:
        bak("tuya yokken hata", "bulunamadı" in str(e))

    # 11. Yeniden başlatma sonrası geri yükleme
    son = types.SimpleNamespace(state="off", attributes={"son_kip": "cool", "fan_mode": "low", "temperature": 27.0, "bekleyen": ["F", "T"]})
    y = Yonetici([Aygit("abc123", "Vestel")])
    _, kp, v = await kur(y, son=son)
    bak("geri yükleme", (v.hvac_mode, v._kip, v.native_target_temperature, v.fan_mode) == ("off", "cool", 27, "low"))
    await v.async_turn_on()
    bak("geri yüklenen bekleyenler gider", kodlar(y) == [("PowerOn", "PowerOn"), ("T", 27), ("F", 1)], str(kodlar(y)))
    son = types.SimpleNamespace(state="unavailable", attributes={})
    _, kp, v = await kur(Yonetici([Aygit("abc123", "Vestel")]), son=son)
    bak("unavailable geri yükleme", v.hvac_mode == "off" and v.native_target_temperature == 24)

    # 12. Kurulum, WebSocket ve ayar denetimi
    y = Yonetici([Aygit("abc123", "Vestel"), Aygit("hub1", "Oda Kumandası", "wnykq"), Aygit("isik", "Lamba", "dj")])
    hass = Hass([y], asyncio.get_running_loop())
    bak("async_setup", await tuya_ir_klima.async_setup(hass, {}) and len(hass.komutlar) == 5)
    baslangic = []
    giris = types.SimpleNamespace(entry_id="g", state=Durum.LOADED, options={**ayar.varsayilan(), "klimalar": [K]},
                                  runtime_data=None, async_on_unload=baslangic.append)

    async def ilet(g, platformlar):
        bak("platform", platformlar == ["climate"])
        eklenen = []
        await climate.async_setup_entry(hass, g, lambda e: eklenen.extend(e))
        for e in eklenen:
            e.hass, e.entity_id = hass, "climate.salon_klima"
            await e.async_added_to_hass()

    hass.config_entries.async_forward_entry_setups = ilet
    hass.kayit.aygitlar = [types.SimpleNamespace(id="x1", identifiers={("tuya_ir_klima", "salon")}),
                           types.SimpleNamespace(id="x2", identifiers={("tuya_ir_klima", "eski")})]
    await tuya_ir_klima.async_setup_entry(hass, giris)
    hass.girisler = [giris]
    bak("çıkarılan klima silinir", hass.silinen == ["x2"])

    async def cagir(f, **msg):
        b = Baglanti()
        s = f(hass, b, {"id": 1, **msg})
        if asyncio.iscoroutine(s):
            await s
        return b

    b = await cagir(websocket.ws_ayar)
    bak("ws ayar", b.sonuc["klimalar"][0]["entity_id"] == "climate.salon_klima" and b.sonuc["surum"] == "1.0.0")
    b = await cagir(websocket.ws_gelistirici)
    bak("ws geliştirici", [x["ad"] for x in b.sonuc["kumandalar"]] == ["Vestel"]
        and [x["ad"] for x in b.sonuc["vericiler"]] == ["Oda Kumandası"]
        and b.sonuc["kumandalar"][0]["oda"] == "Salon" and b.sonuc["oturumlar"][0]["bildirim"] is True)
    json.dumps(b.sonuc)
    b = await cagir(websocket.ws_dene, tuya_id="abc123", kod="T", deger=22)
    bak("ws dene", b.hata is None and kodlar(y)[-1] == ("T", 22) and giris.runtime_data.varliklar["salon"].hvac_mode == "heat")
    b = await cagir(websocket.ws_dene, tuya_id="abc123", kod="T", deger=45)
    bak("ws dene sınır", b.hata and b.hata[0] == "gecersiz_deger" and kodlar(y)[-1] == ("T", 22))
    b = await cagir(websocket.ws_dene, tuya_id="yok", kod="PowerOn")
    bak("ws dene bilinmeyen kumanda", b.hata and b.hata[0] == "komut_hatasi")
    n = len(y.giden)
    b = await cagir(websocket.ws_duzelt, id="salon", acik=False)
    bak("ws düzelt komutsuz", b.sonuc and len(y.giden) == n and giris.runtime_data.varliklar["salon"].hvac_mode == "off")
    b = await cagir(websocket.ws_ayar_kaydet, gorunum={**ayar.varsayilan()["gorunum"], "renk": "mavi"})
    bak("görünüm kaydı", b.sonuc["gorunum"]["renk"] == "mavi" and hass.yuklemeler == 0)
    b = await cagir(websocket.ws_ayar_kaydet, klimalar=[{**K, "ad": " Büyük Salon ", "fazla": 1}])
    bak("klima kaydı", b.sonuc["klimalar"][0]["ad"] == "Büyük Salon" and "fazla" not in b.sonuc["klimalar"][0] and hass.yuklemeler == 1)
    for ad, veri in {
        "boş ad": {"klimalar": [{**K, "ad": " "}]},
        "kumandasız": {"klimalar": [{**K, "tuya_id": ""}]},
        "çift kimlik": {"klimalar": [K, K]},
        "sahte sensör": {"klimalar": [{**K, "sicaklik": "light.x"}]},
        "geçersiz renk": {"gorunum": {**ayar.varsayilan()["gorunum"], "renk": "pembe"}},
        "derece dışı": {"hazir": [{"ad": "A", "kip": "heat", "derece": 40, "fan": "auto"}]},
        "bilinmeyen kip": {"hazir": [{"ad": "A", "kip": "turbo", "derece": 24, "fan": "auto"}]},
    }.items():
        once = giris.options
        b = await cagir(websocket.ws_ayar_kaydet, **veri)
        bak(f"ret: {ad}", b.hata and b.hata[0] == "gecersiz_ayar" and giris.options is once)
    hass.girisler = []
    b = await cagir(websocket.ws_ayar)
    bak("yüklü değilken", b.hata and b.hata[0] == "yuklu_degil")
    kp = giris.runtime_data
    for f in baslangic:
        f()
    bak("ayrılma", not y.device_listeners and not kp._bagli)
    return gecen, kalan
