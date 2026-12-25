"""Tuya IR Klima sabitleri."""

DOMAIN = "tuya_ir_klima"
SURUM = "1.0.0"
TUYA = "tuya"

# Tuya bulutundaki aygıt türleri
KATEGORI_KLIMA = "infrared_ac"
KATEGORI_VERICI = "wnykq"

# Sanal klima kumandasının kabul ettiği komutlar
KOD_AC = "PowerOn"
KOD_KAPAT = "PowerOff"
KOD_KIP = "M"
KOD_SICAKLIK = "T"
KOD_FAN = "F"
KODLAR = (KOD_AC, KOD_KAPAT, KOD_KIP, KOD_SICAKLIK, KOD_FAN)

# Bulutun bildirdiği durum alanları
DURUM_GUC = "power"
DURUM_KIP = "mode"
DURUM_SICAKLIK = "temp"
DURUM_FAN = "wind"
