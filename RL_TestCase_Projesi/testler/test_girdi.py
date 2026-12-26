import ast

from motor.girdi import GirdiUretici, parametreleri_bul, tip_ayikla


def test_tip_ayikla_temel_tipler():
    assert tip_ayikla("int") == "int"
    assert tip_ayikla("float") == "float"
    assert tip_ayikla("int | float") == "float"
    assert tip_ayikla("str") == "str"
    assert tip_ayikla("list[int]") == "liste_int"
    assert tip_ayikla("list[int | str | float]") == "liste_karisik"
    assert tip_ayikla(None) == "bilinmiyor"


def test_degisken_parametre_sifir_bos_stratejisinde_bos_kalir():
    agac = ast.parse("def sums(*values: int | float) -> float:\n    return sum(values)\n")
    parametreler = parametreleri_bul(agac.body[0])
    uretici = GirdiUretici(agac, tohum=1)
    assert parametreler[0]["degisken"] is True
    assert uretici.argumanlari_uret(parametreler, "sifir_bos") == []


def test_sabit_sinir_stratejisi_koddaki_sabitlerin_yakinini_uretir():
    agac = ast.parse("def f(age: int) -> bool:\n    return age > 65\n")
    uretici = GirdiUretici(agac, tohum=3)
    degerler = {uretici.deger_uret("int", "sabit_sinir") for _ in range(30)}
    assert degerler <= {64, 65, 66}
