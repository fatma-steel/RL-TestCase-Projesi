import json
import os
import random
import time
from collections import deque

YONLER = {"yukari": (0, -1), "asagi": (0, 1), "sol": (-1, 0), "sag": (1, 0)}
YON_LISTESI = list(YONLER)
SKOR_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skorlar.json")


class Labirent:
    def __init__(self, genislik=12, yukseklik=9, tohum=None, ek_gecit_orani=0.12):
        self.genislik = genislik
        self.yukseklik = yukseklik
        self.tohum = tohum if tohum is not None else random.randrange(10 ** 6)
        self.rastgele = random.Random(self.tohum)
        self.acik = set()
        self.baslangic = (0, 0)
        self.peynir = (genislik - 1, yukseklik - 1)
        self._olustur(ek_gecit_orani)

    def _kenar(self, a, b):
        return (a, b) if a <= b else (b, a)

    def icinde_mi(self, hucre):
        x, y = hucre
        return 0 <= x < self.genislik and 0 <= y < self.yukseklik

    def _olustur(self, ek_gecit_orani):
        ziyaret = {self.baslangic}
        yigin = [self.baslangic]
        while yigin:
            x, y = yigin[-1]
            komsular = [(x + dx, y + dy) for dx, dy in YONLER.values()
                        if self.icinde_mi((x + dx, y + dy)) and (x + dx, y + dy) not in ziyaret]
            if komsular:
                sonraki = self.rastgele.choice(komsular)
                self.acik.add(self._kenar((x, y), sonraki))
                ziyaret.add(sonraki)
                yigin.append(sonraki)
            else:
                yigin.pop()
        for x in range(self.genislik):
            for y in range(self.yukseklik):
                for dx, dy in ((1, 0), (0, 1)):
                    komsu = (x + dx, y + dy)
                    if self.icinde_mi(komsu) and self.rastgele.random() < ek_gecit_orani:
                        self.acik.add(self._kenar((x, y), komsu))

    def gecit_var_mi(self, hucre, yon):
        dx, dy = YONLER[yon]
        komsu = (hucre[0] + dx, hucre[1] + dy)
        return self.icinde_mi(komsu) and self._kenar(hucre, komsu) in self.acik

    def hareket(self, hucre, yon):
        if not self.gecit_var_mi(hucre, yon):
            return hucre, False
        dx, dy = YONLER[yon]
        return (hucre[0] + dx, hucre[1] + dy), True

    def en_kisa_yol(self, baslangic=None):
        baslangic = baslangic or self.baslangic
        onceki = {baslangic: None}
        kuyruk = deque([baslangic])
        while kuyruk:
            hucre = kuyruk.popleft()
            if hucre == self.peynir:
                break
            for yon in YON_LISTESI:
                yeni, gecti = self.hareket(hucre, yon)
                if gecti and yeni not in onceki:
                    onceki[yeni] = hucre
                    kuyruk.append(yeni)
        if self.peynir not in onceki:
            return []
        yol = [self.peynir]
        while onceki[yol[-1]] is not None:
            yol.append(onceki[yol[-1]])
        return list(reversed(yol))


class QFare:
    ODUL_ADIM = -1.0
    ODUL_DUVAR = -5.0
    ODUL_PEYNIR = 100.0

    def __init__(self, labirent, alfa=0.5, gama=0.95, epsilon=1.0, epsilon_min=0.05, azalma=0.97, tohum=0):
        self.labirent = labirent
        self.alfa = alfa
        self.gama = gama
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.azalma = azalma
        self.rastgele = random.Random(tohum)
        self.q = {}
        self.bolum = 0
        self.bolum_adimlari = []
        self.en_fazla_adim = labirent.genislik * labirent.yukseklik * 6

    def degerler(self, hucre):
        if hucre not in self.q:
            self.q[hucre] = [0.0] * len(YON_LISTESI)
        return self.q[hucre]

    def yon_sec(self, hucre, kesif=True):
        if kesif and self.rastgele.random() < self.epsilon:
            return self.rastgele.randrange(len(YON_LISTESI))
        satir = self.degerler(hucre)
        en_iyi = max(satir)
        return self.rastgele.choice([i for i, d in enumerate(satir) if d == en_iyi])

    def adim(self, hucre):
        eylem = self.yon_sec(hucre)
        yeni, gecti = self.labirent.hareket(hucre, YON_LISTESI[eylem])
        if yeni == self.labirent.peynir:
            odul = self.ODUL_PEYNIR
        else:
            odul = self.ODUL_ADIM if gecti else self.ODUL_DUVAR
        satir = self.degerler(hucre)
        gelecek = 0.0 if yeni == self.labirent.peynir else max(self.degerler(yeni))
        satir[eylem] += self.alfa * (odul + self.gama * gelecek - satir[eylem])
        return yeni, yeni == self.labirent.peynir

    def bolum_oyna(self, izle=None):
        hucre = self.labirent.baslangic
        adimlar = 0
        while adimlar < self.en_fazla_adim:
            hucre, bitti = self.adim(hucre)
            adimlar += 1
            if izle:
                izle(hucre)
            if bitti:
                break
        self.bolum += 1
        self.bolum_adimlari.append(adimlar)
        self.epsilon = max(self.epsilon_min, self.epsilon * self.azalma)
        return adimlar

    def egit(self, bolum_sayisi):
        for _ in range(bolum_sayisi):
            self.bolum_oyna()
        return self.bolum_adimlari

    def ogrenilen_yol(self):
        hucre = self.labirent.baslangic
        yol = [hucre]
        gorulen = {hucre}
        while hucre != self.labirent.peynir and len(yol) < self.en_fazla_adim:
            eylem = self.yon_sec(hucre, kesif=False)
            hucre, _ = self.labirent.hareket(hucre, YON_LISTESI[eylem])
            if hucre in gorulen and hucre != self.labirent.peynir:
                yol.append(hucre)
                return yol, False
            gorulen.add(hucre)
            yol.append(hucre)
        return yol, hucre == self.labirent.peynir


def skorlari_oku():
    if not os.path.exists(SKOR_DOSYASI):
        return {}
    try:
        with open(SKOR_DOSYASI, encoding="utf-8") as dosya:
            return json.load(dosya)
    except (OSError, ValueError):
        return {}


def skor_kaydet(mod, hamle, ek=None):
    skorlar = skorlari_oku()
    kayit = {"tarih": time.strftime("%d.%m.%Y %H:%M"), "hamle": hamle}
    if ek:
        kayit.update(ek)
    skorlar.setdefault(mod, []).append(kayit)
    with open(SKOR_DOSYASI, "w", encoding="utf-8") as dosya:
        json.dump(skorlar, dosya, ensure_ascii=False, indent=1)
    return kayit


def en_iyi_skor(mod):
    kayitlar = skorlari_oku().get(mod, [])
    return min((k["hamle"] for k in kayitlar), default=None)
