def notu_harf(puan):
    if puan < 0 or puan > 100:
        raise ValueError("puan 0-100 arasi olmali")
    if puan >= 85:
        return "AA"
    if puan >= 70:
        return "BB"
    if puan >= 50:
        return "CC"
    return "FF"


def indirim(fiyat, uye_mi):
    if uye_mi and fiyat > 100:
        return fiyat * 0.9
    return fiyat
