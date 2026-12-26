from motor.mutasyon import mutantlari_uret


def test_aritmetik_ve_karsilastirma_mutantlari_uretilir():
    kod = "def f(a, b):\n    if a < b:\n        return a + b\n    return a - b\n"
    mutantlar = mutantlari_uret(kod, "f")
    turler = {m["tur"] for m in mutantlar}
    assert {"aritmetik", "karsilastirma", "donus"} <= turler
    assert any("a - b\n    return a - b" in m["kaynak"] for m in mutantlar)


def test_olmayan_fonksiyon_icin_mutant_uretilmez():
    assert mutantlari_uret("def f():\n    return 1\n", "g") == []
