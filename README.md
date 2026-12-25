# Tuya IR Klima

Tuya kızılötesi vericiyle kumanda edilen **Vestel** klimaları Home Assistant'a gerçek bir klima (`climate`) olarak ekler. Yanında Türkçe, basit bir klima kartı gelir.

*[English summary below](#english-summary).*

Home Assistant'ın hazır Tuya entegrasyonu, kızılötesi vericilere eklediğiniz klima kumandalarını göstermez. Bu proje aynı Tuya oturumunu kullanarak o kumandaları klimaya çevirir. **Ayrı Tuya geliştirici hesabı, API anahtarı veya ek şifre gerekmez.**

| Açık tema | Koyu tema | Sade görünüm |
|---|---|---|
| ![Klima kartı, açık tema](gorseller/kart-acik.jpg) | ![Klima kartı, koyu tema](gorseller/kart-koyu.jpg) | ![Klima kartı, sade görünüm](gorseller/kart-sade.jpg) |

| Kişiselleştir | Geliştirici: eşleştirme | Geliştirici: deneme ve günlük |
|---|---|---|
| ![Kişiselleştir menüsü](gorseller/kisisellestir.jpg) | ![Geliştirici menüsü, klima eşleştirme](gorseller/gelistirici-eslestirme.jpg) | ![Geliştirici menüsü, komut deneme](gorseller/gelistirici-deneme.jpg) |

Görsellerdeki ev ve cihazlar örnektir.

## Neler yapar?

- Aç/kapat, sıcaklık (16-30 °C), kip (ısıtma, soğutma, otomatik, nem alma, fan) ve fan hızı
- Tek dokunuşluk hazır ayarlar ("Kış", "Yaz" ve kendi ekledikleriniz)
- İsterseniz odadaki sıcaklık ve nem sensörünü klimayla birlikte gösterir
- **Kişiselleştir menüsü:** tam veya sade görünüm, renk, oda adları, sırası ve gizleme, hazır ayarlar
- **Geliştirici menüsü:** bağlantı durumu, hangi odanın hangi kumandayı kullandığı, tek komut deneme, durum düzeltme, komut günlüğü
- Klimalar normal `climate` varlığıdır; otomasyonlarda ve diğer kartlarda da kullanılabilir

## Gerekenler

- Home Assistant **2026.12** veya sonrası (yalnızca 2026.12.3 sürümünde denendi)
- Kurulu ve çalışan resmi [Tuya entegrasyonu](https://www.home-assistant.io/integrations/tuya)
- Tuya / Smart Life uygulamasına bağlı bir kızılötesi verici
- O vericinin altında ekli bir **klima** kumandası. Klimayı önce Tuya uygulamasından çalıştırabiliyor olmalısınız
- İnternet bağlantısı (komutlar Tuya bulutundan geçer)

## Kurulum

1. Bu depoyu **Code > Download ZIP** ile indirip açın.
2. `custom_components/tuya_ir_klima` klasörünü Home Assistant'ın `/config/custom_components/` klasörüne kopyalayın.
3. `www/tuya-ir-klima-kart.js` dosyasını `/config/www/` klasörüne kopyalayın. `www` klasörü yoksa oluşturun.
4. Home Assistant'ı yeniden başlatın.
5. **Ayarlar > Cihazlar ve hizmetler > Entegrasyon ekle** yolundan "Tuya IR Klima" entegrasyonunu ekleyin.
6. **Ayarlar > Panolar > ⋮ > Kaynaklar** bölümünde kaynak ekleyin. Kaynaklar görünmüyorsa profilinizden gelişmiş modu açın.
   - Adres: `/local/tuya-ir-klima-kart.js?v=1.0.0`
   - Tür: JavaScript modülü
7. Panonuza elle (YAML) bir kart ekleyin:

   ```yaml
   type: custom:tuya-ir-klima-kart
   ```

8. Karttaki **anahtar simgesine** (Geliştirici) dokunun, **Klima ekle** deyin, odanın Tuya kumandasını seçip kaydedin.

Kartı çerçevesiz göstermek için ayara `cercevesiz: true` ekleyebilirsiniz. Menüler yalnızca yönetici kullanıcılara görünür.

## Doğru kumandayı bulmak

Geliştirici menüsündeki **Komut dene** bölümünden bir kumandaya "Aç" gönderin. Klima bip sesi çıkarıp açılıyorsa doğru kumandayı bulmuşsunuzdur. Tuya'daki kumanda adı klimanın markasıyla aynı olmayabilir: denenen Vestel klimalardan biri, Tuya'da "Samsung" adıyla ekli kumandayla çalışıyor.

## Bilinen sınırlar

- **Kızılötesi tek yönlüdür.** Kart, klimanın gerçek durumunu okuyamaz; son gönderilen komutu ve Tuya'nın bildirdiği durumu gösterir. Klimayı kendi kumandasıyla açıp kapatırsanız Geliştirici menüsündeki **Durumu düzelt** ile eşitleyin.
- **"Kapat" dışındaki her komut klimayı açar.** Bu yüzden klima kapalıyken seçilen sıcaklık ve fan hızı bekletilir, klima açılınca gönderilir.
- **"Aç" son kullanılan ayarla açar.** Belirli bir kipte açmak için kip düğmesini veya hazır ayarı kullanın.
- Tuya'nın kod kitaplığında bazı kip, sıcaklık ve fan birleşimleri bulunmayabilir. Kart bunu yazıyla bildirir.
- Kanat yönü, turbo ve uyku gibi işlevler yoktur.
- Kart ve hata iletileri şimdilik yalnızca Türkçedir.

## Ne kadar denendi?

| Deneme | Sonuç |
|---|---|
| Gerçek Vestel klimada aç ve kapat (2 klima, 2 ayrı verici) | Çalıştı |
| Gerçek klimada kip, fan hızı ve hazır ayarlar | Henüz denenmedi |
| Entegrasyon mantığı, sahte Tuya oturumuyla (55 deneme) | Geçti |
| Vestel dışındaki markalar | Henüz denenmedi |

Tuya'ya klima olarak ekli başka marka kumandalar da listede görünür ve aynı komutları kullanır, ama çalıştıkları doğrulanmadı. Denerseniz sonucu [Issues](../../issues) bölümüne yazın.

## Yol haritası

Bunlar henüz yok, ileride yapılması planlananlar:

- [ ] **Marka seçerek klima ekleme:** Geliştirici menüsünden marka ve model seçip deneme komutlarıyla doğru kumandayı bulma
- [ ] Vestel dışındaki markaların denenmesi ve çalışanların listesi
- [ ] HACS ile kurulum
- [ ] Kartın kaynak eklemeden kendiliğinden yüklenmesi
- [ ] İngilizce arayüz
- [ ] Kanat yönü, turbo ve uyku işlevlerinin araştırılması

## Geliştiriciler için

Komutlar, resmi Tuya entegrasyonunun açık oturumu üzerinden sanal klima kumandasına (`infrared_ac`) tek tek gönderilir:

| Kod | Anlamı | Değer |
|---|---|---|
| `PowerOn`, `PowerOff` | Aç, kapat | kodun kendisi |
| `M` | Kip | 0 soğutma, 1 ısıtma, 2 otomatik, 3 fan, 4 nem alma |
| `T` | Sıcaklık | 16-30 |
| `F` | Fan hızı | 0 otomatik, 1 az, 2 orta, 3 çok |

Resmi entegrasyonun iç yapısına dayandığı için bir Home Assistant güncellemesi bu projeyi bozabilir.

Testler Python 3.14 ile (tarayıcıda, Pyodide) çalıştırıldı ve gerçek cihaza komut göndermez. `voluptuous` paketi gerekir:

```sh
pip install voluptuous
cd testler
python -c "import asyncio, test_tuya_ir_klima as t; print(asyncio.run(t.hepsi('..')))"
```

Çıktıdaki ikinci liste boşsa bütün denemeler geçmiştir.

## Yararlanılan ve benzer projeler

- [home-assistant/core #191975](https://github.com/home-assistant/core/pull/191975): Tuya kızılötesi klimaları resmi entegrasyona ekleme önerisi. Komut ve durum davranışı için yararlanıldı. Yayımlanırsa bu projeye gerek kalmayabilir
- [tuya-device-handlers #883](https://github.com/home-assistant-libs/tuya-device-handlers/pull/883): aynı işin aygıt tanımı
- [tuya-smart-ir-ac](https://github.com/EnzoD86/tuya-smart-ir-ac): Tuya geliştirici projesiyle çalışan hazır entegrasyon
- [ha-infrared-climate](https://github.com/Aikidyst/ha-infrared-climate): bulutsuz kızılötesi klima

## Lisans

[MIT](LICENSE). Bu proje Tuya, Vestel veya Home Assistant ile bağlantılı değildir; adlar yalnızca uyumluluğu anlatmak için kullanılmıştır. Kullanım sorumluluğu size aittir.

## English summary

Custom Home Assistant integration and dashboard card that expose air conditioner remotes behind Tuya infrared blasters as `climate` entities. It reuses the session of the official Tuya integration, so no Tuya developer account or API key is needed. Power on/off was verified on two real Vestel units; mode, fan speed and other brands have not been tested on real hardware yet.

Requires Home Assistant 2026.12 or later (tested on 2026.12.3 only), the official Tuya integration, and an air conditioner remote already working in the Tuya / Smart Life app. The card is currently in Turkish only.

Install: copy `custom_components/tuya_ir_klima` to `/config/custom_components/` and `www/tuya-ir-klima-kart.js` to `/config/www/`, restart, add the "Tuya IR Klima" integration, register `/local/tuya-ir-klima-kart.js?v=1.0.0` as a JavaScript module resource, then add a card with `type: custom:tuya-ir-klima-kart`. Use the wrench icon to pair each room with its Tuya remote.

Planned: adding air conditioners by picking a brand, HACS support, automatic card loading, and an English interface.
