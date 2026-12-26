import random

BOYUT = 10
GEMILER = [("Ucak Gemisi", 5), ("Zirhli", 4), ("Kruvazor", 3), ("Denizalti", 3), ("Muhrip", 2)]
RADAR_HAKKI = 3
TORPIDO_HAKKI = 2
RADAR_ALANI = 4
TORPIDO_ALANI = 3

BOS, GEMI, ISKA, ISABET = 0, 1, 2, 3


def alan_hucreleri(satir, sutun, genislik):
    bas_s = max(0, min(satir, BOYUT - genislik))
    bas_c = max(0, min(sutun, BOYUT - genislik))
    return [(s, c) for s in range(bas_s, bas_s + genislik) for c in range(bas_c, bas_c + genislik)]


def merkezli_alan(satir, sutun, genislik):
    yari = genislik // 2
    return alan_hucreleri(satir - yari, sutun - yari, genislik)


class Tahta:
    def __init__(self, tohum=None):
        self.rastgele = random.Random(tohum)
        self.izgara = [[BOS] * BOYUT for _ in range(BOYUT)]
        self.gemiler = []

    def yerlesebilir_mi(self, hucreler):
        for s, c in hucreler:
            if not (0 <= s < BOYUT and 0 <= c < BOYUT):
                return False
            for ds in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    ns, nc = s + ds, c + dc
                    if 0 <= ns < BOYUT and 0 <= nc < BOYUT and self.izgara[ns][nc] == GEMI:
                        return False
        return True

    def gemi_ekle(self, ad, hucreler):
        if not self.yerlesebilir_mi(hucreler):
            return False
        for s, c in hucreler:
            self.izgara[s][c] = GEMI
        self.gemiler.append({"ad": ad, "hucreler": list(hucreler), "vurulan": set()})
        return True

    def rastgele_diz(self):
        while True:
            self.izgara = [[BOS] * BOYUT for _ in range(BOYUT)]
            self.gemiler = []
            basarili = True
            for ad, uzunluk in GEMILER:
                for _ in range(300):
                    yatay = self.rastgele.random() < 0.5
                    s = self.rastgele.randrange(BOYUT)
                    c = self.rastgele.randrange(BOYUT)
                    hucreler = [(s, c + i) if yatay else (s + i, c) for i in range(uzunluk)]
                    if self.gemi_ekle(ad, hucreler):
                        break
                else:
                    basarili = False
                    break
            if basarili:
                return

    def gemi_bul(self, satir, sutun):
        for gemi in self.gemiler:
            if (satir, sutun) in gemi["hucreler"]:
                return gemi
        return None

    def ates_et(self, satir, sutun):
        durum = self.izgara[satir][sutun]
        if durum in (ISKA, ISABET):
            return {"hucre": (satir, sutun), "sonuc": "tekrar", "batan": None}
        if durum == BOS:
            self.izgara[satir][sutun] = ISKA
            return {"hucre": (satir, sutun), "sonuc": "iska", "batan": None}
        self.izgara[satir][sutun] = ISABET
        gemi = self.gemi_bul(satir, sutun)
        gemi["vurulan"].add((satir, sutun))
        if len(gemi["vurulan"]) == len(gemi["hucreler"]):
            return {"hucre": (satir, sutun), "sonuc": "batti", "batan": {"ad": gemi["ad"], "hucreler": gemi["hucreler"]}}
        return {"hucre": (satir, sutun), "sonuc": "isabet", "batan": None}

    def torpido(self, satir, sutun):
        return [self.ates_et(s, c) for s, c in merkezli_alan(satir, sutun, TORPIDO_ALANI)
                if self.izgara[s][c] not in (ISKA, ISABET)]

    def radar(self, satir, sutun):
        return [{"hucre": (s, c), "gemi": self.izgara[s][c] in (GEMI, ISABET)}
                for s, c in merkezli_alan(satir, sutun, RADAR_ALANI)]

    def hepsi_batti_mi(self):
        return all(len(g["vurulan"]) == len(g["hucreler"]) for g in self.gemiler)

    def kalan_gemi(self):
        return sum(1 for g in self.gemiler if len(g["vurulan"]) < len(g["hucreler"]))


class Haklar:
    def __init__(self):
        self.radar = RADAR_HAKKI
        self.torpido = TORPIDO_HAKKI

    def kullan(self, tur):
        if tur == "radar" and self.radar > 0:
            self.radar -= 1
            return True
        if tur == "torpido" and self.torpido > 0:
            self.torpido -= 1
            return True
        return tur == "ates"


class RakipGorunumu:
    def __init__(self):
        self.izgara = [[BOS] * BOYUT for _ in range(BOYUT)]
        self.radar_isaretleri = {}

    def sonuc_isle(self, sonuc):
        s, c = sonuc["hucre"]
        if sonuc["sonuc"] == "iska":
            self.izgara[s][c] = ISKA
        elif sonuc["sonuc"] in ("isabet", "batti"):
            self.izgara[s][c] = ISABET
        if sonuc.get("batan"):
            for bs, bc in sonuc["batan"]["hucreler"]:
                for ds in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        ns, nc = bs + ds, bc + dc
                        if 0 <= ns < BOYUT and 0 <= nc < BOYUT and self.izgara[ns][nc] == BOS:
                            self.izgara[ns][nc] = ISKA

    def radar_isle(self, sonuclar):
        for kayit in sonuclar:
            self.radar_isaretleri[tuple(kayit["hucre"])] = kayit["gemi"]


class YapayZeka:
    def __init__(self, tohum=None):
        self.rastgele = random.Random(tohum)
        self.gorunum = RakipGorunumu()
        self.haklar = Haklar()
        self.hedefler = []
        self.batmamis_isabetler = []

    def _bilinmeyen(self, s, c):
        return 0 <= s < BOYUT and 0 <= c < BOYUT and self.gorunum.izgara[s][c] == BOS

    def _komsu_hedefler(self):
        adaylar = []
        isabetler = self.batmamis_isabetler
        if len(isabetler) >= 2:
            satirlar = {s for s, _ in isabetler}
            sutunlar = {c for _, c in isabetler}
            if len(satirlar) == 1:
                s = next(iter(satirlar))
                adaylar = [(s, min(sutunlar) - 1), (s, max(sutunlar) + 1)]
            elif len(sutunlar) == 1:
                c = next(iter(sutunlar))
                adaylar = [(min(satirlar) - 1, c), (max(satirlar) + 1, c)]
        if not adaylar:
            for s, c in isabetler:
                adaylar += [(s - 1, c), (s + 1, c), (s, c - 1), (s, c + 1)]
        return [h for h in adaylar if self._bilinmeyen(*h)]

    def _yogunluk(self):
        puan = [[0] * BOYUT for _ in range(BOYUT)]
        for _, uzunluk in GEMILER:
            for s in range(BOYUT):
                for c in range(BOYUT):
                    for yatay in (True, False):
                        hucreler = [(s, c + i) if yatay else (s + i, c) for i in range(uzunluk)]
                        if all(self._bilinmeyen(hs, hc) for hs, hc in hucreler):
                            for hs, hc in hucreler:
                                puan[hs][hc] += 1
        for (s, c), gemi_var in self.gorunum.radar_isaretleri.items():
            if self._bilinmeyen(s, c):
                puan[s][c] = puan[s][c] * 6 + 50 if gemi_var else 0
        return puan

    def hamle_sec(self):
        hedefler = self._komsu_hedefler()
        if hedefler:
            if self.haklar.torpido > 0 and len(self.batmamis_isabetler) == 1 and self.rastgele.random() < 0.5:
                s, c = self.batmamis_isabetler[0]
                return "torpido", (s, c)
            return "ates", self.rastgele.choice(hedefler)
        puan = self._yogunluk()
        if self.haklar.radar > 0 and self.rastgele.random() < 0.35:
            en_iyi, merkez = -1, (0, 0)
            for s in range(0, BOYUT - RADAR_ALANI + 1):
                for c in range(0, BOYUT - RADAR_ALANI + 1):
                    toplam = sum(puan[hs][hc] for hs, hc in alan_hucreleri(s, c, RADAR_ALANI)
                                 if (hs, hc) not in self.gorunum.radar_isaretleri)
                    if toplam > en_iyi:
                        en_iyi, merkez = toplam, (s, c)
            return "radar", (merkez[0] + RADAR_ALANI // 2, merkez[1] + RADAR_ALANI // 2)
        en_yuksek = max(max(satir) for satir in puan)
        adaylar = [(s, c) for s in range(BOYUT) for c in range(BOYUT) if puan[s][c] == en_yuksek and self._bilinmeyen(s, c)]
        if not adaylar:
            adaylar = [(s, c) for s in range(BOYUT) for c in range(BOYUT) if self._bilinmeyen(s, c)]
        return "ates", self.rastgele.choice(adaylar)

    def sonuclari_isle(self, sonuclar):
        for sonuc in sonuclar:
            self.gorunum.sonuc_isle(sonuc)
            if sonuc["sonuc"] == "isabet":
                self.batmamis_isabetler.append(tuple(sonuc["hucre"]))
            elif sonuc["sonuc"] == "batti":
                batan = {tuple(h) for h in sonuc["batan"]["hucreler"]}
                self.batmamis_isabetler = [h for h in self.batmamis_isabetler if h not in batan]
