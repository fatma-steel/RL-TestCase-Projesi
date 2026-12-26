import io
import time

import pandas as pd

from motor.ajan import QTabloDeposu
from motor.calistirici import oturum_baslat
from motor.metrikler import metrikleri_hesapla
from motor.veri_setleri import veri_seti_yukle

DENEY_PROTOKOLU = [
    ("TestGenEvalLite", True, "Gelistirme / odul fonksiyonu ayari (egitim)"),
    ("TestGenEval", False, "Ana deney: coverage, mutation score, sure"),
    ("HumanEval", False, "Bagimsiz dis test"),
    ("67_Python_Code_Small_DataSet", False, "Bagimsiz dis test"),
]


def _ortalama(seri):
    seri = pd.to_numeric(seri, errors="coerce").dropna()
    return round(float(seri.mean()), 1) if len(seri) else None


def ornegi_calistir(ornek, q_tablo, egitim, adim):
    satirlar = []
    temel = {"Veri Seti": ornek["veri_seti"], "Ornek": ornek["kimlik"]}
    try:
        metrik = metrikleri_hesapla(ornek["kaynak"], (ornek["fonksiyonlar"] or [None])[0])
    except Exception:
        metrik = {}
    baslangic = time.perf_counter()
    sonuc = oturum_baslat(ornek["kaynak"], fonksiyonlar=ornek["fonksiyonlar"], adim=adim, q_tablo=q_tablo,
                          egitim=egitim, zaman_asimi=180)
    gecen = round(time.perf_counter() - baslangic, 2)
    ortak = dict(temel, **{"Derlendi": sonuc["derlendi"], "Calistirilabildi": sonuc["ice_aktarildi"] and sonuc["derlendi"],
                          "Analiz Suresi (sn)": gecen, "Cyclomatic": metrik.get("cyclomatic_complexity"),
                          "MI": metrik.get("maintainability_index"), "SLOC": metrik.get("sloc"),
                          "Tahmini Hata": metrik.get("tahmini_hata"), "Optimum Test": metrik.get("optimum_test_sayisi")})
    if not sonuc["fonksiyonlar"]:
        satirlar.append(dict(ortak, **{"Fonksiyon": None, "Satir Kapsami %": None, "Dal Kapsami %": None,
                                        "Test Sayisi": 0, "Mutasyon Skoru %": None, "Test Derlenme %": None,
                                        "Test Suresi (ms)": None, "Not": sonuc.get("hata")}))
    for fonksiyon in sonuc["fonksiyonlar"]:
        mutasyon = fonksiyon.get("mutasyon") or {}
        notlar = []
        if fonksiyon.get("supheli_girdiler"):
            notlar.append("Zaman asimi / asiri cikti veren girdi: " +
                          ", ".join("(" + ", ".join(s["argumanlar"]) + ")" for s in fonksiyon["supheli_girdiler"]))
        satirlar.append(dict(ortak, **{"Fonksiyon": fonksiyon["ad"], "Satir Kapsami %": fonksiyon["satir_kapsami"],
                                        "Dal Kapsami %": fonksiyon.get("dal_kapsami"),
                                        "Test Sayisi": fonksiyon["test_sayisi"],
                                        "Mutasyon Skoru %": mutasyon.get("skor"),
                                        "Test Derlenme %": fonksiyon["derlenme_orani"],
                                        "Test Suresi (ms)": fonksiyon["calisma_suresi_ms"],
                                        "Not": "; ".join(notlar) or None}))
    return satirlar, sonuc.get("q_tablo") or q_tablo


def veri_seti_ozeti(detay):
    ozet = []
    for ad, grup in detay.groupby("Veri Seti", sort=False):
        ornekler = grup.drop_duplicates("Ornek")
        fonksiyonlu = grup[grup["Fonksiyon"].notna()]
        ozet.append({
            "Veri Seti": ad,
            "Ornek Sayisi": len(ornekler),
            "Compilation Rate %": round(100 * ornekler["Derlendi"].mean(), 1) if len(ornekler) else None,
            "Calistirilabilir %": round(100 * ornekler["Calistirilabildi"].mean(), 1) if len(ornekler) else None,
            "Fonksiyon Sayisi": len(fonksiyonlu),
            "Ort. Satir Kapsami %": _ortalama(fonksiyonlu["Satir Kapsami %"]),
            "Ort. Dal Kapsami %": _ortalama(fonksiyonlu["Dal Kapsami %"]),
            "Ort. Mutation Score %": _ortalama(fonksiyonlu["Mutasyon Skoru %"]),
            "Toplam Test": int(fonksiyonlu["Test Sayisi"].sum()) if len(fonksiyonlu) else 0,
            "Ort. Test Derlenme %": _ortalama(fonksiyonlu["Test Derlenme %"]),
            "Ort. Test Execution Time (ms)": _ortalama(fonksiyonlu["Test Suresi (ms)"]),
            "Toplam Analiz Suresi (sn)": round(float(ornekler["Analiz Suresi (sn)"].sum()), 1),
        })
    return pd.DataFrame(ozet)


def toplu_calistir(plan, adim=100, ilerleme=None):
    depo = QTabloDeposu()
    q_tablo = depo.kopya()
    tum_satirlar = []
    hatalar = []
    for ad, adet, egitim in plan:
        try:
            ornekler = veri_seti_yukle(ad, adet)
        except Exception as hata:
            hatalar.append(f"{ad} yuklenemedi: {hata}")
            continue
        for sira, ornek in enumerate(ornekler, 1):
            if ilerleme:
                ilerleme(ad, sira, len(ornekler), ornek["baslik"])
            satirlar, yeni_tablo = ornegi_calistir(ornek, q_tablo, egitim, adim)
            if egitim:
                q_tablo = yeni_tablo
            for satir in satirlar:
                satir["Mod"] = "Egitim" if egitim else "Degerlendirme"
            tum_satirlar.extend(satirlar)
        if egitim:
            depo.kaydet(q_tablo)
    detay = pd.DataFrame(tum_satirlar)
    ozet = veri_seti_ozeti(detay) if len(detay) else pd.DataFrame()
    return detay, ozet, hatalar


def excel_raporu(detay, ozet):
    tampon = io.BytesIO()
    with pd.ExcelWriter(tampon, engine="openpyxl") as yazici:
        ozet.to_excel(yazici, sheet_name="Veri Seti Ozeti", index=False)
        detay.to_excel(yazici, sheet_name="Detay", index=False)
        for sayfa in yazici.sheets.values():
            for sutun in sayfa.columns:
                genislik = max(len(str(h.value or "")) for h in sutun[:200])
                sayfa.column_dimensions[sutun[0].column_letter].width = min(60, max(10, genislik + 2))
    return tampon.getvalue()
