"""Kırak Metal · 4. pres alınsın mı? Soğuk dövme hattı (H1) için kapasite yatırımı kararı.

Soru: Talep büyüdükçe H1'in 3 presi yetmeyecek. Fazla iş fasona gider (pahalı), fasoncu da yetmezse satış kaybedilir.
Seçenekler 8 yıl (2027–2034) boyunca vergi sonrası toplam maliyetin bugünkü değeriyle karşılaştırılır:
  A  Hiç alma: fason + kayıp satış
  B  Şimdi al (Ocak 2027)
  C  En iyi yılda al (alım yılı 0–5 arasında denenir, en ucuzu seçilir)
  D  Önce verimlilik (P2'de SMED + OEE %75 → %78), pres yine en iyi yılda

Girdiler gerçek veriden (veri/): 2026 H1 talep saati (Ocak–Ekim × 2025'in yıl sonu oranı), 2024–2026 büyüme,
saat başına katkı payı (net satış − birim maliyet). Fason primi ve "yük eşiği" Üretim Planlama projesindeki
doğrusal programın sonuçlarından ayarlandı (ciktilar/kalibrasyon.txt). Fiyat ve maliyetler enflasyonla büyür,
iskonto oranı nominal WACC (Finans kursundaki Kırak hesabı, %33,9).

Çalıştırma: python yatirim.py [site_veri.js]
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import pandas as pd

KOK = Path(__file__).resolve().parent
VERI = KOK / "veri"
CIKTI = KOK / "ciktilar"

# --- Hat ve yatırım varsayımları (2026 fiyatlarıyla) ---
VARDIYA, DK, GUN, PLANLI_DURUS, OEE = 2, 480, 250, 0.07, 0.75
KAP_MAKINE = VARDIYA * DK * GUN * (1 - PLANLI_DURUS) * OEE / 60   # bir presin yıllık efektif saati
ESIK = 0.92            # yıllık ortalama yük bunu aşınca fazlası fasona gider (stokla yumuşatılamayan tepe haftalar)
FASON_PRIM_SAAT = 400  # fasona giden her efektif saatin ek maliyeti, ₺ (planlama modeli: 330–600 ₺)
FASON_TAVAN = 2080     # fasoncunun yıllık alabileceği H1 işi, efektif saat (haftada 700 paket)
PRES_FIYAT = 7_000_000 # Ocak 2027, kurulum ve temel dahil, ₺
BAKIM_ORAN = 0.03      # yıllık bakım, alış fiyatının %3'ü (enflasyonla büyür)
OMUR = 10              # vergi amortismanı, yıl (doğrusal)
EKONOMIK_OMUR = 15     # pres 15 yılda değersizleşir; 8. yılın sonunda bugünkü fiyatın %47'si eder
VERGI = 0.25
ENFLASYON = 0.25
WACC = 0.3386
VERIM_MALIYET = 450_000   # SMED kiti, eğitim, hızlı kalıp bağlama aparatları (2027)
VERIM_OEE = 0.78
VERIM_SAAT = 76           # P2 kalıp değişiminin P1 seviyesine inmesiyle yılda kazanılan saat (kokpit: ayda 6,3)
YIL = 8


def girdiler():
    s = pd.concat([pd.read_csv(f, sep=";", decimal=",", encoding="utf-8-sig") for f in sorted(glob.glob(str(VERI / "Satislar_*.csv")))]).drop_duplicates()
    r = pd.read_csv(VERI / "rotalar.csv", sep=";", decimal=",", encoding="utf-8-sig").set_index("UrunKodu")
    t = pd.to_datetime(s.Tarih, format="%d.%m.%Y")
    s = s.assign(Yil=t.dt.year, Ay=t.dt.month, Hat=s.UrunKodu.map(r.Hat))
    s = s[s.Hat == "H1"].copy()
    s["saat"] = s.Adet * s.UrunKodu.map(r.CevrimDk) / 60
    s["net"] = s.Adet * s.BirimFiyat * (1 - s.IskontoOrani)
    s["mal"] = s.Adet * s.UrunKodu.map(r.BirimMaliyet2026)
    yil = s.groupby("Yil").saat.sum()
    ytd = s[s.Ay <= 10].groupby("Yil").saat.sum()
    d2026 = ytd[2026] * yil[2025] / ytd[2025]
    s26 = s[s.Yil == 2026]
    return {
        "talep2024": round(yil[2024]), "talep2025": round(yil[2025]), "talep2026": round(d2026),
        "buyume": float(round(((d2026 / yil[2024]) ** 0.5 - 1), 4)),
        "marjSaat": round((s26.net.sum() - s26.mal.sum()) / s26.saat.sum()),
    }


def model(g, pres_fiyat=PRES_FIYAT, wacc=WACC, alim=None, verim=False, G=None):
    """alim: None = hiç alma, k = k. yılın sonunda al (0 = Ocak 2027). Döner: yıl yıl tablo ve toplam maliyetin bugünkü değeri."""
    G = G or girdiler()
    oee_kat = VERIM_OEE / OEE if verim else 1
    satir, bd = [], 0.0
    if verim:
        bd += VERIM_MALIYET
    if alim is not None:
        bd += pres_fiyat * (1 + ENFLASYON) ** alim / (1 + wacc) ** alim
    for y in range(1, YIL + 1):
        talep = G["talep2026"] * (1 + g) ** y
        makine = 3 + (1 if alim is not None and y > alim else 0)
        kap = makine * KAP_MAKINE * oee_kat + (VERIM_SAAT * oee_kat if verim else 0)
        fazla = max(0.0, talep - ESIK * kap)
        fason = min(fazla, FASON_TAVAN)
        kayip = fazla - fason
        enf = (1 + ENFLASYON) ** y
        maliyet = (fason * FASON_PRIM_SAAT + kayip * G["marjSaat"]) * enf
        amort = 0.0
        if alim is not None and y > alim:
            alis = pres_fiyat * (1 + ENFLASYON) ** alim
            maliyet += alis * BAKIM_ORAN * (1 + ENFLASYON) ** (y - alim - 1)
            amort = alis / OMUR if y - alim <= OMUR else 0
        nakit = maliyet * (1 - VERGI) - amort * VERGI
        if alim is not None and y == YIL:   # dönem sonunda pres satılmış sayılır: piyasa değeri, defter değerinin üstü vergilenir
            alis = pres_fiyat * (1 + ENFLASYON) ** alim
            yas = YIL - alim
            piyasa = alis * (1 + ENFLASYON) ** yas * max(0.0, 1 - yas / EKONOMIK_OMUR)
            defter = alis * max(0, OMUR - yas) / OMUR
            nakit -= piyasa - (piyasa - defter) * VERGI
        if verim and y == 1:
            nakit -= VERIM_MALIYET * VERGI   # gider yazılır, vergi kalkanı
        bd += nakit / (1 + wacc) ** y
        satir.append({"yil": 2026 + y, "talep": round(talep), "kapasite": round(kap), "ic": round(min(talep, ESIK * kap)),
                      "fason": round(fason), "kayip": round(kayip), "maliyet": round(maliyet)})
    return {"tablo": satir, "bd": bd}


def secenekler(g, pres_fiyat=PRES_FIYAT, wacc=WACC, G=None):
    G = G or girdiler()
    A = model(g, pres_fiyat, wacc, None, False, G)
    B = model(g, pres_fiyat, wacc, 0, False, G)
    yillar = [model(g, pres_fiyat, wacc, k, False, G) for k in range(6)]
    kC = min(range(6), key=lambda k: yillar[k]["bd"])
    C = A if A["bd"] <= yillar[kC]["bd"] else yillar[kC]
    vy = [model(g, pres_fiyat, wacc, k, True, G) for k in range(6)] + [model(g, pres_fiyat, wacc, None, True, G)]
    kD = min(range(7), key=lambda k: vy[k]["bd"])
    return {"A": A["bd"], "B": B["bd"], "C": C["bd"], "C_yil": None if C is A else 2027 + kC, "D": vy[kD]["bd"], "D_yil": None if kD == 6 else 2027 + kD}


def main():
    G = girdiler()
    print("Girdiler:", G)
    print(f"Bir presin yıllık efektif kapasitesi {KAP_MAKINE:,.0f} saat; 3 pres {3 * KAP_MAKINE:,.0f} saat; 2026 yükü %{G['talep2026'] / (3 * KAP_MAKINE) * 100:.1f}")
    CIKTI.mkdir(exist_ok=True)
    for g in (0.0, 0.04, 0.08, 0.12):
        s = secenekler(g, G=G)
        print(f"büyüme %{g * 100:.0f}: hiç alma {s['A'] / 1e6:6.2f} M · şimdi al {s['B'] / 1e6:6.2f} M · en iyi yıl {s['C_yil']} {s['C'] / 1e6:6.2f} M · verimlilik + pres {s['D_yil']} {s['D'] / 1e6:6.2f} M")
    g0 = round(float(G["buyume"]), 2)
    tablo = pd.DataFrame(model(g0, alim=None, G=G)["tablo"])
    print(f"\nHiç alma, büyüme %{g0 * 100:.0f}:\n", tablo.to_string(index=False))
    tablo.to_csv(CIKTI / "hic_alma.csv", sep=";", index=False, encoding="utf-8-sig")
    veri = {"g": G, "p": {"kapMakine": KAP_MAKINE, "esik": ESIK, "fasonPrim": FASON_PRIM_SAAT, "fasonTavan": FASON_TAVAN, "presFiyat": PRES_FIYAT,
                          "bakim": BAKIM_ORAN, "omur": OMUR, "ekoOmur": EKONOMIK_OMUR, "vergi": VERGI, "enflasyon": ENFLASYON, "wacc": WACC, "verimMaliyet": VERIM_MALIYET,
                          "oee": OEE, "verimOee": VERIM_OEE, "verimSaat": VERIM_SAAT, "yil": YIL},
            "kontrol": {f"{g:.2f}": secenekler(g, G=G) for g in (0.0, 0.08, 0.12)}}
    (CIKTI / "yatirim.json").write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text("/* 4. pres yatırım kararı girdileri: github.com/aliberkkirak/kirak-yatirim-karari, yatirim.py ile üretildi. */\n"
                                     "window.YATIRIM=" + json.dumps(veri, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
        print("site verisi →", sys.argv[1])


if __name__ == "__main__":
    main()
