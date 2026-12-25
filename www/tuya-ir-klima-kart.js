// Tuya IR Klima Kartı 1.0.0 - Home Assistant kartı (type: custom:tuya-ir-klima-kart)
// Klimalar ve görünüm ayarları tuya_ir_klima entegrasyonunda saklanır.
(() => {
  const SURUM = '1.0.0';
  const SECIM = 'tuya-ir-klima-secili';
  const KIPLER = [
    ['heat', 'Isıtma', 'mdi:fire'],
    ['cool', 'Soğutma', 'mdi:snowflake'],
    ['auto', 'Oto', 'mdi:autorenew'],
    ['dry', 'Nem al', 'mdi:water-percent'],
    ['fan_only', 'Fan', 'mdi:fan'],
  ];
  const FANLAR = [['auto', 'Oto'], ['low', 'Az'], ['medium', 'Orta'], ['high', 'Çok']];
  const RENKLER = [['kip', 'Kipe göre'], ['turkuaz', 'Turkuaz'], ['mavi', 'Mavi'], ['mor', 'Mor'], ['yesil', 'Yeşil']];
  // Tuya komutları: kod, ad, değer seçenekleri
  const KOMUTLAR = [
    ['PowerOn', 'Aç', null],
    ['PowerOff', 'Kapat', null],
    ['M', 'Kip', [[1, 'Isıtma'], [0, 'Soğutma'], [2, 'Otomatik'], [4, 'Nem alma'], [3, 'Fan']]],
    ['T', 'Sıcaklık', Array.from({ length: 15 }, (_, i) => [16 + i, `${16 + i} °C`])],
    ['F', 'Fan hızı', [[0, 'Oto'], [1, 'Az'], [2, 'Orta'], [3, 'Çok']]],
  ];
  const GONDERME_GECIKMESI = 900;

  const el = (ad, sinif, metin) => {
    const e = document.createElement(ad);
    if (sinif) e.className = sinif;
    if (metin !== undefined) e.textContent = metin;
    return e;
  };
  const ikon = (ad) => {
    const e = document.createElement('ha-icon');
    e.setAttribute('icon', ad);
    return e;
  };
  const dugme = (sinif, metin, tikla, i) => {
    const b = el('button', sinif);
    b.type = 'button';
    if (i) b.append(ikon(i));
    if (metin) b.append(el('span', '', metin));
    b.addEventListener('click', tikla);
    return b;
  };
  const secim = (secenekler, deger, degisti) => {
    const s = el('select');
    for (const [d, ad] of secenekler) {
      const o = el('option', '', ad);
      o.value = String(d);
      s.append(o);
    }
    s.value = String(deger);
    s.addEventListener('change', () => degisti(s.value));
    return s;
  };
  const alan = (ad, girdi) => {
    const l = el('label', 'alan');
    l.append(el('span', '', ad), girdi);
    return l;
  };
  const yaz = (e, metin) => { if (e.textContent !== metin) e.textContent = metin; };
  const sayi = (d) => Number(d).toLocaleString('tr-TR', { maximumFractionDigits: 1 });
  const hataMetni = (e) => (e && e.message) || 'Bilinmeyen hata';
  const kopya = (x) => JSON.parse(JSON.stringify(x));

  const STIL = `
  :host{display:block;--yuzey:#fff;--kutu:#f0f4f7;--yazi:#13222e;--yazi2:#4d6375;--cizgi:#13222e1f;--kenar:#6d8191;
    --hata:#b3261e;--hata-zemin:#ffe0dd;--dikkat:#8a5300;--ustu:#fff;
    --r-heat:#ad4600;--r-cool:#0a62a8;--r-auto:#5b3fb5;--r-dry:#0a7468;--r-fan_only:#35682b}
  :host([koyu]){--yuzey:#122130;--kutu:#1a2d3e;--yazi:#e8f1f5;--yazi2:#a3b7c5;--cizgi:#ffffff1f;--kenar:#7d93a3;
    --hata:#ffb4ab;--hata-zemin:#5c1a16;--dikkat:#ffcf7d;--ustu:#0a141e;
    --r-heat:#ffb27a;--r-cool:#7cc7ff;--r-auto:#c5b3ff;--r-dry:#5fe3cf;--r-fan_only:#a9d8a0}
  *{box-sizing:border-box}
  [hidden]{display:none!important}
  .kok{--k:var(--r-dry);color:var(--yazi);font-size:14px;line-height:1.35;background:var(--yuzey);border:1px solid var(--cizgi);border-radius:18px;padding:14px}
  .kok.cercevesiz{border:0;padding:0;background:none;border-radius:0}
  button{font:inherit;color:inherit;border:0;background:none;padding:0;cursor:pointer;-webkit-tap-highlight-color:transparent}
  button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--k);outline-offset:2px}
  button:disabled{cursor:default;opacity:.45}
  ha-icon{--mdc-icon-size:22px;display:inline-flex;flex:none}
  .baslik{display:flex;align-items:center;gap:8px;min-height:36px;margin-bottom:8px}
  .baslik h2{flex:1;min-width:0;margin:0;font-size:17px;font-weight:600;line-height:1.2}
  .baslik>ha-icon{color:var(--k)}
  .simge{display:grid;place-items:center;width:44px;height:44px;margin:-4px 0;border-radius:12px;color:var(--yazi2)}
  .simge:hover{background:var(--kutu)}
  .liste{display:grid;gap:8px}
  .klima{border-radius:14px;background:var(--kutu);--k:var(--r-dry)}
  .satir{display:flex;align-items:center;gap:8px;padding:6px 8px 6px 0}
  .oda{flex:1;display:flex;align-items:center;gap:10px;min-width:0;min-height:52px;padding:4px 0 4px 12px;text-align:left;border-radius:14px}
  .oda ha-icon{color:var(--yazi2)}
  .oda span{min-width:0}
  .oda b{display:block;font-size:15px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .oda small{display:block;font-size:12.5px;color:var(--yazi2)}
  .klima.acik .oda ha-icon,.klima.acik .oda small{color:var(--k)}
  .klima.kopuk .oda ha-icon,.klima.kopuk .oda small{color:var(--dikkat)}
  .guc{display:grid;place-items:center;width:46px;height:46px;border-radius:50%;background:var(--yuzey);border:1px solid var(--cizgi);color:var(--yazi2);flex:none}
  .klima.acik .guc{background:var(--k);color:var(--ustu);border-color:transparent}
  .mini{display:flex;align-items:center;gap:2px}
  .mini button{display:grid;place-items:center;width:44px;height:46px;border-radius:12px}
  .mini b{min-width:34px;text-align:center;font-size:18px;font-weight:600;font-variant-numeric:tabular-nums}
  .govde{display:grid;gap:14px;padding:4px 12px 14px}
  .derece{display:flex;align-items:center;justify-content:center;gap:18px}
  .derece button{display:grid;place-items:center;width:56px;height:56px;border-radius:50%;background:var(--yuzey);border:1px solid var(--cizgi)}
  .derece button ha-icon{--mdc-icon-size:28px}
  .derece div{min-width:104px;text-align:center}
  .derece b{display:block;font-size:46px;font-weight:600;line-height:1;font-variant-numeric:tabular-nums}
  .derece small{display:block;margin-top:5px;font-size:12.5px;color:var(--yazi2)}
  .klima.acik .derece b{color:var(--k)}
  .grup{display:grid;gap:6px}
  .grup.kip{grid-template-columns:repeat(5,minmax(0,1fr))}
  .grup.fan{grid-template-columns:auto repeat(4,minmax(0,1fr));align-items:center}
  .grup.fan>span{padding-right:4px;color:var(--yazi2);font-size:13px}
  .grup.iki{grid-template-columns:repeat(2,minmax(0,1fr))}
  .sec{display:flex;align-items:center;justify-content:center;gap:6px;min-width:0;min-height:44px;padding:4px 6px;border-radius:12px;background:var(--yuzey);border:1px solid var(--cizgi);font-size:13px;font-weight:500;text-align:center}
  .kip .sec{flex-direction:column;gap:3px;min-height:60px;font-size:11.5px;padding:6px 2px}
  .sec[aria-pressed=true]{background:var(--k);color:var(--ustu);border-color:transparent}
  .hazir{display:flex;flex-wrap:wrap;gap:6px}
  .hazir .sec{padding:4px 14px}
  .hazir .sec ha-icon{--mdc-icon-size:18px;color:var(--yazi2)}
  .uyari{margin:0;padding:10px 12px;border-radius:12px;background:var(--hata-zemin);color:var(--hata);font-weight:500}
  .klima>.uyari{margin:0 12px 12px}
  .bilgi{margin:0;color:var(--yazi2);font-size:13px}
  .klima>.bilgi{padding:0 12px 14px}
  .bos{display:grid;justify-items:start;gap:10px;padding:14px;border-radius:14px;background:var(--kutu)}
  .menu{display:grid;gap:18px}
  .menu section{display:grid;gap:8px}
  .menu h3{margin:0;font-size:14px;font-weight:600}
  .kayit{display:grid;gap:8px;padding:10px;border-radius:12px;background:var(--kutu)}
  .yan{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
  .yan .esnek{flex:1 1 130px;min-width:0}
  .alan{display:grid;gap:4px;min-width:0;font-size:12.5px;color:var(--yazi2)}
  .cift{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;align-items:end}
  .cift>:first-child:nth-last-child(n+3){grid-column:1/-1}
  select,input[type=text]{width:100%;min-width:0;min-height:44px;padding:6px 10px;border-radius:10px;border:1px solid var(--kenar);background:var(--yuzey);color:var(--yazi);font:inherit;font-size:16px}
  .onay{display:flex;align-items:center;gap:10px;min-height:44px;cursor:pointer}
  .onay span{flex:1}
  input[type=checkbox]{width:22px;height:22px;margin:0;accent-color:var(--k)}
  .renkler{display:flex;flex-wrap:wrap;gap:6px}
  .renkler i{width:16px;height:16px;border-radius:50%;flex:none}
  .ana{min-height:46px;padding:0 18px;border-radius:12px;background:var(--k);color:var(--ustu);font-weight:600}
  .ikincil{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:44px;padding:0 14px;border-radius:12px;background:var(--kutu);font-weight:500}
  .kayit .ikincil{background:var(--yuzey)}
  .alt{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
  .durumlar{display:grid;gap:6px;margin:0;padding:0;list-style:none}
  .durumlar li{display:flex;gap:8px;align-items:center}
  .nokta{width:9px;height:9px;border-radius:50%;background:var(--dikkat);flex:none}
  .nokta.iyi{background:var(--r-dry)}
  .gunluk{max-height:260px;overflow:auto;border-radius:12px;background:var(--kutu);padding:4px 10px}
  .gunluk div{padding:7px 0;border-bottom:1px solid var(--cizgi);font-size:12.5px}
  .gunluk div:last-child{border:0}
  .gunluk b{font-weight:600}
  .gunluk span{color:var(--yazi2)}
  `;

  class TuyaIrKlimaKart extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: 'open' });
      this._mesgul = new Map(); // klima id -> süren komut sayısı
      this._taslak = new Map(); // klima id -> { derece, t }
      this._hatalar = new Map(); // klima id -> { metin, t }
      this._ekran = 'ana';
    }

    static getStubConfig() { return {}; }

    setConfig(c) {
      this._c = c;
      this._kok = el('div', `kok${c.cercevesiz ? ' cercevesiz' : ''}`);
      this.shadowRoot.replaceChildren(el('style', '', STIL), this._kok);
      if (this._ayar) this._ciz();
    }

    getCardSize() { return 6; }

    set hass(h) {
      const eski = this._hass;
      this._hass = h;
      this.toggleAttribute('koyu', Boolean(h.themes && h.themes.darkMode));
      if (!eski) this._yukle();
      else if (this._ayar && this._ayar.klimalar.some((k) => eski.states[k.entity_id] !== h.states[k.entity_id])) this._guncelle();
    }

    connectedCallback() { if (this._hass && !this._ayar) this._yukle(); }

    disconnectedCallback() {
      clearTimeout(this._tekrar);
      for (const x of this._hatalar.values()) clearTimeout(x.t);
      this._hatalar.clear();
      // Bekleyen sıcaklık değişikliği sayfa değişince kaybolmasın
      for (const [id, x] of [...this._taslak]) { clearTimeout(x.t); this._dereceGonder(id); }
    }

    async _ws(tur, veri) { return this._hass.callWS({ type: `tuya_ir_klima/${tur}`, ...veri }); }

    async _yukle() {
      clearTimeout(this._tekrar);
      try {
        this._ayar = await this._ws('ayar');
        this._ciz();
      } catch (e) {
        if (this._ayar) return;
        const p = el('p', 'bilgi', 'Klima entegrasyonu henüz hazır değil. 10 saniyede bir yeniden denenir.');
        this._kok.replaceChildren(this._baslik('Klimalar', 'mdi:air-conditioner'), p);
        if (this.isConnected) this._tekrar = setTimeout(() => this._yukle(), 10000);
      }
    }

    // ---------- Ekranlar ----------
    _baslik(metin, i, ...dugmeler) {
      const b = el('div', 'baslik');
      b.append(ikon(i), el('h2', '', metin), ...dugmeler);
      return b;
    }

    _simge(i, ad, tikla) {
      const b = dugme('simge', '', tikla, i);
      b.setAttribute('aria-label', ad);
      b.title = ad;
      return b;
    }

    _git(ekran) {
      this._ekran = ekran;
      this._ciz();
    }

    _ciz() {
      this._guncelleyenler = [];
      const sabit = this._ayar.gorunum.renk;
      this._kok.style.setProperty('--k', `var(--r-${{ turkuaz: 'dry', mavi: 'cool', mor: 'auto', yesil: 'fan_only' }[sabit] || 'dry'})`);
      if (this._ekran === 'kisisel') this._kisiselCiz();
      else if (this._ekran === 'gelistirici') this._gelistiriciCiz();
      else this._anaCiz();
    }

    _anaCiz() {
      const yonetici = this._hass.user && this._hass.user.is_admin;
      const dugmeler = yonetici ? [
        this._simge('mdi:palette-outline', 'Kişiselleştir', () => this._git('kisisel')),
        this._simge('mdi:wrench-outline', 'Geliştirici', () => this._git('gelistirici')),
      ] : [];
      const gorunen = this._ayar.klimalar.filter((k) => !k.gizli);
      const liste = el('div', 'liste');
      if (!gorunen.length) {
        const bos = el('div', 'bos');
        bos.append(el('span', '', this._ayar.klimalar.length ? 'Bütün klimalar gizli.' : 'Henüz klima eklenmedi.'));
        if (yonetici) {
          bos.append(this._ayar.klimalar.length
            ? dugme('ana', 'Kişiselleştir menüsünü aç', () => this._git('kisisel'))
            : dugme('ana', 'Klima ekle', () => this._git('gelistirici')));
        }
        liste.append(bos);
      }
      const secili = localStorage.getItem(SECIM);
      this._secili = gorunen.some((k) => k.id === secili) || secili === '' ? secili : gorunen[0] && gorunen[0].id;
      for (const k of gorunen) liste.append(this._klimaCiz(k));
      this._kok.replaceChildren(this._baslik('Klimalar', 'mdi:air-conditioner', ...dugmeler), liste);
      this._guncelle();
    }

    _klimaCiz(k) {
      const { gorunum, hazir } = this._ayar;
      const sade = gorunum.duzen === 'sade';
      const kutu = el('div', 'klima');
      const satir = el('div', 'satir');
      const durum = el('small');
      const metin = el('span');
      metin.append(el('b', '', k.ad), durum);
      const oda = dugme('oda', '', () => (sade ? this._ayrinti(k) : this._sec(k.id)), 'mdi:air-conditioner');
      oda.append(metin);
      const guc = dugme('guc', '', () => {
        this._cagir(k, this._acik(k) ? 'turn_off' : 'turn_on');
      }, 'mdi:power');
      const uyari = el('p', 'uyari');
      uyari.setAttribute('role', 'alert');
      const kopuk = el('p', 'bilgi', 'Kızılötesi vericiye ulaşılamıyor. Vericinin fişini ve Wi-Fi bağlantısını kontrol edin; bağlanınca kendiliğinden açılır.');

      const eksi = dugme('', '', () => this._derece(k, -1), 'mdi:minus');
      const arti = dugme('', '', () => this._derece(k, 1), 'mdi:plus');
      eksi.setAttribute('aria-label', `${k.ad} sıcaklığını azalt`);
      arti.setAttribute('aria-label', `${k.ad} sıcaklığını artır`);
      const deger = el('b');
      satir.append(oda);
      kutu.append(satir);
      const secenekler = []; // [düğme, basılı mı]
      let govde = null;
      const altBilgi = el('small');
      if (sade) {
        const mini = el('div', 'mini');
        mini.append(eksi, deger, arti);
        satir.append(mini, guc);
      } else {
        satir.append(guc);
        govde = el('div', 'govde');
        const orta = el('div');
        orta.append(deger, altBilgi);
        const derece = el('div', 'derece');
        derece.append(eksi, orta, arti);

        const kip = el('div', 'grup kip');
        for (const [id, ad, i] of KIPLER) {
          const b = dugme('sec', ad, () => this._cagir(k, 'set_hvac_mode', { hvac_mode: id }), i);
          kip.append(b);
          secenekler.push([b, () => this._acik(k) && this._d(k).state === id]);
        }
        const fan = el('div', 'grup fan');
        fan.append(el('span', '', 'Fan hızı'));
        for (const [id, ad] of FANLAR) {
          const b = dugme('sec', ad, () => this._cagir(k, 'set_fan_mode', { fan_mode: id }));
          b.setAttribute('aria-label', `Fan hızı ${ad}`);
          fan.append(b);
          secenekler.push([b, () => this._d(k).attributes.fan_mode === id]);
        }
        govde.append(derece, kip, fan);
        if (gorunum.hazir_goster && hazir.length) {
          const h = el('div', 'hazir');
          for (const x of hazir) {
            const b = dugme('sec', x.ad, () => this._hazirUygula(k, x), KIPLER.find(([id]) => id === x.kip)[2]);
            h.append(b);
            secenekler.push([b, null]);
          }
          govde.append(h);
        }
        // Kızılötesi tek yönlü: durum yanlış görünse bile iki komut da her zaman gönderilebilmeli
        const iki = el('div', 'grup iki');
        for (const [servis, ad] of [['turn_off', 'Kapat'], ['turn_on', 'Aç']]) {
          const b = dugme('sec', ad, () => this._cagir(k, servis), 'mdi:power');
          iki.append(b);
          secenekler.push([b, null]);
        }
        govde.append(iki);
        kutu.append(govde);
      }
      kutu.append(kopuk, uyari);

      this._guncelleyenler.push(() => {
        const s = this._d(k);
        const bagli = Boolean(s) && s.state !== 'unavailable' && s.state !== 'unknown';
        const acik = this._acik(k);
        const mesgul = this._mesgul.has(k.id);
        const acilmis = !sade && this._secili === k.id;
        kutu.className = `klima${!bagli ? ' kopuk' : acik ? ' acik' : ''}`;
        kutu.style.setProperty('--k', gorunum.renk === 'kip' && acik ? `var(--r-${s.state})` : '');
        const taslak = this._taslak.get(k.id);
        const hedef = taslak ? taslak.derece : bagli ? s.attributes.temperature : null;
        const icerisi = bagli && gorunum.oda_sicakligi && s.attributes.current_temperature != null
          ? `Oda ${sayi(s.attributes.current_temperature)}°${s.attributes.current_humidity == null ? '' : ` nem %${sayi(s.attributes.current_humidity)}`}` : '';
        const ne = !bagli ? 'Verici çevrimdışı' : mesgul ? 'Gönderiliyor…'
          : acik ? `${KIPLER.find(([id]) => id === s.state)[1]}${['heat', 'cool'].includes(s.state) ? ` ${sayi(hedef)}°` : ''}` : 'Kapalı';
        yaz(durum, [ne, icerisi].filter(Boolean).join(', '));
        yaz(deger, hedef == null ? '–' : `${sayi(hedef)}°`);
        const bekleyen = bagli && !acik && (s.attributes.bekleyen || []).length > 0;
        yaz(altBilgi, bekleyen || (taslak && !acik) ? 'Açılınca uygulanır' : 'Hedef sıcaklık');
        guc.disabled = !bagli;
        guc.setAttribute('aria-label', `${k.ad} klimasını ${acik ? 'kapat' : 'aç'}`);
        guc.setAttribute('aria-pressed', String(acik));
        eksi.disabled = !bagli || hedef <= s.attributes.min_temp;
        arti.disabled = !bagli || hedef >= s.attributes.max_temp;
        for (const [b, basili] of secenekler) {
          b.disabled = !bagli;
          if (basili) b.setAttribute('aria-pressed', String(bagli && basili()));
        }
        if (govde) {
          govde.hidden = !acilmis || !bagli;
          oda.setAttribute('aria-expanded', String(acilmis));
        }
        kopuk.hidden = bagli || !(acilmis || sade);
        const h = this._hatalar.get(k.id);
        uyari.hidden = !h;
        yaz(uyari, h ? h.metin : '');
      });
      return kutu;
    }

    _guncelle() { for (const f of this._guncelleyenler || []) f(); }

    // ---------- Durum ve komutlar ----------
    _d(k) { return this._hass.states[k.entity_id]; }
    _acik(k) {
      const s = this._d(k);
      return Boolean(s) && KIPLER.some(([id]) => id === s.state);
    }

    _sec(id) {
      this._secili = this._secili === id ? '' : id;
      localStorage.setItem(SECIM, this._secili);
      this._guncelle();
    }

    _ayrinti(k) {
      this.dispatchEvent(new CustomEvent('hass-more-info', { bubbles: true, composed: true, detail: { entityId: k.entity_id } }));
    }

    _hataGoster(id, metin) {
      const eski = this._hatalar.get(id);
      if (eski) clearTimeout(eski.t);
      if (metin) this._hatalar.set(id, { metin, t: setTimeout(() => this._hataGoster(id, ''), 9000) });
      else this._hatalar.delete(id);
      this._guncelle();
    }

    // Başarılıysa true döner; hata kartın içinde gösterilir
    async _cagir(k, servis, veri) {
      this._mesgul.set(k.id, (this._mesgul.get(k.id) || 0) + 1);
      this._hataGoster(k.id, '');
      try {
        await this._hass.callService('climate', servis, { entity_id: k.entity_id, ...veri }, undefined, false);
        return true;
      } catch (e) {
        this._hataGoster(k.id, hataMetni(e));
        return false;
      } finally {
        const n = this._mesgul.get(k.id) - 1;
        if (n) this._mesgul.set(k.id, n); else this._mesgul.delete(k.id);
        this._guncelle();
      }
    }

    // Art arda dokunuşlar tek komutta birleşir; klima her komutta bir kez öter
    _derece(k, yon) {
      const a = this._d(k).attributes;
      const x = this._taslak.get(k.id);
      if (x) clearTimeout(x.t);
      const derece = Math.min(a.max_temp, Math.max(a.min_temp, (x ? x.derece : a.temperature) + yon));
      this._taslak.set(k.id, { derece, t: setTimeout(() => this._dereceGonder(k.id), GONDERME_GECIKMESI) });
      this._guncelle();
    }

    async _dereceGonder(id) {
      const k = this._ayar.klimalar.find((y) => y.id === id);
      const x = this._taslak.get(id);
      await this._cagir(k, 'set_temperature', { temperature: x.derece });
      if (this._taslak.get(id) === x) { this._taslak.delete(id); this._guncelle(); }
    }

    async _hazirUygula(k, x) {
      if (!await this._cagir(k, 'set_hvac_mode', { hvac_mode: x.kip })) return;
      if (!['heat', 'cool'].includes(x.kip)) return;
      if (await this._cagir(k, 'set_temperature', { temperature: x.derece })) await this._cagir(k, 'set_fan_mode', { fan_mode: x.fan });
    }

    // ---------- Kişiselleştir ----------
    _kisiselCiz() {
      const f = kopya(this._ayar);
      const menu = el('div', 'menu');
      const bolum = (ad, ...icerik) => {
        const s = el('section');
        s.append(el('h3', '', ad), ...icerik);
        menu.append(s);
        return s;
      };
      const tekSecim = (sinif, secenekler, alanAdi, susle) => {
        const g = el('div', sinif);
        const hepsi = secenekler.map(([id, ad]) => {
          const b = dugme('sec', ad, () => {
            f.gorunum[alanAdi] = id;
            hepsi.forEach(([d, x]) => x.setAttribute('aria-pressed', String(d === id)));
          });
          if (susle) susle(b, id);
          b.setAttribute('aria-pressed', String(f.gorunum[alanAdi] === id));
          g.append(b);
          return [id, b];
        });
        return g;
      };
      const kutucuk = (ad, alanAdi) => {
        const l = el('label', 'onay');
        const i = el('input');
        i.type = 'checkbox';
        i.checked = f.gorunum[alanAdi];
        i.addEventListener('change', () => { f.gorunum[alanAdi] = i.checked; });
        l.append(el('span', '', ad), i);
        return l;
      };

      bolum('Görünüm', tekSecim('grup iki', [['genis', 'Tüm düğmeler'], ['sade', 'Sade']], 'duzen'),
        el('p', 'bilgi', 'Sade görünümde her oda tek satırdır: sıcaklık ve açma-kapama.'),
        kutucuk('Oda sıcaklığını göster', 'oda_sicakligi'), kutucuk('Hazır ayar düğmelerini göster', 'hazir_goster'));
      bolum('Renk', tekSecim('renkler', RENKLER, 'renk', (b, id) => {
        const i = el('i');
        const r = { turkuaz: 'dry', mavi: 'cool', mor: 'auto', yesil: 'fan_only' }[id];
        i.style.background = r ? `var(--r-${r})` : 'linear-gradient(90deg,var(--r-heat) 50%,var(--r-cool) 50%)';
        b.prepend(i);
      }));

      const odalar = el('div', 'liste');
      const odaCiz = () => odalar.replaceChildren(...f.klimalar.map((k, n) => {
        const kayit = el('div', 'kayit yan');
        const ad = el('input', 'esnek');
        ad.type = 'text';
        ad.maxLength = 40;
        ad.value = k.ad;
        ad.setAttribute('aria-label', 'Klima adı');
        ad.addEventListener('input', () => { k.ad = ad.value; });
        const tasi = (yon) => {
          f.klimalar.splice(n + yon, 0, ...f.klimalar.splice(n, 1));
          odaCiz();
        };
        const yukari = this._simge('mdi:arrow-up', `${k.ad} yukarı`, () => tasi(-1));
        const asagi = this._simge('mdi:arrow-down', `${k.ad} aşağı`, () => tasi(1));
        yukari.disabled = n === 0;
        asagi.disabled = n === f.klimalar.length - 1;
        const goz = this._simge(k.gizli ? 'mdi:eye-off-outline' : 'mdi:eye-outline', k.gizli ? `${k.ad} gizli, göster` : `${k.ad} görünüyor, gizle`, () => {
          k.gizli = !k.gizli;
          odaCiz();
        });
        kayit.append(ad, yukari, asagi, goz);
        return kayit;
      }));
      odaCiz();
      if (f.klimalar.length) bolum('Odalar', odalar);

      const hazirlar = el('div', 'liste');
      const ekle = dugme('ikincil', 'Hazır ayar ekle', () => {
        f.hazir.push({ ad: 'Yeni', kip: 'heat', derece: 24, fan: 'auto' });
        hazirCiz();
      }, 'mdi:plus');
      const hazirCiz = () => {
        ekle.hidden = f.hazir.length >= 8;
        hazirlar.replaceChildren(...f.hazir.map((x, n) => {
          const kayit = el('div', 'kayit');
          const ust = el('div', 'yan');
          const ad = el('input', 'esnek');
          ad.type = 'text';
          ad.maxLength = 20;
          ad.value = x.ad;
          ad.setAttribute('aria-label', 'Hazır ayar adı');
          ad.addEventListener('input', () => { x.ad = ad.value; });
          ust.append(ad, this._simge('mdi:delete-outline', `${x.ad} hazır ayarını sil`, () => { f.hazir.splice(n, 1); hazirCiz(); }));
          const alt = el('div', 'cift');
          alt.append(alan('Kip', secim(KIPLER, x.kip, (d) => { x.kip = d; hazirCiz(); })));
          if (['heat', 'cool'].includes(x.kip)) {
            alt.append(alan('Sıcaklık', secim(KOMUTLAR[3][2], x.derece, (d) => { x.derece = Number(d); })),
              alan('Fan hızı', secim(FANLAR, x.fan, (d) => { x.fan = d; })));
          }
          kayit.append(ust, alt);
          return kayit;
        }));
      };
      hazirCiz();
      bolum('Hazır ayarlar', hazirlar, ekle);

      menu.append(this._kaydetSatiri(() => ({ gorunum: f.gorunum, hazir: f.hazir, klimalar: f.klimalar })));
      this._kok.replaceChildren(this._baslik('Kişiselleştir', 'mdi:palette-outline',
        this._simge('mdi:close', 'Kapat', () => this._git('ana'))), menu);
    }

    _kaydetSatiri(topla) {
      const sar = el('section');
      const alt = el('div', 'alt');
      const uyari = el('p', 'uyari');
      uyari.setAttribute('role', 'alert');
      uyari.hidden = true;
      const kaydet = dugme('ana', 'Kaydet', async () => {
        kaydet.disabled = true;
        uyari.hidden = true;
        try {
          this._ayar = await this._ws('ayar_kaydet', topla());
          this._git('ana');
        } catch (e) {
          yaz(uyari, hataMetni(e));
          uyari.hidden = false;
          kaydet.disabled = false;
        }
      });
      alt.append(kaydet, dugme('ikincil', 'Vazgeç', () => this._git('ana')));
      sar.append(uyari, alt);
      return sar;
    }

    // ---------- Geliştirici ----------
    async _gelistiriciCiz() {
      const menu = el('div', 'menu');
      const bekle = el('p', 'bilgi', 'Tuya bilgileri okunuyor…');
      menu.append(bekle);
      this._kok.replaceChildren(this._baslik('Geliştirici', 'mdi:wrench-outline',
        this._simge('mdi:close', 'Kapat', () => this._git('ana'))), menu);
      let d;
      try {
        d = await this._ws('gelistirici');
      } catch (e) {
        bekle.className = 'uyari';
        yaz(bekle, hataMetni(e));
        return;
      }
      const f = kopya(this._ayar);
      const bolum = (ad, ...icerik) => {
        const s = el('section');
        s.append(el('h3', '', ad), ...icerik);
        return s;
      };
      const satir = (iyi, metin) => {
        const li = el('li');
        li.append(el('i', `nokta${iyi ? ' iyi' : ''}`), el('span', '', metin));
        return li;
      };
      const kumandaAdi = (x) => `${x.ad}${x.oda ? ` (${x.oda})` : ''}${x.cevrimici ? '' : ', çevrimdışı'}`;
      const kumandalar = d.kumandalar.map((x) => [x.tuya_id, kumandaAdi(x)]);

      // Bağlantı
      const durumlar = el('ul', 'durumlar');
      if (!d.oturumlar.length) durumlar.append(satir(false, 'Yüklü Tuya oturumu yok. Ayarlar > Cihazlar bölümünden Tuya entegrasyonunu kontrol edin.'));
      d.oturumlar.forEach((o, n) => durumlar.append(satir(o.bildirim, `Tuya oturumu ${n + 1}: ${o.aygit} aygıt, anlık bildirim ${o.bildirim ? 'açık' : 'kapalı'}`)));
      d.vericiler.forEach((v) => durumlar.append(satir(v.cevrimici, `Verici ${v.ad}${v.oda ? ` (${v.oda})` : ''}: ${v.cevrimici ? 'çevrimiçi' : 'çevrimdışı'}`)));

      // Eşleştirme
      const sensorler = (tur) => [['', 'Yok'], ...Object.values(this._hass.states)
        .filter((s) => s.entity_id.startsWith('sensor.') && s.attributes.device_class === tur)
        .map((s) => [s.entity_id, s.attributes.friendly_name || s.entity_id])
        .sort((a, b) => a[1].localeCompare(b[1], 'tr'))];
      const eslesme = el('div', 'liste');
      const esCiz = () => eslesme.replaceChildren(...f.klimalar.map((k, n) => {
        const kayit = el('div', 'kayit');
        const ust = el('div', 'yan');
        const ad = el('input', 'esnek');
        ad.type = 'text';
        ad.maxLength = 40;
        ad.value = k.ad;
        ad.setAttribute('aria-label', 'Klima adı');
        ad.addEventListener('input', () => { k.ad = ad.value; });
        ust.append(ad, this._simge('mdi:delete-outline', `${k.ad} klimasını listeden çıkar`, () => { f.klimalar.splice(n, 1); esCiz(); }));
        const alt = el('div', 'cift');
        const bilinen = kumandalar.some(([id]) => id === k.tuya_id) ? kumandalar : [[k.tuya_id, 'Tuya\'da bulunamadı'], ...kumandalar];
        alt.append(alan('Tuya kumandası', secim(bilinen, k.tuya_id, (x) => { k.tuya_id = x; })),
          alan('Oda sıcaklığı', secim(sensorler('temperature'), k.sicaklik, (x) => { k.sicaklik = x; })),
          alan('Oda nemi', secim(sensorler('humidity'), k.nem, (x) => { k.nem = x; })));
        kayit.append(ust, alt);
        return kayit;
      }));
      esCiz();
      const ekle = dugme('ikincil', 'Klima ekle', () => {
        const x = d.kumandalar.find((y) => !f.klimalar.some((k) => k.tuya_id === y.tuya_id)) || d.kumandalar[0];
        let n = 1;
        while (f.klimalar.some((k) => k.id === `klima_${n}`)) n += 1;
        f.klimalar.push({ id: `klima_${n}`, ad: x.oda || x.ad, tuya_id: x.tuya_id, sicaklik: '', nem: '', gizli: false });
        esCiz();
      }, 'mdi:plus');
      ekle.disabled = !d.kumandalar.length;

      // Komut deneme
      const dene = { tuya_id: kumandalar.length ? kumandalar[0][0] : '', kod: 'PowerOff', deger: null };
      const sonuc = el('p', 'bilgi');
      sonuc.setAttribute('role', 'status');
      const degerYeri = el('div');
      const degerCiz = () => {
        const s = KOMUTLAR.find(([kod]) => kod === dene.kod)[2];
        dene.deger = s ? s[0][0] : null;
        degerYeri.hidden = !s;
        degerYeri.replaceChildren(...(s ? [alan('Değer', secim(s, dene.deger, (x) => { dene.deger = Number(x); }))] : []));
      };
      const deneAlan = el('div', 'cift');
      deneAlan.append(alan('Kumanda', secim(kumandalar, dene.tuya_id, (x) => { dene.tuya_id = x; })),
        alan('Komut', secim(KOMUTLAR, dene.kod, (x) => { dene.kod = x; degerCiz(); })), degerYeri);
      degerCiz();
      const gonder = dugme('ana', 'Komutu gönder', async () => {
        gonder.disabled = true;
        yaz(sonuc, 'Gönderiliyor…');
        try {
          const r = await this._ws('dene', { tuya_id: dene.tuya_id, kod: dene.kod, ...(dene.deger === null ? {} : { deger: dene.deger }) });
          yaz(sonuc, `Tuya kabul etti (${r.ms} ms). Klimadan bip sesi gelmeliydi.`);
        } catch (e) {
          yaz(sonuc, hataMetni(e));
        }
        gonder.disabled = false;
        gunlukYenile();
      });
      gonder.disabled = !kumandalar.length;
      const denemeKutusu = el('div', 'kayit');
      denemeKutusu.append(deneAlan, gonder, sonuc);

      // Durum düzeltme
      const duzelt = el('div', 'liste');
      for (const k of this._ayar.klimalar) {
        const kayit = el('div', 'kayit yan');
        const ad = el('span', 'esnek', k.ad);
        const say = (acik) => dugme('ikincil', acik ? 'Açık say' : 'Kapalı say', async () => {
          try {
            await this._ws('duzelt', { id: k.id, acik });
            yaz(ad, `${k.ad}: ${acik ? 'açık' : 'kapalı'} sayıldı`);
          } catch (e) {
            yaz(ad, hataMetni(e));
          }
        });
        kayit.append(ad, say(true), say(false));
        duzelt.append(kayit);
      }

      // Günlük
      const gunluk = el('div', 'gunluk');
      const gunlukCiz = (liste) => gunluk.replaceChildren(...(liste.length ? liste.map((x) => {
        const s = el('div');
        s.append(el('b', '', `${x.kumanda} ${x.yon === 'giden' ? '→' : '←'} ${x.komut}`),
          el('span', '', ` ${x.sonuc}${x.ms == null ? '' : `, ${x.ms} ms`}, ${new Date(x.zaman).toLocaleTimeString('tr-TR')}`));
        return s;
      }) : [el('div', '', 'Yeniden başlatmadan beri komut yok.')]));
      const gunlukYenile = async () => {
        try { gunlukCiz((await this._ws('gelistirici')).gunluk); } catch (e) { gunluk.replaceChildren(el('div', '', hataMetni(e))); }
      };
      gunlukCiz(d.gunluk);

      menu.replaceChildren(
        bolum('Bağlantı', durumlar),
        bolum('Klima eşleştirme', eslesme, ekle, this._kaydetSatiri(() => ({ klimalar: f.klimalar }))),
        bolum('Komut dene', el('p', 'bilgi', 'Kapat dışındaki her komut klimayı açar.'), denemeKutusu),
        ...(this._ayar.klimalar.length ? [bolum('Durumu düzelt', el('p', 'bilgi', 'Klima kendi kumandasıyla açılıp kapatıldıysa buradan düzeltin. Klimaya komut gitmez.'), duzelt)] : []),
        bolum('Günlük', gunluk, dugme('ikincil', 'Yenile', gunlukYenile, 'mdi:refresh')),
        el('p', 'bilgi', `Kart ${SURUM}, entegrasyon ${this._ayar.surum}`),
      );
    }
  }

  if (!customElements.get('tuya-ir-klima-kart')) {
    customElements.define('tuya-ir-klima-kart', TuyaIrKlimaKart);
    window.customCards = window.customCards || [];
    window.customCards.push({ type: 'tuya-ir-klima-kart', name: 'Tuya IR Klima', description: 'Kızılötesi kumandalı klimalar' });
  }
})();
