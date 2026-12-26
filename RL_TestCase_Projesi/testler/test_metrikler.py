from motor.metrikler import metrik_tablosu, metrikleri_hesapla

KOD = '''def odd_even(number: int) -> str:
    if number % 2 == 0:
        return "Even"
    return "Odd"
'''


def test_en_az_on_metrik_uretilir():
    assert len(metrik_tablosu(KOD)) >= 10


def test_cyclomatic_karmasiklik_ve_optimum_test_sayisi():
    sonuc = metrikleri_hesapla(KOD, "odd_even")
    assert sonuc["cyclomatic_complexity"] == 2
    assert sonuc["optimum_test_sayisi"] == 2
    assert sonuc["donus_sayisi"] == 2
