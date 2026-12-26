import sys

import pygame

from ag import VARSAYILAN_PORT, Baglanti, yerel_ip
from mantik import (BOYUT, GEMI, ISABET, ISKA, RADAR_ALANI, TORPIDO_ALANI, Haklar, RakipGorunumu, Tahta, YapayZeka,
                    merkezli_alan)

GENISLIK, YUKSEKLIK = 1120, 700
HUCRE = 38
SOL_TAHTA = (70, 120)
SAG_TAHTA = (650, 120)

RENK = {
    "arka": (14, 30, 54), "panel": (24, 46, 78), "deniz": (36, 92, 140), "cizgi": (70, 130, 180),
    "gemi": (120, 128, 140), "isabet": (220, 70, 60), "iska": (200, 215, 230), "yazi": (235, 240, 248),
    "soluk": (150, 170, 195), "vurgu": (255, 200, 60), "radar_var": (255, 170, 40), "radar_yok": (70, 160, 110),
    "buton": (52, 98, 160), "buton_secili": (240, 170, 40), "buton_pasif": (60, 70, 90), "batik": (110, 30, 30),
}


def yazi_tipi(boyut, kalin=False):
    return pygame.font.SysFont("segoeui,arial,dejavusans", boyut, bold=kalin)


class Buton:
    def __init__(self, metin, dikdortgen, anahtar):
        self.metin = metin
        self.alan = pygame.Rect(dikdortgen)
        self.anahtar = anahtar

    def ciz(self, ekran, secili=False, pasif=False):
        renk = RENK["buton_pasif"] if pasif else (RENK["buton_secili"] if secili else RENK["buton"])
        if not pasif and self.alan.collidepoint(pygame.mouse.get_pos()) and not secili:
            renk = tuple(min(255, k + 25) for k in renk)
        pygame.draw.rect(ekran, renk, self.alan, border_radius=8)
        etiket = yazi_tipi(19, True).render(self.metin, True, (20, 20, 30) if secili else RENK["yazi"])
        ekran.blit(etiket, etiket.get_rect(center=self.alan.center))

    def tiklandi(self, olay):
        return olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1 and self.alan.collidepoint(olay.pos)


class Uygulama:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Amiral Battı")
        self.ekran = pygame.display.set_mode((GENISLIK, YUKSEKLIK))
        self.saat = pygame.time.Clock()
        self.sahne = "menu"
        self.ip_metni = ""
        self.ag = None
        self.mesaj = ""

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

    def baslik(self, metin, y=60, boyut=44):
        etiket = yazi_tipi(boyut, True).render(metin, True, RENK["yazi"])
        self.ekran.blit(etiket, etiket.get_rect(center=(GENISLIK // 2, y)))

    def satir(self, metin, y, renk=None, boyut=20):
        etiket = yazi_tipi(boyut).render(metin, True, renk or RENK["soluk"])
        self.ekran.blit(etiket, etiket.get_rect(center=(GENISLIK // 2, y)))

    def sahne_menu(self, olaylar):
        self.ekran.fill(RENK["arka"])
        self.baslik("AMİRAL BATTI", 130, 56)
        self.satir("3 Radar (4x4 alan tarar) · 2 Torpido (3x3 alana vurur)", 190)
        butonlar = [Buton("Bilgisayara Karşı", (410, 260, 300, 56), "bilgisayar"),
                    Buton("Ağda Oyun Kur", (410, 335, 300, 56), "sunucu"),
                    Buton("Ağdaki Oyuna Katıl", (410, 410, 300, 56), "istemci")]
        for buton in butonlar:
            buton.ciz(self.ekran)
        if self.mesaj:
            self.satir(self.mesaj, 500, RENK["isabet"])
        for olay in olaylar:
            for buton in butonlar:
                if buton.tiklandi(olay):
                    self.mesaj = ""
                    if buton.anahtar == "bilgisayar":
                        self.oyun_kur("bilgisayar")
                    elif buton.anahtar == "sunucu":
                        self.ag = Baglanti()
                        self.ag.sunucu_baslat()
                        self.sahne = "bekle"
                    else:
                        self.sahne = "ip"

    def sahne_bekle(self, olaylar):
        self.ekran.fill(RENK["arka"])
        self.baslik("Rakip bekleniyor...", 220)
        self.satir(f"Rakibin bu adrese bağlanmalı:  {yerel_ip()}  (port {VARSAYILAN_PORT})", 290, RENK["vurgu"], 24)
        self.satir("İki bilgisayar aynı ağda olmalı. Aynı bilgisayarda denemek için: 127.0.0.1", 330)
        geri = Buton("Vazgeç", (460, 420, 200, 50), "geri")
        geri.ciz(self.ekran)
        if self.ag.hata:
            self.satir("Bağlantı hatası: " + self.ag.hata, 380, RENK["isabet"])
        if self.ag.bagli:
            self.oyun_kur("sunucu")
        for olay in olaylar:
            if geri.tiklandi(olay):
                self.ag.kapat()
                self.ag = None
                self.sahne = "menu"

    def sahne_ip(self, olaylar):
        self.ekran.fill(RENK["arka"])
        self.baslik("Oyuna Katıl", 160)
        self.satir("Oyunu kuran bilgisayarın IP adresini yazıp Enter'a basın", 220)
        kutu = pygame.Rect(410, 270, 300, 52)
        pygame.draw.rect(self.ekran, RENK["panel"], kutu, border_radius=8)
        pygame.draw.rect(self.ekran, RENK["cizgi"], kutu, 2, border_radius=8)
        etiket = yazi_tipi(26).render(self.ip_metni or "192.168.1.", True, RENK["yazi"] if self.ip_metni else RENK["soluk"])
        self.ekran.blit(etiket, etiket.get_rect(center=kutu.center))
        baglan = Buton("Bağlan", (410, 345, 145, 50), "baglan")
        geri = Buton("Geri", (565, 345, 145, 50), "geri")
        baglan.ciz(self.ekran)
        geri.ciz(self.ekran)
        if self.ag and self.ag.hata:
            self.satir("Bağlanılamadı: " + self.ag.hata, 430, RENK["isabet"])
        elif self.ag:
            self.satir("Bağlanılıyor...", 430, RENK["vurgu"])
        if self.ag and self.ag.bagli:
            self.oyun_kur("istemci")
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
                self.ag = None
                self.sahne = "menu"

    def _baglan(self):
        if self.ip_metni.strip():
            self.ag = Baglanti()
            self.ag.istemci_baglan(self.ip_metni.strip())

    def oyun_kur(self, mod):
        self.mod = mod
        self.tahtam = Tahta()
        self.tahtam.rastgele_diz()
        self.rakip = RakipGorunumu()
        self.haklar = Haklar()
        self.secili_eylem = "ates"
        self.hamle_sayisi = 0
        self.rakip_hamle = 0
        self.gunluk = []
        self.bitti = None
        self.hazirim = False
        self.rakip_hazir = mod == "bilgisayar"
        self.sira_bende = mod in ("bilgisayar", "sunucu")
        self.yz = YapayZeka() if mod == "bilgisayar" else None
        self.yz_tahta = None
        self.yz_zamani = 0
        if self.yz:
            self.yz_tahta = Tahta()
            self.yz_tahta.rastgele_diz()
        self.sahne = "oyun"
        self.gunluk_ekle("Gemilerini 'Rastgele Diz' ile değiştirebilir, hazır olunca 'Başla'ya basabilirsin.")

    def gunluk_ekle(self, metin):
        self.gunluk.append(metin)
        self.gunluk = self.gunluk[-5:]

    def tahta_ciz(self, konum, izgara, gizli, baslik, radar=None, onizleme=None):
        x0, y0 = konum
        etiket = yazi_tipi(22, True).render(baslik, True, RENK["yazi"])
        self.ekran.blit(etiket, (x0, y0 - 62))
        harfler = "ABCDEFGHIJ"
        for i in range(BOYUT):
            n = yazi_tipi(15).render(str(i + 1), True, RENK["soluk"])
            self.ekran.blit(n, n.get_rect(center=(x0 + i * HUCRE + HUCRE // 2, y0 - 14)))
            h = yazi_tipi(15).render(harfler[i], True, RENK["soluk"])
            self.ekran.blit(h, h.get_rect(center=(x0 - 16, y0 + i * HUCRE + HUCRE // 2)))
        for s in range(BOYUT):
            for c in range(BOYUT):
                alan = pygame.Rect(x0 + c * HUCRE, y0 + s * HUCRE, HUCRE, HUCRE)
                durum = izgara[s][c]
                renk = RENK["deniz"]
                if durum == GEMI and not gizli:
                    renk = RENK["gemi"]
                pygame.draw.rect(self.ekran, renk, alan)
                if radar and (s, c) in radar and durum not in (ISKA, ISABET):
                    pygame.draw.rect(self.ekran, RENK["radar_var"] if radar[(s, c)] else RENK["radar_yok"], alan.inflate(-8, -8), 3)
                if durum == ISABET:
                    pygame.draw.rect(self.ekran, RENK["gemi"] if not gizli else RENK["batik"], alan)
                    pygame.draw.line(self.ekran, RENK["isabet"], alan.topleft + pygame.Vector2(7, 7), alan.bottomright - pygame.Vector2(7, 7), 4)
                    pygame.draw.line(self.ekran, RENK["isabet"], (alan.right - 7, alan.top + 7), (alan.left + 7, alan.bottom - 7), 4)
                elif durum == ISKA:
                    pygame.draw.circle(self.ekran, RENK["iska"], alan.center, 5)
                pygame.draw.rect(self.ekran, RENK["cizgi"], alan, 1)
        if onizleme:
            for s, c in onizleme:
                alan = pygame.Rect(x0 + c * HUCRE, y0 + s * HUCRE, HUCRE, HUCRE)
                yuzey = pygame.Surface((HUCRE, HUCRE), pygame.SRCALPHA)
                yuzey.fill((255, 220, 80, 90))
                self.ekran.blit(yuzey, alan)

    def hucre_bul(self, konum, nokta):
        x0, y0 = konum
        c = (nokta[0] - x0) // HUCRE
        s = (nokta[1] - y0) // HUCRE
        if 0 <= s < BOYUT and 0 <= c < BOYUT:
            return int(s), int(c)
        return None

    def ozet_metni(self, eylem, sonuclar, kim):
        if eylem == "radar":
            bulunan = sum(1 for k in sonuclar if k["gemi"])
            fiil = "radar kullandın" if kim == "Sen" else "radar kullandı"
            return f"{kim} {fiil}: taranan alanda {bulunan} gemi karesi var."
        isabet = sum(1 for k in sonuclar if k["sonuc"] in ("isabet", "batti"))
        batan = [k["batan"]["ad"] for k in sonuclar if k.get("batan")]
        if kim == "Sen":
            fiil = "torpido attın" if eylem == "torpido" else "ateş ettin"
        else:
            fiil = "torpido attı" if eylem == "torpido" else "ateş etti"
        metin = f"{kim} {fiil}: {isabet} isabet"
        if batan:
            metin += " · BATTI: " + ", ".join(batan)
        return metin

    def benim_eylemim(self, eylem, hucre):
        if not self.haklar.kullan(eylem):
            self.gunluk_ekle("Bu hakkın kalmadı.")
            return
        s, c = hucre
        self.hamle_sayisi += 1
        if self.mod == "bilgisayar":
            if eylem == "radar":
                sonuclar = self.yz_tahta.radar(s, c)
                self.rakip.radar_isle(sonuclar)
            elif eylem == "torpido":
                sonuclar = self.yz_tahta.torpido(s, c)
                for k in sonuclar:
                    self.rakip.sonuc_isle(k)
            else:
                sonuclar = [self.yz_tahta.ates_et(s, c)]
                self.rakip.sonuc_isle(sonuclar[0])
            self.gunluk_ekle(self.ozet_metni(eylem, sonuclar, "Sen"))
            if self.yz_tahta.hepsi_batti_mi():
                self.bitti = "kazandin"
                return
            self.sira_bende = False
            self.yz_zamani = pygame.time.get_ticks() + 800
        else:
            self.ag.gonder({"tip": eylem, "hucre": [s, c]})
            self.sira_bende = False
        if eylem != "ates":
            self.secili_eylem = "ates"

    def yz_oyna(self):
        eylem, (s, c) = self.yz.hamle_sec()
        if not self.yz.haklar.kullan(eylem):
            eylem = "ates"
        self.rakip_hamle += 1
        if eylem == "radar":
            sonuclar = self.tahtam.radar(s, c)
            self.yz.gorunum.radar_isle(sonuclar)
        elif eylem == "torpido":
            sonuclar = self.tahtam.torpido(s, c)
            self.yz.sonuclari_isle(sonuclar)
        else:
            sonuclar = [self.tahtam.ates_et(s, c)]
            self.yz.sonuclari_isle(sonuclar)
        self.gunluk_ekle(self.ozet_metni(eylem, sonuclar, "Bilgisayar"))
        if self.tahtam.hepsi_batti_mi():
            self.bitti = "kaybettin"
        self.sira_bende = True

    def ag_mesajlari(self):
        for mesaj in self.ag.al():
            tip = mesaj["tip"]
            if tip == "koptu":
                if not self.bitti:
                    self.bitti = "koptu"
            elif tip == "hazir":
                self.rakip_hazir = True
                self.gunluk_ekle("Rakip hazır.")
            elif tip in ("ates", "torpido", "radar"):
                s, c = mesaj["hucre"]
                self.rakip_hamle += 1
                if tip == "radar":
                    sonuclar = self.tahtam.radar(s, c)
                    self.ag.gonder({"tip": "radar_sonuc", "sonuclar": sonuclar})
                else:
                    sonuclar = self.tahtam.torpido(s, c) if tip == "torpido" else [self.tahtam.ates_et(s, c)]
                    bitti = self.tahtam.hepsi_batti_mi()
                    self.ag.gonder({"tip": "sonuc", "eylem": tip, "sonuclar": sonuclar, "bitti": bitti})
                    if bitti:
                        self.bitti = "kaybettin"
                self.gunluk_ekle(self.ozet_metni(tip, sonuclar, "Rakip"))
                self.sira_bende = True
            elif tip == "radar_sonuc":
                self.rakip.radar_isle(mesaj["sonuclar"])
                self.gunluk_ekle(self.ozet_metni("radar", mesaj["sonuclar"], "Sen"))
            elif tip == "sonuc":
                for k in mesaj["sonuclar"]:
                    self.rakip.sonuc_isle(k)
                self.gunluk_ekle(self.ozet_metni(mesaj["eylem"], mesaj["sonuclar"], "Sen"))
                if mesaj["bitti"]:
                    self.bitti = "kazandin"

    def sahne_oyun(self, olaylar):
        self.ekran.fill(RENK["arka"])
        oyun_basladi = self.hazirim and self.rakip_hazir
        if self.mod != "bilgisayar":
            self.ag_mesajlari()
        if self.mod == "bilgisayar" and oyun_basladi and not self.sira_bende and not self.bitti:
            if pygame.time.get_ticks() >= self.yz_zamani:
                self.yz_oyna()
        fare = pygame.mouse.get_pos()
        hedef = self.hucre_bul(SAG_TAHTA, fare)
        onizleme = None
        if hedef and oyun_basladi and self.sira_bende and not self.bitti:
            if self.secili_eylem == "radar":
                onizleme = merkezli_alan(*hedef, RADAR_ALANI)
            elif self.secili_eylem == "torpido":
                onizleme = merkezli_alan(*hedef, TORPIDO_ALANI)
            else:
                onizleme = [hedef]
        self.tahta_ciz(SOL_TAHTA, self.tahtam.izgara, False, f"Senin Denizin · kalan gemi {self.tahtam.kalan_gemi()}")
        rakip_kalan = self.yz_tahta.kalan_gemi() if self.yz_tahta else None
        rakip_baslik = "Rakip Deniz" + (f" · kalan gemi {rakip_kalan}" if rakip_kalan is not None else "")
        self.tahta_ciz(SAG_TAHTA, self.rakip.izgara, True, rakip_baslik, self.rakip.radar_isaretleri, onizleme)
        mod_adi = {"bilgisayar": "Bilgisayara karşı", "sunucu": "Ağ oyunu (kurucu)", "istemci": "Ağ oyunu (katılan)"}[self.mod]
        ust = yazi_tipi(18).render(f"{mod_adi}   ·   Hamlelerin: {self.hamle_sayisi}   ·   Rakip hamleleri: {self.rakip_hamle}", True, RENK["soluk"])
        self.ekran.blit(ust, (70, 18))
        butonlar = []
        if not self.hazirim:
            butonlar = [Buton("Rastgele Diz", (70, 530, 180, 46), "diz"), Buton("Başla", (265, 530, 180, 46), "basla")]
            for b in butonlar:
                b.ciz(self.ekran)
        else:
            butonlar = [Buton("Ateş", (650, 530, 120, 46), "ates"),
                        Buton(f"Radar ({self.haklar.radar})", (780, 530, 140, 46), "radar"),
                        Buton(f"Torpido ({self.haklar.torpido})", (930, 530, 150, 46), "torpido")]
            for b in butonlar:
                pasif = (b.anahtar == "radar" and self.haklar.radar == 0) or (b.anahtar == "torpido" and self.haklar.torpido == 0)
                b.ciz(self.ekran, secili=self.secili_eylem == b.anahtar, pasif=pasif)
        if self.bitti:
            durum = {"kazandin": "KAZANDIN!", "kaybettin": "Kaybettin", "koptu": "Bağlantı koptu"}[self.bitti]
        elif not oyun_basladi:
            durum = "Rakibin hazırlanması bekleniyor..." if self.hazirim else "Gemilerini yerleştir"
        else:
            durum = "Sıra sende: rakip denizde bir kare seç" if self.sira_bende else "Rakibin hamlesi bekleniyor..."
        etiket = yazi_tipi(22, True).render(durum, True, RENK["vurgu"])
        self.ekran.blit(etiket, (70, 590))
        for i, metin in enumerate(self.gunluk[-3:]):
            g = yazi_tipi(16).render(metin, True, RENK["soluk"])
            self.ekran.blit(g, (70, 622 + i * 22))
        if self.hazirim:
            aciklama = yazi_tipi(15).render("Radar: turuncu çerçeve = gemi var, yeşil = boş   ·   X = isabet, nokta = ıska", True, RENK["soluk"])
            self.ekran.blit(aciklama, (650, 590))
        menu = Buton("Menü", (990, 12, 100, 38), "menu")
        menu.ciz(self.ekran)
        if self.bitti:
            perde = pygame.Surface((GENISLIK, YUKSEKLIK), pygame.SRCALPHA)
            perde.fill((0, 0, 0, 150))
            self.ekran.blit(perde, (0, 0))
            self.baslik(durum, 300, 60)
            self.satir(f"Toplam hamle: {self.hamle_sayisi}", 360, RENK["yazi"], 24)
            tekrar = Buton("Menüye Dön", (460, 410, 200, 52), "menu")
            tekrar.ciz(self.ekran)
            butonlar = [tekrar]
        for olay in olaylar:
            if menu.tiklandi(olay) or (self.bitti and butonlar and butonlar[0].tiklandi(olay)):
                if self.ag:
                    self.ag.kapat()
                    self.ag = None
                self.sahne = "menu"
                return
            if self.bitti:
                continue
            for b in butonlar:
                if not b.tiklandi(olay):
                    continue
                if b.anahtar == "diz":
                    self.tahtam.rastgele_diz()
                elif b.anahtar == "basla":
                    self.hazirim = True
                    if self.ag:
                        self.ag.gonder({"tip": "hazir"})
                    self.gunluk_ekle("Oyun başladı." if self.rakip_hazir else "Hazırsın, rakip bekleniyor.")
                elif b.anahtar in ("ates", "radar", "torpido"):
                    if (b.anahtar == "radar" and self.haklar.radar == 0) or (b.anahtar == "torpido" and self.haklar.torpido == 0):
                        self.gunluk_ekle("Bu hakkın kalmadı.")
                    else:
                        self.secili_eylem = b.anahtar
            if olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1 and oyun_basladi and self.sira_bende:
                hucre = self.hucre_bul(SAG_TAHTA, olay.pos)
                if hucre:
                    s, c = hucre
                    if self.secili_eylem == "ates" and self.rakip.izgara[s][c] in (ISKA, ISABET):
                        self.gunluk_ekle("Bu kareye zaten ateş ettin.")
                    else:
                        self.benim_eylemim(self.secili_eylem, hucre)


if __name__ == "__main__":
    Uygulama().calistir()
