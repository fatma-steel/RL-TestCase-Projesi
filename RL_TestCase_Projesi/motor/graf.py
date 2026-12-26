import ast

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

BASIT = (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Expr, ast.Pass, ast.Import, ast.ImportFrom,
         ast.Global, ast.Nonlocal, ast.Delete, ast.Assert)


def _kisalt(metin, uzunluk=38):
    metin = " ".join(metin.split())
    return metin if len(metin) <= uzunluk else metin[: uzunluk - 3] + "..."


class AkisGrafi:
    def __init__(self):
        self.graf = nx.DiGraph()
        self.sayac = 0
        self.donguler = []

    def dugum_ekle(self, etiket, satirlar, tur):
        self.sayac += 1
        self.graf.add_node(self.sayac, etiket=etiket, satirlar=list(satirlar), tur=tur)
        return self.sayac

    def kenar_ekle(self, kaynaklar, hedef, geri=False):
        for kaynak, etiket in kaynaklar:
            self.graf.add_edge(kaynak, hedef, etiket=etiket, geri=geri)

    def _basit(self, ifade, onceki):
        metin = _kisalt(ast.unparse(ifade).splitlines()[0])
        satirlar = range(ifade.lineno, (ifade.end_lineno or ifade.lineno) + 1)
        if len(onceki) == 1 and onceki[0][1] == "":
            kaynak = onceki[0][0]
            veri = self.graf.nodes[kaynak]
            if veri["tur"] == "blok" and self.graf.in_degree(kaynak) <= 1 and len(veri["etiket"].split("\n")) < 6:
                veri["etiket"] += "\n" + metin
                veri["satirlar"].extend(satirlar)
                return onceki
        dugum = self.dugum_ekle(metin, satirlar, "blok")
        self.kenar_ekle(onceki, dugum)
        return [(dugum, "")]

    def blok(self, ifadeler, onceki):
        for ifade in ifadeler:
            if not onceki:
                break
            onceki = self.ifade(ifade, onceki)
        return onceki

    def ifade(self, ifade, onceki):
        if isinstance(ifade, BASIT):
            return self._basit(ifade, onceki)
        if isinstance(ifade, ast.If):
            dugum = self.dugum_ekle("if " + _kisalt(ast.unparse(ifade.test), 34), [ifade.lineno], "karar")
            self.kenar_ekle(onceki, dugum)
            cikislar = self.blok(ifade.body, [(dugum, "Evet")])
            if ifade.orelse:
                cikislar += self.blok(ifade.orelse, [(dugum, "Hayir")])
            else:
                cikislar.append((dugum, "Hayir"))
            return cikislar
        if isinstance(ifade, (ast.For, ast.While, ast.AsyncFor)):
            if isinstance(ifade, ast.While):
                etiket = "while " + _kisalt(ast.unparse(ifade.test), 32)
            else:
                etiket = f"for {_kisalt(ast.unparse(ifade.target), 12)} in {_kisalt(ast.unparse(ifade.iter), 20)}"
            dugum = self.dugum_ekle(etiket, [ifade.lineno], "dongu")
            self.kenar_ekle(onceki, dugum)
            self.donguler.append({"bas": dugum, "kirilan": []})
            govde = self.blok(ifade.body, [(dugum, "Tekrar")])
            self.kenar_ekle(govde, dugum, geri=True)
            bilgi = self.donguler.pop()
            cikislar = [(dugum, "Bitti")]
            if ifade.orelse:
                cikislar = self.blok(ifade.orelse, cikislar)
            return cikislar + bilgi["kirilan"]
        if isinstance(ifade, ast.Return):
            metin = "return " + _kisalt(ast.unparse(ifade.value), 30) if ifade.value else "return"
            dugum = self.dugum_ekle(metin, [ifade.lineno], "donus")
            self.kenar_ekle(onceki, dugum)
            self.graf.add_edge(dugum, "cikis", etiket="", geri=False)
            return []
        if isinstance(ifade, ast.Raise):
            dugum = self.dugum_ekle(_kisalt(ast.unparse(ifade)), [ifade.lineno], "hata")
            self.kenar_ekle(onceki, dugum)
            self.graf.add_edge(dugum, "cikis", etiket="hata", geri=False)
            return []
        if isinstance(ifade, ast.Break):
            dugum = self.dugum_ekle("break", [ifade.lineno], "blok")
            self.kenar_ekle(onceki, dugum)
            if self.donguler:
                self.donguler[-1]["kirilan"].append((dugum, ""))
            return []
        if isinstance(ifade, ast.Continue):
            dugum = self.dugum_ekle("continue", [ifade.lineno], "blok")
            self.kenar_ekle(onceki, dugum)
            if self.donguler:
                self.graf.add_edge(dugum, self.donguler[-1]["bas"], etiket="", geri=True)
            return []
        if isinstance(ifade, ast.Try):
            dugum = self.dugum_ekle("try", [ifade.lineno], "karar")
            self.kenar_ekle(onceki, dugum)
            cikislar = self.blok(ifade.body, [(dugum, "")])
            for yakalayici in ifade.handlers:
                ad = ast.unparse(yakalayici.type) if yakalayici.type else ""
                h = self.dugum_ekle(_kisalt(f"except {ad}"), [yakalayici.lineno], "hata")
                self.graf.add_edge(dugum, h, etiket="hata", geri=False)
                cikislar += self.blok(yakalayici.body, [(h, "")])
            if ifade.orelse:
                cikislar = self.blok(ifade.orelse, cikislar)
            if ifade.finalbody:
                cikislar = self.blok(ifade.finalbody, cikislar)
            return cikislar
        if isinstance(ifade, (ast.With, ast.AsyncWith)):
            dugum = self.dugum_ekle(_kisalt("with " + ", ".join(ast.unparse(o) for o in ifade.items)), [ifade.lineno], "blok")
            self.kenar_ekle(onceki, dugum)
            return self.blok(ifade.body, [(dugum, "")])
        if isinstance(ifade, ast.Match):
            dugum = self.dugum_ekle("match " + _kisalt(ast.unparse(ifade.subject), 30), [ifade.lineno], "karar")
            self.kenar_ekle(onceki, dugum)
            cikislar = []
            for durum in ifade.cases:
                cikislar += self.blok(durum.body, [(dugum, _kisalt(ast.unparse(durum.pattern), 14))])
            return cikislar
        if isinstance(ifade, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            dugum = self.dugum_ekle(f"tanim: {ifade.name}", [ifade.lineno], "blok")
            self.kenar_ekle(onceki, dugum)
            return [(dugum, "")]
        return self._basit(ifade, onceki)


def akis_grafi_olustur(kaynak, fonksiyon_adi):
    agac = ast.parse(kaynak)
    fonksiyon = next((d for d in agac.body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and d.name == fonksiyon_adi), None)
    if fonksiyon is None:
        raise ValueError(f"{fonksiyon_adi} fonksiyonu bulunamadi")
    govde = fonksiyon.body
    if govde and isinstance(govde[0], ast.Expr) and isinstance(govde[0].value, ast.Constant) and isinstance(govde[0].value.value, str):
        govde = govde[1:]
    ag = AkisGrafi()
    ag.graf.add_node("giris", etiket=f"BASLA\n{fonksiyon_adi}()", satirlar=[], tur="uc")
    ag.graf.add_node("cikis", etiket="BITIS", satirlar=[], tur="uc")
    cikislar = ag.blok(govde, [("giris", "")])
    ag.kenar_ekle(cikislar, "cikis")
    return ag.graf


def _katmanlar(graf):
    katman = {"giris": 0}
    kuyruk = ["giris"]
    while kuyruk:
        dugum = kuyruk.pop(0)
        for _, hedef, veri in graf.out_edges(dugum, data=True):
            if veri.get("geri") or hedef == "cikis":
                continue
            if hedef not in katman or katman[hedef] < katman[dugum] + 1:
                if katman.get(hedef, -1) < katman[dugum] + 1 and katman[dugum] + 1 < 60:
                    katman[hedef] = katman[dugum] + 1
                    kuyruk.append(hedef)
    for dugum in graf.nodes:
        katman.setdefault(dugum, 1)
    katman["cikis"] = max(v for k, v in katman.items() if k != "cikis") + 1
    return katman


RENKLER = {"karar": "#4A4020", "dongu": "#1F3550", "donus": "#1F4025", "hata": "#552222", "blok": "#2D2D33", "uc": "#33334D"}
ZEMIN = "#0E1117"


def _siralama(graf, katman):
    gruplar = {}
    for dugum, seviye in katman.items():
        gruplar.setdefault(seviye, []).append(dugum)
    sira = {}
    for seviye in sorted(gruplar):
        dugumler = gruplar[seviye]

        def anahtar(d):
            if d == "giris":
                return (-1, 0)
            if d == "cikis":
                return (10 ** 9, 0)
            onceki = [sira[k] for k, _, v in graf.in_edges(d, data=True) if k in sira and not v.get("geri") and k != d]
            ortalama = sum(onceki) / len(onceki) if onceki else 0
            return (ortalama, d)

        dugumler.sort(key=anahtar)
        for i, d in enumerate(dugumler):
            sira[d] = i - (len(dugumler) - 1) / 2
        if len(dugumler) > 1:
            hedefler = [anahtar(d)[0] for d in dugumler]
            kaydirma = sum(hedefler) / len(hedefler) - sum(sira[d] for d in dugumler) / len(dugumler)
            if all(isinstance(h, (int, float)) for h in hedefler) and abs(kaydirma) < 3:
                for d in dugumler:
                    sira[d] += kaydirma
        elif dugumler and dugumler[0] not in ("giris", "cikis"):
            sira[dugumler[0]] = anahtar(dugumler[0])[0]
    return gruplar, sira


def grafi_ciz(graf, kapsanan_satirlar=None):
    katman = _katmanlar(graf)
    gruplar, sira = _siralama(graf, katman)
    konum = {d: (sira[d] * 1.25, -katman[d]) for d in graf.nodes}
    xler = [x for x, _ in konum.values()]
    sol, sag = min(xler), max(xler)
    yukseklik = len(gruplar)
    genislik = sag - sol + 1
    sekil, eksen = plt.subplots(figsize=(max(7, 3.0 * (genislik + 1.4)), max(4, 1.2 * yukseklik)))
    sekil.patch.set_facecolor(ZEMIN)
    eksen.set_facecolor(ZEMIN)
    kapsanan = set(kapsanan_satirlar or [])
    for kaynak, hedef, veri in graf.edges(data=True):
        x1, y1 = konum[kaynak]
        x2, y2 = konum[hedef]
        geri = veri.get("geri")
        bitise = hedef == "cikis"
        if geri:
            yon = -1 if x1 >= x2 else 1
            stil = f"arc3,rad={0.55 * yon}"
            renk, cizgi, kalinlik = "#569CD6", "--", 1.1
        elif bitise:
            stil, renk, cizgi, kalinlik = "arc3,rad=0.0", "#5A5A5A", ":", 1.0
        else:
            stil, renk, cizgi, kalinlik = "arc3,rad=0.0", "#9A9A9A", "-", 1.2
        eksen.annotate("", xy=(x2, y2 + 0.17), xytext=(x1, y1 - 0.17), zorder=1,
                       arrowprops=dict(arrowstyle="-|>", color=renk, lw=kalinlik, linestyle=cizgi,
                                       connectionstyle=stil, shrinkA=2, shrinkB=2))
        if veri.get("etiket") and not geri:
            ex = x1 + (x2 - x1) * 0.28
            ey = (y1 - 0.17) + ((y2 + 0.17) - (y1 - 0.17)) * 0.28
            eksen.text(ex, ey, veri["etiket"], fontsize=8.5, color="#9CDCFE", ha="center", va="center", zorder=2,
                       bbox=dict(boxstyle="round,pad=0.12", fc=ZEMIN, ec="none", alpha=0.95))
    for dugum, veri in graf.nodes(data=True):
        x, y = konum[dugum]
        renk = RENKLER.get(veri["tur"], "#FFFFFF")
        kenar = "#6A6A6A"
        if kapsanan_satirlar is not None and veri["satirlar"]:
            kenar = "#4EC9B0" if set(veri["satirlar"]) & kapsanan else "#F14C4C"
        eksen.text(x, y, veri["etiket"], ha="center", va="center", fontsize=9, family="monospace", zorder=3, color="#E6E6E6",
                   bbox=dict(boxstyle="round,pad=0.35", fc=renk, ec=kenar, lw=2 if kapsanan_satirlar is not None else 1))
    eksen.set_xlim(sol - 1.3, sag + 1.3)
    eksen.set_ylim(-yukseklik - 0.2, 0.8)
    eksen.axis("off")
    sekil.tight_layout()
    return sekil
