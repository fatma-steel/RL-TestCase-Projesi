import random
import sys

import pygame

from ag import VARSAYILAN_PORT, Baglanti, yerel_ip
from mantik import YON_LISTESI, Labirent, QFare, en_iyi_skor, skor_kaydet

GENISLIK, YUKSEKLIK = 1120, 700
HUCRE = 48
LAB_X, LAB_Y = 40, 110
PANEL_X = 650

RENK = {
    "arka": (24, 22, 38), "panel": (38, 36, 60), "zemin": (238, 230, 210), "duvar": (60, 48, 40),
    "yazi": (240, 238, 250), "soluk": (170, 165, 195), "vurgu": (255, 196, 60), "fare": (150, 150, 160),
    "fare2": (230, 120, 60), "peynir": (255, 205, 50), "iz": (120, 190, 255), "yol": (90, 200, 120),
    "buton": (82, 76, 150), "buton_secili": (255, 196, 60), "cizgi": (110, 104, 150),
}
TUSLAR = {pygame.K_UP: "yukari", pygame.K_w: "yukari", pygame.K_DOWN: "asagi", pygame.K_s: "asagi",
          pygame.K_LEFT: "sol", pygame.K_a: "sol", pygame.K_RIGHT: "sag", pygame.K_d: "sag"}
MOD_ADLARI = {"bilgisayar": "Bilgisayar (RL)", "kullanici": "Kullanıcı", "coklu": "Çoklu Oyuncu (Ağ)"}


def yazi_tipi(boyut, kalin=False):
    return pygame.font.SysFont("segoeui,arial,dejavusans", boyut, bold=kalin)


class Buton:
    def __init__(self, metin, dikdortgen, anahtar):
        self.metin = metin
        self.alan = pygame.Rect(dikdortgen)
        self.anahtar = anahtar

    def ciz(self, ekran, secili=False):
        renk = RENK["buton_secili"] if secili else RENK["buton"]
        if self.alan.collidepoint(pygame.mouse.get_pos()) and not secili:
            renk = tuple(min(255, k + 25) for k in renk)
        pygame.draw.rect(ekran, renk, self.alan, border_radius=8)
        etiket = yazi_tipi(18, True).render(self.metin, True, (30, 25, 20) if secili else RENK["yazi"])
        ekran.blit(etiket, etiket.get_rect(center=self.alan.center))

    def tiklandi(self, olay):
        return olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1 and self.alan.collidepoint(olay.pos)


def fare_ciz(ekran, merkez, renk, boyut=15):
    x, y = merkez
    pygame.draw.circle(ekran, renk, (x - boyut + 4, y - boyut + 5), boyut // 2)
    pygame.draw.circle(ekran, renk, (x + boyut - 4, y - boyut + 5), boyut // 2)
    pygame.draw.circle(ekran, (240, 170, 180), (x - boyut + 4, y - boyut + 5), boyut // 4)
    pygame.draw.circle(ekran, (240, 170, 180), (x + boyut - 4, y - boyut + 5), boyut // 4)
    pygame.draw.circle(ekran, renk, (x, y), boyut)
    pygame.draw.circle(ekran, (20, 20, 20), (x - 5, y - 3), 3)
    pygame.draw.circle(ekran, (20, 20, 20), (x + 5, y - 3), 3)
    pygame.draw.circle(ekran, (230, 110, 130), (x, y + 5), 3)


def peynir_ciz(ekran, merkez):
    x, y = merkez
    ucgen = [(x - 17, y + 12), (x + 17, y + 12), (x + 17, y - 10)]
    pygame.draw.polygon(ekran, RENK["peynir"], ucgen)
    pygame.draw.polygon(ekran, (200, 150, 20), ucgen, 2)
    for dx, dy in ((5, 4), (11, -2), (-4, 8)):
        pygame.draw.circle(ekran, (225, 170, 30), (x + dx, y + dy), 3)


class Uygulama:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Labirent ve Fare")
        self.ekran = pygame.display.set_mode((GENISLIK, YUKSEKLIK))
        self.saat = pygame.time.Clock()
        self.sahne = "menu"
        self.ag = None
        self.ip_metni = ""

    def calistir(self):
        while True:
            olaylar = pygame.event.get()
            for olay in olaylar:
                if olay.type == pygame.QUIT:
                    if self.ag:
                        self.ag.kapat()
                    pygame.quit()
                    sys.exit()
            getattr(self, f"sahne_{self.sahne}")(olaylar)
            pygame.display.flip()
            self.saat.tick(60)

    def yazi(self, metin, konum, boyut=20, renk=None, kalin=False, ortala=False):
        etiket = yazi_tipi(boyut, kalin).render(metin, True, renk or RENK["yazi"])
        alan = etiket.get_rect(center=konum) if ortala else etiket.get_rect(topleft=konum)
        self.ekran.blit(etiket, alan)

    def hucre_merkezi(self, hucre):
        return LAB_X + hucre[0] * HUCRE + HUCRE // 2, LAB_Y + hucre[1] * HUCRE + HUCRE // 2

    def labirent_ciz(self, isi=None, iz=None, yol=None):
        lab = self.labirent
        alan = pygame.Rect(LAB_X, LAB_Y, lab.genislik * HUCRE, lab.yukseklik * HUCRE)
        pygame.draw.rect(self.ekran, RENK["zemin"], alan)
        if isi:
            en_buyuk = max(isi.values()) or 1
            en_kucuk = min(isi.values())
            for hucre, deger in isi.items():
                oran = (deger - en_kucuk) / ((en_buyuk - en_kucuk) or 1)
                renk = (int(238 - 120 * oran), int(230 - 40 * oran), int(210 + 30 * oran))
                pygame.draw.rect(self.ekran, renk, (LAB_X + hucre[0] * HUCRE, LAB_Y + hucre[1] * HUCRE, HUCRE, HUCRE))
        if iz:
            for hucre in iz:
                pygame.draw.circle(self.ekran, RENK["iz"], self.hucre_merkezi(hucre), 5)
        if yol and len(yol) > 1:
            pygame.draw.lines(self.ekran, RENK["yol"], False, [self.hucre_merkezi(h) for h in yol], 6)
        for x in range(lab.genislik):
            for y in range(lab.yukseklik):
                sol_ust = (LAB_X + x * HUCRE, LAB_Y + y * HUCRE)
                if not lab.gecit_var_mi((x, y), "sag"):
                    pygame.draw.line(self.ekran, RENK["duvar"], (sol_ust[0] + HUCRE, sol_ust[1]), (sol_ust[0] + HUCRE, sol_ust[1] + HUCRE), 4)
                if not lab.gecit_var_mi((x, y), "asagi"):
                    pygame.draw.line(self.ekran, RENK["duvar"], (sol_ust[0], sol_ust[1] + HUCRE), (sol_ust[0] + HUCRE, sol_ust[1] + HUCRE), 4)
        pygame.draw.rect(self.ekran, RENK["duvar"], alan, 5)
        peynir_ciz(self.ekran, self.hucre_merkezi(lab.peynir))

    def ust_bilgi(self, mod):
        self.yazi(f"Mod: {MOD_ADLARI[mod]}", (LAB_X, 22), 22, kalin=True)
        kisa = len(self.labirent.en_kisa_yol()) - 1
        self.yazi(f"Labirent no: {self.labirent.tohum}   ·   En kısa yol: {kisa} hamle", (LAB_X, 58), 17, RENK["soluk"])

    def sahne_menu(self, olaylar):
        self.ekran.fill(RENK["arka"])
        self.yazi("LABİRENT VE FARE", (GENISLIK // 2, 110), 52, kalin=True, ortala=True)
        self.yazi("Fareyi peynire ulaştır. Her modda hamle sayısı kaydedilir.", (GENISLIK // 2, 170), 20, RENK["soluk"], ortala=True)
        butonlar = [Buton("Bilgisayar Peyniri Bulsun (RL)", (380, 230, 360, 54), "bilgisayar"),
                    Buton("Peyniri Sen Bul", (380, 298, 360, 54), "kullanici"),
                    Buton("Ağda Yarış Kur", (380, 366, 360, 54), "sunucu"),
                    Buton("Ağdaki Yarışa Katıl", (380, 434, 360, 54), "istemci")]
        for b in butonlar:
            b.ciz(self.ekran)
        self.yazi("En iyi skorlar (hamle)", (GENISLIK // 2, 530), 20, kalin=True, ortala=True)
        for i, mod in enumerate(("bilgisayar", "kullanici", "coklu")):
            skor = en_iyi_skor(mod)
            self.yazi(f"{MOD_ADLARI[mod]}: {skor if skor is not None else '-'}", (GENISLIK // 2, 565 + i * 28), 18, RENK["soluk"], ortala=True)
        for olay in olaylar:
            for b in butonlar:
                if b.tiklandi(olay):
                    if b.anahtar == "bilgisayar":
                        self.rl_kur()
                    elif b.anahtar == "kullanici":
                        self.kullanici_kur()
                    elif b.anahtar == "sunucu":
                        self.ag = Baglanti()
                        self.ag.sunucu_baslat(VARSAYILAN_PORT + 1)
                        self.sahne = "bekle"
                    else:
                        self.ag = None
                        self.sahne = "ip"

    def rl_kur(self, tohum=None):
        self.labirent = Labirent(tohum=tohum)
        self.fare = QFare(self.labirent)
        self.egitiliyor = False
        self.hiz = 1
        self.fare_konum = self.labirent.baslangic
        self.bolum_adim = 0
        self.iz = []
        self.gosterim = None
        self.gosterim_sira = 0
        self.rl_hamle = None
        self.sahne = "rl"

    def _egitim_adimi(self):
        self.fare_konum, bitti = self.fare.adim(self.fare_konum)
        self.bolum_adim += 1
        self.iz.append(self.fare_konum)
        self.iz = self.iz[-30:]
        if bitti or self.bolum_adim >= self.fare.en_fazla_adim:
            self.fare.bolum += 1
            self.fare.bolum_adimlari.append(self.bolum_adim)
            self.fare.epsilon = max(self.fare.epsilon_min, self.fare.epsilon * self.fare.azalma)
            self.fare_konum = self.labirent.baslangic
            self.bolum_adim = 0
            self.iz = []

    def grafik_ciz(self, degerler, alan):
        pygame.draw.rect(self.ekran, RENK["panel"], alan, border_radius=8)
        self.yazi("Bölüm başına adım sayısı", (alan.x + 12, alan.y + 8), 16, RENK["soluk"])
        if len(degerler) < 2:
            return
        son = degerler[-150:]
        en_buyuk = max(son)
        ic = alan.inflate(-30, -50).move(0, 12)
        noktalar = [(ic.x + i * ic.width / (len(son) - 1), ic.bottom - ic.height * d / en_buyuk) for i, d in enumerate(son)]
        pygame.draw.lines(self.ekran, RENK["vurgu"], False, noktalar, 2)
        self.yazi(str(en_buyuk), (alan.x + 6, ic.y - 4), 13, RENK["soluk"])
        self.yazi(f"son: {son[-1]}", (alan.right - 80, alan.y + 8), 15, RENK["yazi"])

    def sahne_rl(self, olaylar):
        self.ekran.fill(RENK["arka"])
        if self.egitiliyor and not self.gosterim:
            if self.hiz == "max":
                hedef = self.fare.bolum + 1
                while self.fare.bolum < hedef:
                    self._egitim_adimi()
            else:
                for _ in range(self.hiz):
                    self._egitim_adimi()
        if self.gosterim:
            self.gosterim_sira += 0.25
            sira = min(int(self.gosterim_sira), len(self.gosterim) - 1)
            self.fare_konum = self.gosterim[sira]
        isi = {h: max(d) for h, d in self.fare.q.items()} if self.fare.q else None
        yol = self.gosterim[: int(self.gosterim_sira) + 1] if self.gosterim else None
        self.labirent_ciz(isi=isi, iz=None if self.gosterim else self.iz, yol=yol)
        fare_ciz(self.ekran, self.hucre_merkezi(self.fare_konum), RENK["fare"])
        self.ust_bilgi("bilgisayar")
        x = PANEL_X
        self.yazi("Q-Learning ile öğrenen fare", (x, 110), 22, kalin=True)
        self.yazi(f"Bölüm: {self.fare.bolum}    Bu bölümdeki adım: {self.bolum_adim}", (x, 148), 18)
        self.yazi(f"Keşif oranı (epsilon): {self.fare.epsilon:.2f}    Öğrenilen durum: {len(self.fare.q)}", (x, 176), 18, RENK["soluk"])
        self.yazi("Ödül: adım -1 · duvara çarpma -5 · peynir +100", (x, 204), 16, RENK["soluk"])
        self.grafik_ciz(self.fare.bolum_adimlari, pygame.Rect(x, 236, 430, 170))
        if self.rl_hamle is not None:
            self.yazi(f"Öğrenilen yol: {self.rl_hamle} hamle", (x, 418), 20, RENK["vurgu"], kalin=True)
        elif self.rl_hamle is None and getattr(self, "rl_mesaj", ""):
            self.yazi(self.rl_mesaj, (x, 418), 18, RENK["vurgu"])
        butonlar = [Buton("Eğitimi Durdur" if self.egitiliyor else "Eğitimi Başlat", (x, 460, 210, 48), "egit"),
                    Buton(f"Hız: {self.hiz}x" if self.hiz != "max" else "Hız: en hızlı", (x + 220, 460, 210, 48), "hiz"),
                    Buton("Öğrenilen Yolu Göster", (x, 518, 210, 48), "goster"),
                    Buton("Yeni Labirent", (x + 220, 518, 210, 48), "yeni"),
                    Buton("Menü", (x, 576, 430, 44), "menu")]
        for b in butonlar:
            b.ciz(self.ekran, secili=(b.anahtar == "egit" and self.egitiliyor))
        self.yazi("Mavi tonu koyulaştıkça hücre fare için daha değerli (Q değeri yüksek) · yeşil çizgi: öğrenilen yol", (LAB_X, 560), 14, RENK["soluk"])
        for olay in olaylar:
            for b in butonlar:
                if not b.tiklandi(olay):
                    continue
                if b.anahtar == "egit":
                    self.egitiliyor = not self.egitiliyor
                    self.gosterim = None
                elif b.anahtar == "hiz":
                    self.hiz = {1: 10, 10: 100, 100: "max", "max": 1}[self.hiz]
                elif b.anahtar == "goster":
                    self.egitiliyor = False
                    yol, ulasti = self.fare.ogrenilen_yol()
                    self.gosterim = yol
                    self.gosterim_sira = 0
                    if ulasti:
                        self.rl_hamle = len(yol) - 1
                        skor_kaydet("bilgisayar", self.rl_hamle, {"bolum": self.fare.bolum, "labirent": self.labirent.tohum})
                    else:
                        self.rl_hamle = None
                        self.rl_mesaj = "Fare henüz yolu öğrenmedi, biraz daha eğitin."
                elif b.anahtar == "yeni":
                    self.rl_kur()
                    return
                elif b.anahtar == "menu":
                    self.sahne = "menu"
                    return

    def kullanici_kur(self, tohum=None):
        self.labirent = Labirent(tohum=tohum)
        self.fare_konum = self.labirent.baslangic
        self.hamle = 0
        self.carpma = 0
        self.iz = [self.fare_konum]
        self.bitti = False
        self.baslangic_zamani = pygame.time.get_ticks()
        self.sahne = "kullanici"

    def sahne_kullanici(self, olaylar):
        self.ekran.fill(RENK["arka"])
        self.labirent_ciz(iz=self.iz)
        fare_ciz(self.ekran, self.hucre_merkezi(self.fare_konum), RENK["fare2"])
        self.ust_bilgi("kullanici")
        x = PANEL_X
        kisa = len(self.labirent.en_kisa_yol()) - 1
        sure = (pygame.time.get_ticks() - self.baslangic_zamani) // 1000 if not self.bitti else self.bitis_suresi
        self.yazi("Peyniri sen bul!", (x, 110), 24, kalin=True)
        self.yazi("Ok tuşları veya W A S D ile hareket et.", (x, 150), 18, RENK["soluk"])
        self.yazi(f"Hamle: {self.hamle}", (x, 200), 30, RENK["vurgu"], kalin=True)
        self.yazi(f"Duvara çarpma: {self.carpma}", (x, 245), 20)
        self.yazi(f"Süre: {sure} sn", (x, 275), 20)
        self.yazi(f"En kısa yol: {kisa} hamle", (x, 305), 20, RENK["soluk"])
        rekor = en_iyi_skor("kullanici")
        self.yazi(f"Rekorun: {rekor if rekor is not None else '-'} hamle", (x, 335), 20, RENK["soluk"])
        butonlar = [Buton("Yeni Labirent", (x, 400, 210, 48), "yeni"), Buton("Menü", (x + 220, 400, 210, 48), "menu")]
        for b in butonlar:
            b.ciz(self.ekran)
        if self.bitti:
            verim = round(100 * kisa / self.hamle) if self.hamle else 0
            self.yazi(f"Peynir bulundu! {self.hamle} hamle · verim %{verim}", (x, 470), 22, RENK["vurgu"], kalin=True)
        for olay in olaylar:
            if olay.type == pygame.KEYDOWN and olay.key in TUSLAR and not self.bitti:
                yeni, gecti = self.labirent.hareket(self.fare_konum, TUSLAR[olay.key])
                if gecti:
                    self.fare_konum = yeni
                    self.hamle += 1
                    self.iz.append(yeni)
                    if yeni == self.labirent.peynir:
                        self.bitti = True
                        self.bitis_suresi = (pygame.time.get_ticks() - self.baslangic_zamani) // 1000
                        skor_kaydet("kullanici", self.hamle, {"carpma": self.carpma, "sure_sn": self.bitis_suresi,
                                                              "labirent": self.labirent.tohum})
                else:
                    self.carpma += 1
            for b in butonlar:
                if b.tiklandi(olay):
                    if b.anahtar == "yeni":
                        self.kullanici_kur()
                    else:
                        self.sahne = "menu"
                    return

    def sahne_bekle(self, olaylar):
        self.ekran.fill(RENK["arka"])
        self.yazi("Rakip fare bekleniyor...", (GENISLIK // 2, 220), 40, kalin=True, ortala=True)
        self.yazi(f"Rakibin bu adrese bağlanmalı:  {yerel_ip()}  (port {VARSAYILAN_PORT + 1})", (GENISLIK // 2, 290), 24, RENK["vurgu"], ortala=True)
        self.yazi("Aynı bilgisayarda denemek için: 127.0.0.1", (GENISLIK // 2, 330), 18, RENK["soluk"], ortala=True)
        geri = Buton("Vazgeç", (460, 420, 200, 50), "geri")
        geri.ciz(self.ekran)
        if self.ag.hata:
            self.yazi("Hata: " + self.ag.hata, (GENISLIK // 2, 380), 18, (240, 100, 100), ortala=True)
        if self.ag.bagli:
            tohum = random.randrange(10 ** 6)
            self.ag.gonder({"tip": "labirent", "tohum": tohum})
            self.coklu_kur(tohum)
        for olay in olaylar:
            if geri.tiklandi(olay):
                self.ag.kapat()
                self.ag = None
                self.sahne = "menu"

    def sahne_ip(self, olaylar):
        self.ekran.fill(RENK["arka"])
        self.yazi("Yarışa Katıl", (GENISLIK // 2, 160), 40, kalin=True, ortala=True)
        self.yazi("Yarışı kuran bilgisayarın IP adresini yazıp Enter'a basın", (GENISLIK // 2, 215), 19, RENK["soluk"], ortala=True)
        kutu = pygame.Rect(410, 260, 300, 52)
        pygame.draw.rect(self.ekran, RENK["panel"], kutu, border_radius=8)
        pygame.draw.rect(self.ekran, RENK["cizgi"], kutu, 2, border_radius=8)
        self.yazi(self.ip_metni or "192.168.1.", kutu.center, 24, RENK["yazi"] if self.ip_metni else RENK["soluk"], ortala=True)
        baglan = Buton("Bağlan", (410, 335, 145, 50), "baglan")
        geri = Buton("Geri", (565, 335, 145, 50), "geri")
        baglan.ciz(self.ekran)
        geri.ciz(self.ekran)
        if self.ag and self.ag.hata:
            self.yazi("Bağlanılamadı: " + self.ag.hata, (GENISLIK // 2, 420), 18, (240, 100, 100), ortala=True)
        elif self.ag:
            self.yazi("Bağlanılıyor...", (GENISLIK // 2, 420), 18, RENK["vurgu"], ortala=True)
            for mesaj in self.ag.al():
                if mesaj["tip"] == "labirent":
                    self.coklu_kur(mesaj["tohum"])
                    return
        for olay in olaylar:
            if olay.type == pygame.KEYDOWN:
                if olay.key == pygame.K_RETURN:
                    self._baglan()
                elif olay.key == pygame.K_BACKSPACE:
                    self.ip_metni = self.ip_metni[:-1]
                elif olay.unicode and (olay.unicode.isdigit() or olay.unicode == ".") and len(self.ip_metni) < 15:
                    self.ip_metni += olay.unicode
            if baglan.tiklandi(olay):
                self._baglan()
            if geri.tiklandi(olay):
                if self.ag:
                    self.ag.kapat()
                self.ag = None
                self.sahne = "menu"

    def _baglan(self):
        if self.ip_metni.strip():
            self.ag = Baglanti()
            self.ag.istemci_baglan(self.ip_metni.strip(), VARSAYILAN_PORT + 1)

    def coklu_kur(self, tohum):
        self.labirent = Labirent(tohum=tohum)
        self.fare_konum = self.labirent.baslangic
        self.rakip_konum = self.labirent.baslangic
        self.hamle = 0
        self.rakip_hamlesi = 0
        self.sonuc = None
        self.sahne = "coklu"

    def _coklu_bitir(self, sonuc):
        if self.sonuc:
            return
        self.sonuc = sonuc
        skor_kaydet("coklu", self.hamle, {"sonuc": sonuc, "rakip_hamle": self.rakip_hamlesi, "labirent": self.labirent.tohum})

    def sahne_coklu(self, olaylar):
        for mesaj in self.ag.al():
            if mesaj["tip"] == "konum":
                self.rakip_konum = tuple(mesaj["konum"])
                self.rakip_hamlesi = mesaj["hamle"]
            elif mesaj["tip"] == "vardi":
                self.rakip_hamlesi = mesaj["hamle"]
                self.rakip_konum = self.labirent.peynir
                self._coklu_bitir("kaybettin")
            elif mesaj["tip"] == "koptu" and not self.sonuc:
                self.sonuc = "koptu"
        self.ekran.fill(RENK["arka"])
        self.labirent_ciz()
        fare_ciz(self.ekran, self.hucre_merkezi(self.rakip_konum), RENK["fare"], 13)
        fare_ciz(self.ekran, self.hucre_merkezi(self.fare_konum), RENK["fare2"])
        self.ust_bilgi("coklu")
        x = PANEL_X
        self.yazi("Peynire ilk ulaşan kazanır!", (x, 110), 24, kalin=True)
        self.yazi("Ok tuşları veya W A S D ile hareket et.", (x, 150), 18, RENK["soluk"])
        fare_ciz(self.ekran, (x + 16, 214), RENK["fare2"], 12)
        self.yazi(f"Sen: {self.hamle} hamle", (x + 40, 200), 24, RENK["vurgu"], kalin=True)
        fare_ciz(self.ekran, (x + 16, 264), RENK["fare"], 12)
        self.yazi(f"Rakip: {self.rakip_hamlesi} hamle", (x + 40, 250), 24, kalin=True)
        if self.sonuc:
            metin = {"kazandin": "KAZANDIN!", "kaybettin": "Rakip önce ulaştı", "koptu": "Bağlantı koptu"}[self.sonuc]
            self.yazi(metin, (x, 320), 30, RENK["vurgu"], kalin=True)
        menu = Buton("Menü", (x, 400, 210, 48), "menu")
        menu.ciz(self.ekran)
        for olay in olaylar:
            if olay.type == pygame.KEYDOWN and olay.key in TUSLAR and not self.sonuc:
                yeni, gecti = self.labirent.hareket(self.fare_konum, TUSLAR[olay.key])
                if gecti:
                    self.fare_konum = yeni
                    self.hamle += 1
                    if yeni == self.labirent.peynir:
                        self.ag.gonder({"tip": "vardi", "hamle": self.hamle})
                        self._coklu_bitir("kazandin")
                    else:
                        self.ag.gonder({"tip": "konum", "konum": list(yeni), "hamle": self.hamle})
            if menu.tiklandi(olay):
                self.ag.kapat()
                self.ag = None
                self.sahne = "menu"
                return


if __name__ == "__main__":
    Uygulama().calistir()
