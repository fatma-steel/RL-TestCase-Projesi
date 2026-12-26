from hesap import notu_harf, indirim

def test_aa():
    assert notu_harf(90) == "AA"

def test_ff():
    assert notu_harf(10) == "FF"

def test_indirim():
    assert indirim(200, True) == 180
