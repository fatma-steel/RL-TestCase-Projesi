import ast

from radon.complexity import cc_rank, cc_visit
from radon.metrics import h_visit, mi_rank, mi_visit
from radon.raw import analyze

METRIK_ACIKLAMALARI = {
    "cyclomatic_complexity": "Cyclomatic karmasiklik (bagimsiz yol sayisi)",
    "cc_derecesi": "Karmasiklik derecesi (A en iyi, F en kotu)",
    "maintainability_index": "Bakim yapilabilirlik indeksi (0-100)",
    "mi_derecesi": "Bakim derecesi (A iyi, C kotu)",
    "loc": "Toplam satir sayisi",
    "lloc": "Mantiksal satir sayisi",
    "sloc": "Kaynak kod satir sayisi",
    "yorum_satiri": "Yorum satiri sayisi",
    "cok_satirli_metin": "Cok satirli metin (docstring) satiri",
    "bos_satir": "Bos satir sayisi",
    "h1_benzersiz_operator": "Halstead h1: benzersiz operator sayisi",
    "h2_benzersiz_operand": "Halstead h2: benzersiz operand sayisi",
    "N1_toplam_operator": "Halstead N1: toplam operator sayisi",
    "N2_toplam_operand": "Halstead N2: toplam operand sayisi",
    "kelime_dagarcigi": "Halstead kelime dagarcigi (h1 + h2)",
    "program_uzunlugu": "Halstead program uzunlugu (N1 + N2)",
    "hacim": "Halstead hacim",
    "zorluk": "Halstead zorluk",
    "efor": "Halstead efor",
    "tahmini_sure_sn": "Halstead tahmini yazma suresi (saniye)",
    "tahmini_hata": "Halstead tahmini hata sayisi",
    "parametre_sayisi": "Fonksiyon parametre sayisi",
    "donus_sayisi": "return ifadesi sayisi",
    "en_derin_ic_ice": "En derin ic ice blok seviyesi",
    "optimum_test_sayisi": "Onerilen minimum test sayisi (cyclomatic karmasiklik kadar)",
}


def _derinlik(dugum, seviye=0):
    bloklar = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.AsyncFor, ast.AsyncWith)
    en_derin = seviye
    for cocuk in ast.iter_child_nodes(dugum):
        yeni = seviye + 1 if isinstance(cocuk, bloklar) else seviye
        en_derin = max(en_derin, _derinlik(cocuk, yeni))
    return en_derin


def metrikleri_hesapla(kaynak, fonksiyon_adi=None):
    sonuc = {}
    agac = ast.parse(kaynak)
    bloklar = cc_visit(kaynak)
    if fonksiyon_adi:
        bloklar = [b for b in bloklar if b.name == fonksiyon_adi] or bloklar
    karmasiklik = max((b.complexity for b in bloklar), default=1)
    sonuc["cyclomatic_complexity"] = karmasiklik
    sonuc["cc_derecesi"] = cc_rank(karmasiklik)
    mi = mi_visit(kaynak, multi=True)
    sonuc["maintainability_index"] = round(mi, 2)
    sonuc["mi_derecesi"] = mi_rank(mi)
    ham = analyze(kaynak)
    sonuc["loc"] = ham.loc
    sonuc["lloc"] = ham.lloc
    sonuc["sloc"] = ham.sloc
    sonuc["yorum_satiri"] = ham.comments
    sonuc["cok_satirli_metin"] = ham.multi
    sonuc["bos_satir"] = ham.blank
    halstead = h_visit(kaynak).total
    sonuc["h1_benzersiz_operator"] = halstead.h1
    sonuc["h2_benzersiz_operand"] = halstead.h2
    sonuc["N1_toplam_operator"] = halstead.N1
    sonuc["N2_toplam_operand"] = halstead.N2
    sonuc["kelime_dagarcigi"] = halstead.vocabulary
    sonuc["program_uzunlugu"] = halstead.length
    sonuc["hacim"] = round(halstead.volume, 2)
    sonuc["zorluk"] = round(halstead.difficulty, 2)
    sonuc["efor"] = round(halstead.effort, 2)
    sonuc["tahmini_sure_sn"] = round(halstead.time, 2)
    sonuc["tahmini_hata"] = round(halstead.bugs, 3)
    fonksiyonlar = [d for d in agac.body if isinstance(d, ast.FunctionDef)]
    if fonksiyon_adi:
        fonksiyonlar = [d for d in fonksiyonlar if d.name == fonksiyon_adi] or fonksiyonlar
    hedef = fonksiyonlar[0] if fonksiyonlar else agac
    if isinstance(hedef, ast.FunctionDef):
        sonuc["parametre_sayisi"] = len(hedef.args.args) + (1 if hedef.args.vararg else 0)
    else:
        sonuc["parametre_sayisi"] = 0
    sonuc["donus_sayisi"] = sum(isinstance(d, ast.Return) for d in ast.walk(hedef))
    sonuc["en_derin_ic_ice"] = _derinlik(hedef)
    sonuc["optimum_test_sayisi"] = karmasiklik
    return sonuc


def metrik_tablosu(kaynak, fonksiyon_adi=None):
    degerler = metrikleri_hesapla(kaynak, fonksiyon_adi)
    return [{"Metrik": anahtar, "Deger": degerler[anahtar], "Aciklama": METRIK_ACIKLAMALARI[anahtar]}
            for anahtar in METRIK_ACIKLAMALARI]
