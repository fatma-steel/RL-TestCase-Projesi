from motor.calistirici import oturum, oturum_baslat

KOD = '''def odd_even(number: int) -> str:
    if number % 2 == 0:
        return "Even"
    return "Odd"
'''


def test_rl_ajani_tum_satirlari_kapsar():
    sonuc = oturum(KOD, adim=60, tohum=0)
    fonksiyon = sonuc["fonksiyonlar"][0]
    assert sonuc["derlendi"] is True
    assert fonksiyon["satir_kapsami"] == 100.0
    assert fonksiyon["test_sayisi"] >= 2
    assert fonksiyon["derlenme_orani"] == 100.0
    assert "def test_odd_even_1" in sonuc["test_dosyasi"]


def test_derlenmeyen_kod_raporlanir():
    sonuc = oturum("def bozuk(:\n    pass\n")
    assert sonuc["derlendi"] is False
    assert sonuc["fonksiyonlar"] == []


def test_ayri_surecte_calisma_ve_mutasyon_skoru():
    sonuc = oturum_baslat(KOD, adim=60)
    mutasyon = sonuc["fonksiyonlar"][0]["mutasyon"]
    assert mutasyon["toplam"] > 0
    assert mutasyon["skor"] >= 80
