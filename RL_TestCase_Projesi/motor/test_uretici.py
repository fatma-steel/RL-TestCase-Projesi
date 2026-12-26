import ast
import builtins

CIKTI_SINIRI = 400


def _yerlesik_hata(ad):
    nesne = getattr(builtins, ad, None)
    return isinstance(nesne, type) and issubclass(nesne, BaseException)


def _deger_dogrulamasi(vaka):
    if vaka["deger_literal"]:
        if vaka["deger_tip"] == "float":
            return [f"    assert sonuc == pytest.approx({vaka['deger_repr']})"]
        return [f"    assert sonuc == {vaka['deger_repr']}"]
    return [f"    assert type(sonuc).__name__ == {vaka['deger_tip']!r}"]


def _cikti_dogrulamasi(vaka):
    cikti = vaka["cikti"]
    if not cikti:
        return []
    if len(cikti) <= CIKTI_SINIRI:
        return [f"    assert capsys.readouterr().out == {cikti!r}"]
    return [f"    assert capsys.readouterr().out.startswith({cikti[:200]!r})"]


def test_fonksiyonu_yaz(fonksiyon_adi, sira, vaka):
    cagri = f"{fonksiyon_adi}({', '.join(vaka['argumanlar'])})"
    satirlar = [f"def test_{fonksiyon_adi}_{sira}(capsys):"]
    if vaka["sonuc_tur"] == "hata":
        hata = vaka["hata_tipi"] if _yerlesik_hata(vaka["hata_tipi"]) else "Exception"
        satirlar.append(f"    with pytest.raises({hata}):")
        satirlar.append(f"        {cagri}")
    else:
        satirlar.append(f"    sonuc = {cagri}")
        satirlar.extend(_deger_dogrulamasi(vaka))
        satirlar.extend(_cikti_dogrulamasi(vaka))
    return "\n".join(satirlar)


def derlenebilir_mi(test_kaynagi, vaka):
    try:
        compile(test_kaynagi, "<test>", "exec")
        for arguman in vaka["argumanlar"]:
            ast.literal_eval(arguman)
        return True
    except (SyntaxError, ValueError, TypeError, MemoryError, RecursionError):
        return False


def test_dosyasi_yaz(modul_adi, fonksiyon_testleri):
    adlar = sorted({ad for ad, _ in fonksiyon_testleri})
    bas = ["import pytest", f"from {modul_adi} import {', '.join(adlar)}", "", ""]
    govde = "\n\n\n".join(kaynak for _, kaynak in fonksiyon_testleri)
    return "\n".join(bas) + govde + "\n"
