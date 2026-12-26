import ast
import random
import string

STRATEJILER = [
    "sifir_bos",
    "kucuk_pozitif",
    "negatif",
    "sabit_sinir",
    "buyuk",
    "rastgele",
    "yanlis_tip",
    "ozel_deger",
]

BUYUK_SINIR = 5000
LISTE_SINIR = 6


def tip_ayikla(ek):
    if ek is None:
        return "bilinmiyor"
    metin = ek.replace(" ", "").lower()
    if metin.startswith(("list", "tuple", "set", "sequence", "iterable")):
        if "str" in metin and "int" not in metin and "float" not in metin:
            return "liste_str"
        if "int" in metin and "str" not in metin and "float" not in metin:
            return "liste_int"
        return "liste_karisik"
    if metin.startswith("dict"):
        return "sozluk"
    if "float" in metin:
        return "float"
    if "int" in metin:
        return "int"
    if "str" in metin:
        return "str"
    if "bool" in metin:
        return "bool"
    return "bilinmiyor"


def sabitleri_topla(agac):
    sayilar = set()
    metinler = set()
    for dugum in ast.walk(agac):
        if isinstance(dugum, ast.Constant):
            if isinstance(dugum.value, bool):
                continue
            if isinstance(dugum.value, (int, float)) and abs(dugum.value) <= BUYUK_SINIR:
                sayilar.add(dugum.value)
            elif isinstance(dugum.value, str) and 0 < len(dugum.value) <= 20 and "\n" not in dugum.value:
                metinler.add(dugum.value)
    return sorted(sayilar), sorted(metinler)


def parametreleri_bul(fonksiyon):
    parametreler = []
    for arguman in fonksiyon.args.args:
        if arguman.arg in ("self", "cls"):
            continue
        ek = ast.unparse(arguman.annotation) if arguman.annotation else None
        parametreler.append({"ad": arguman.arg, "tip": tip_ayikla(ek), "degisken": False})
    if fonksiyon.args.vararg is not None:
        ek = fonksiyon.args.vararg.annotation
        metin = ast.unparse(ek) if ek else None
        parametreler.append({"ad": fonksiyon.args.vararg.arg, "tip": tip_ayikla(metin), "degisken": True})
    return parametreler


class GirdiUretici:
    def __init__(self, agac, tohum=0):
        self.rastgele = random.Random(tohum)
        self.sayilar, self.metinler = sabitleri_topla(agac)

    def _int(self, strateji):
        r = self.rastgele
        if strateji == "sifir_bos":
            return 0
        if strateji == "kucuk_pozitif":
            return r.randint(1, 12)
        if strateji == "negatif":
            return r.choice([-1, -2, -7, -r.randint(1, 100)])
        if strateji == "sabit_sinir":
            if self.sayilar:
                taban = int(r.choice(self.sayilar))
                return taban + r.choice([-1, 0, 1])
            return r.choice([-1, 0, 1, 2])
        if strateji == "buyuk":
            return r.choice([100, 999, 1000, 1001, BUYUK_SINIR])
        if strateji == "yanlis_tip":
            return r.choice([None, "abc", 3.5, [1, 2]])
        if strateji == "ozel_deger":
            return r.choice([1, 2, 10, 13, 28, 153, 2000, 1900])
        return r.randint(-50, 200)

    def _float(self, strateji):
        r = self.rastgele
        if strateji == "sifir_bos":
            return 0.0
        if strateji == "kucuk_pozitif":
            return round(r.uniform(0.1, 10), 2)
        if strateji == "negatif":
            return round(-r.uniform(0.1, 100), 2)
        if strateji == "sabit_sinir":
            if self.sayilar:
                taban = float(r.choice(self.sayilar))
                return round(taban + r.choice([-0.5, -0.01, 0.0, 0.01, 0.5]), 2)
            return r.choice([-0.5, 0.0, 0.5, 1.0])
        if strateji == "buyuk":
            return r.choice([1000.0, 99999.9, float(BUYUK_SINIR)])
        if strateji == "yanlis_tip":
            return r.choice([None, "abc", [1.0]])
        if strateji == "ozel_deger":
            return r.choice([0.5, 1.0, 1.5, 49.99, 50.0, 100.0])
        return round(r.uniform(-50, 200), 2)

    def _str(self, strateji):
        r = self.rastgele
        if strateji == "sifir_bos":
            return ""
        if strateji == "kucuk_pozitif":
            return "".join(r.choice(string.ascii_lowercase) for _ in range(r.randint(1, 6)))
        if strateji == "negatif":
            return r.choice(["-1", "-abc", " ", "  bosluk  "])
        if strateji == "sabit_sinir":
            if self.metinler:
                return r.choice(self.metinler)
            return r.choice(["a", "A", "0"])
        if strateji == "buyuk":
            return "".join(r.choice(string.ascii_letters + string.digits + " ") for _ in range(60))
        if strateji == "yanlis_tip":
            return r.choice([None, 12, 3.5, ["a"]])
        if strateji == "ozel_deger":
            return r.choice(["kayak", "Ab1 2c", "test@mail.com", "MCMXCIV", "abcabcbb", "çğıöşü", "!@#$%", "12345", "XIV", "Hello World"])
        harfler = string.ascii_letters + string.digits + " .,@-"
        return "".join(r.choice(harfler) for _ in range(r.randint(1, 15)))

    def _liste(self, strateji, alt_tip):
        r = self.rastgele
        if strateji == "sifir_bos":
            return []
        if strateji == "yanlis_tip":
            return r.choice([None, "abc", 5])
        uzunluk = {"kucuk_pozitif": r.randint(1, 3), "buyuk": LISTE_SINIR}.get(strateji, r.randint(2, 5))
        if strateji == "ozel_deger":
            return r.choice([[1, 1, 2, 2], [3, 2, 1], [1, 8, 6, 2, 5, 4, 8, 3, 7], [2, 3, 6, 7]])
        sonuc = []
        for _ in range(uzunluk):
            tip = alt_tip if alt_tip != "karisik" else r.choice(["int", "str", "float"])
            if tip == "str":
                sonuc.append(self._str("kucuk_pozitif"))
            elif tip == "float":
                sonuc.append(self._float("kucuk_pozitif" if strateji != "negatif" else "negatif"))
            else:
                sonuc.append(self._int("kucuk_pozitif" if strateji != "negatif" else "negatif"))
        return sonuc

    def deger_uret(self, tip, strateji):
        if tip == "int":
            return self._int(strateji)
        if tip == "float":
            return self._float(strateji)
        if tip == "str":
            return self._str(strateji)
        if tip == "bool":
            return strateji not in ("sifir_bos", "negatif")
        if tip.startswith("liste"):
            return self._liste(strateji, tip.split("_")[1])
        if tip == "sozluk":
            return {} if strateji == "sifir_bos" else {"a": self._int(strateji)}
        return self.rastgele.choice([self._int, self._str, self._float])(strateji)

    def argumanlari_uret(self, parametreler, strateji):
        argumanlar = []
        for parametre in parametreler:
            if parametre["degisken"]:
                adet = 0 if strateji == "sifir_bos" else self.rastgele.randint(1, 4)
                argumanlar.extend(self.deger_uret(parametre["tip"], strateji) for _ in range(adet))
            else:
                argumanlar.append(self.deger_uret(parametre["tip"], strateji))
        return argumanlar
