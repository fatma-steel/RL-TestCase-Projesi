import ast
import builtins
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import _thread

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)

from motor.ajan import QAjani, durum_kodla
from motor.girdi import STRATEJILER, GirdiUretici, parametreleri_bul
from motor.mutasyon import mutantlari_uret
from motor.test_uretici import derlenebilir_mi, test_dosyasi_yaz, test_fonksiyonu_yaz

CAGRI_SURESI = 1.5
CIKTI_LIMITI = 20000
EN_FAZLA_VAKA = 15


class ZamanAsimi(BaseException):
    pass


class CiktiSiniri(BaseException):
    pass


class SinirliCikti(io.StringIO):
    def write(self, metin):
        if self.tell() + len(metin) > CIKTI_LIMITI:
            raise CiktiSiniri()
        return super().write(metin)


def _girdi_engelle(*_args, **_kwargs):
    raise EOFError("input() test sirasinda kullanilamaz")


class _Bekci:
    def __init__(self, sure):
        self.sure = sure
        self.kilit = threading.Lock()
        self.aktif = True
        self.zamanlayici = threading.Timer(sure, self._kes)
        self.zamanlayici.daemon = True

    def _kes(self):
        with self.kilit:
            if self.aktif:
                _thread.interrupt_main()

    def baslat(self):
        self.zamanlayici.start()

    def durdur(self):
        with self.kilit:
            self.aktif = False
        self.zamanlayici.cancel()


@contextlib.contextmanager
def _koruma(sure):
    son_an = time.perf_counter() + sure

    def profil(_cerceve, _olay, _arg):
        if time.perf_counter() > son_an:
            sys.setprofile(None)
            raise ZamanAsimi()

    eski_girdi = builtins.input
    builtins.input = _girdi_engelle
    bekci = _Bekci(sure + 0.5)
    bekci.baslat()
    sys.setprofile(profil)
    try:
        yield
    except KeyboardInterrupt:
        raise ZamanAsimi()
    finally:
        sys.setprofile(None)
        bekci.durdur()
        builtins.input = eski_girdi


def _literal_mi(deger):
    try:
        ast.literal_eval(repr(deger))
        return True
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return False


def guvenli_cagir(fonksiyon, argumanlar, sure=CAGRI_SURESI):
    try:
        return _cagir(fonksiyon, argumanlar, sure)
    except KeyboardInterrupt:
        return {"sonuc_tur": "zaman", "deger_repr": None, "deger_tip": None, "deger_literal": False,
                "hata_tipi": None, "cikti": ""}


def _cagir(fonksiyon, argumanlar, sure):
    tampon = SinirliCikti()
    vaka = {"sonuc_tur": "deger", "deger_repr": None, "deger_tip": None, "deger_literal": False,
            "hata_tipi": None, "cikti": ""}
    try:
        with contextlib.redirect_stdout(tampon), contextlib.redirect_stderr(io.StringIO()):
            with _koruma(sure):
                deger = fonksiyon(*argumanlar)
        vaka["deger_tip"] = type(deger).__name__
        vaka["deger_literal"] = _literal_mi(deger)
        vaka["deger_repr"] = repr(deger) if vaka["deger_literal"] else None
    except (ZamanAsimi, KeyboardInterrupt):
        vaka["sonuc_tur"] = "zaman"
    except CiktiSiniri:
        vaka["sonuc_tur"] = "cikti_siniri"
    except RecursionError:
        vaka["sonuc_tur"] = "hata"
        vaka["hata_tipi"] = "RecursionError"
    except Exception as hata:
        vaka["sonuc_tur"] = "hata"
        vaka["hata_tipi"] = type(hata).__name__
    if vaka["sonuc_tur"] in ("deger", "hata"):
        vaka["cikti"] = tampon.getvalue()
    return vaka


def _sonuc_anahtari(vaka):
    return (vaka["sonuc_tur"], vaka["deger_repr"], vaka["deger_tip"], vaka["hata_tipi"], vaka["cikti"])


def _imza(vaka):
    return (vaka["sonuc_tur"], vaka["deger_tip"] or vaka["hata_tipi"], bool(vaka["cikti"]))


def _govde_satirlari(fonksiyon, ifadeler):
    govde = set()
    ilk = fonksiyon.body[0] if fonksiyon.body else None
    dokuman = set()
    if isinstance(ilk, ast.Expr) and isinstance(getattr(ilk, "value", None), ast.Constant) and isinstance(ilk.value.value, str):
        dokuman = set(range(ilk.lineno, ilk.end_lineno + 1))
    for satir in ifadeler:
        if fonksiyon.lineno < satir <= fonksiyon.end_lineno and satir not in dokuman:
            govde.add(satir)
    return govde


def _modulu_yukle(yol, modul_adi):
    tanim = importlib.util.spec_from_file_location(modul_adi, yol)
    modul = importlib.util.module_from_spec(tanim)
    sys.modules[modul_adi] = modul
    with contextlib.redirect_stdout(SinirliCikti()), contextlib.redirect_stderr(io.StringIO()):
        with _koruma(5):
            tanim.loader.exec_module(modul)
    return modul


def _mutasyon_analizi(kaynak, fonksiyon_adi, vakalar):
    mutantlar = mutantlari_uret(kaynak, fonksiyon_adi)
    oldurulen = 0
    detay = []
    for mutant in mutantlar:
        ad_alani = {"__name__": "mutant_modul"}
        try:
            with contextlib.redirect_stdout(SinirliCikti()), contextlib.redirect_stderr(io.StringIO()):
                with _koruma(2):
                    exec(compile(mutant["kaynak"], "<mutant>", "exec"), ad_alani)
            mutant_fonksiyon = ad_alani[fonksiyon_adi]
        except BaseException:
            oldurulen += 1
            detay.append({"tur": mutant["tur"], "satir": mutant["satir"], "durum": "olduruldu"})
            continue
        olduruldu = False
        for vaka in vakalar:
            argumanlar = [ast.literal_eval(a) for a in vaka["argumanlar"]]
            yeni = guvenli_cagir(mutant_fonksiyon, argumanlar)
            if _sonuc_anahtari(yeni) != _sonuc_anahtari(vaka):
                olduruldu = True
                break
        if olduruldu:
            oldurulen += 1
        detay.append({"tur": mutant["tur"], "satir": mutant["satir"], "durum": "olduruldu" if olduruldu else "yasiyor"})
    toplam = len(mutantlar)
    skor = round(100 * oldurulen / toplam, 1) if toplam else None
    return {"toplam": toplam, "oldurulen": oldurulen, "skor": skor, "detay": detay}


def _fonksiyonu_analiz_et(fonksiyon, dugum, kaynak, agac, kapsam, yol, ifadeler, ayar, q_tablo):
    govde = _govde_satirlari(dugum, ifadeler)
    toplam_satir = max(1, len(govde))
    parametreler = parametreleri_bul(dugum)
    uretici = GirdiUretici(agac, ayar["tohum"])
    ajan = QAjani(q_tablo, epsilon=0.9 if ayar["egitim"] else 0.25, tohum=ayar["tohum"])
    kapsanan = set()
    imzalar = set()
    anahtarlar = set()
    supheli = []
    vakalar = []
    egri = []
    istatistik = {s: {"secim": 0, "odul": 0.0} for s in STRATEJILER}
    durgunluk = 0
    denenen = set()
    durum = durum_kodla(0, 0)
    for _ in range(ayar["adim"]):
        eylem = ajan.eylem_sec(durum)
        strateji = STRATEJILER[eylem]
        denenen.add(strateji)
        argumanlar = uretici.argumanlari_uret(parametreler, strateji)
        argumanlar_repr = [repr(a) for a in argumanlar]
        kapsam.start()
        try:
            vaka = guvenli_cagir(fonksiyon, argumanlar)
        finally:
            kapsam.stop()
        calisan = set(kapsam.get_data().lines(yol) or []) & govde
        yeni_satirlar = calisan - kapsanan
        imza = _imza(vaka)
        yeni_imza = imza not in imzalar and vaka["sonuc_tur"] in ("deger", "hata")
        anahtar = _sonuc_anahtari(vaka)
        yeni_sonuc = anahtar not in anahtarlar and vaka["sonuc_tur"] in ("deger", "hata")
        odul = len(yeni_satirlar) + (0.5 if yeni_imza else 0.0) + (0.1 if yeni_sonuc else 0.0) - 0.05
        if vaka["sonuc_tur"] in ("zaman", "cikti_siniri"):
            odul -= 0.5
            if len(supheli) < 3 and argumanlar_repr not in [x["argumanlar"] for x in supheli]:
                supheli.append({"argumanlar": argumanlar_repr, "neden": vaka["sonuc_tur"]})
        if (yeni_satirlar or yeni_imza or yeni_sonuc) and vaka["sonuc_tur"] in ("deger", "hata") and len(vakalar) < EN_FAZLA_VAKA:
            vaka["argumanlar"] = argumanlar_repr
            vaka["strateji"] = strateji
            vakalar.append(vaka)
        imzalar.add(imza)
        anahtarlar.add(anahtar)
        kapsanan |= yeni_satirlar
        durgunluk = 0 if yeni_satirlar else durgunluk + 1
        yeni_durum = durum_kodla(len(kapsanan) / toplam_satir, durgunluk)
        ajan.guncelle(durum, eylem, odul, yeni_durum)
        istatistik[strateji]["secim"] += 1
        istatistik[strateji]["odul"] = round(istatistik[strateji]["odul"] + odul, 2)
        durum = yeni_durum
        ajan.epsilon_azalt()
        egri.append(round(100 * len(kapsanan) / toplam_satir, 1))
        if len(kapsanan) == len(govde) and durgunluk >= 8 and len(denenen) == len(STRATEJILER):
            break
    testler = []
    derlenen = 0
    for sira, vaka in enumerate(vakalar, 1):
        test_kaynagi = test_fonksiyonu_yaz(dugum.name, sira, vaka)
        if derlenebilir_mi(test_kaynagi, vaka):
            derlenen += 1
            testler.append(test_kaynagi)
    calisabilir = [v for v in vakalar if all(_literal_mi_metin(a) for a in v["argumanlar"])]
    baslangic = time.perf_counter()
    for vaka in calisabilir:
        guvenli_cagir(fonksiyon, [ast.literal_eval(a) for a in vaka["argumanlar"]])
    sure_ms = round((time.perf_counter() - baslangic) * 1000, 3)
    mutasyon = _mutasyon_analizi(kaynak, dugum.name, calisabilir) if ayar["mutasyon"] else None
    return {
        "ad": dugum.name,
        "satir": dugum.lineno,
        "parametreler": parametreler,
        "govde_satirlari": sorted(govde),
        "kapsanan_satirlar": sorted(kapsanan),
        "satir_kapsami": round(100 * len(kapsanan) / len(govde), 1) if govde else 100.0,
        "test_sayisi": len(testler),
        "uretilen_vaka": len(vakalar),
        "testler": testler,
        "vakalar": vakalar,
        "derlenme_orani": round(100 * derlenen / len(vakalar), 1) if vakalar else None,
        "calisma_suresi_ms": sure_ms,
        "mutasyon": mutasyon,
        "egri": egri,
        "strateji_istatistik": istatistik,
        "supheli_girdiler": supheli,
    }


def _literal_mi_metin(metin):
    try:
        ast.literal_eval(metin)
        return True
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return False


def _dal_kapsami(kapsam, yol, sonuclar):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as gecici:
        rapor_yolu = gecici.name
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            kapsam.json_report(outfile=rapor_yolu)
        with open(rapor_yolu, encoding="utf-8") as dosya:
            rapor = json.load(dosya)
    except Exception:
        return
    finally:
        with contextlib.suppress(OSError):
            os.remove(rapor_yolu)
    dosyalar = rapor.get("files", {})
    kayit = next(iter(dosyalar.values()), None)
    if not kayit or "executed_branches" not in kayit:
        return
    calisan = kayit.get("executed_branches", [])
    eksik = kayit.get("missing_branches", [])
    for sonuc in sonuclar:
        govde = set(sonuc["govde_satirlari"])
        c = [d for d in calisan if d[0] in govde]
        e = [d for d in eksik if d[0] in govde]
        toplam = len(c) + len(e)
        sonuc["dal_sayisi"] = toplam
        sonuc["dal_kapsami"] = round(100 * len(c) / toplam, 1) if toplam else None


def oturum(kaynak, fonksiyonlar=None, adim=100, tohum=0, q_tablo=None, egitim=True, mutasyon=True,
           modul_adi="hedef_kod"):
    import coverage

    cikti = {"derlendi": True, "ice_aktarildi": True, "hata": None, "fonksiyonlar": [], "q_tablo": q_tablo or {},
             "test_dosyasi": ""}
    try:
        agac = ast.parse(kaynak)
        compile(kaynak, "<kaynak>", "exec")
    except (SyntaxError, ValueError) as hata:
        cikti["derlendi"] = False
        cikti["hata"] = f"{type(hata).__name__}: {hata}"
        return cikti
    dugumler = [d for d in agac.body if isinstance(d, ast.FunctionDef)]
    if fonksiyonlar:
        dugumler = [d for d in dugumler if d.name in fonksiyonlar]
    if not dugumler:
        cikti["hata"] = "Kodda test edilecek fonksiyon bulunamadi."
        return cikti
    klasor = tempfile.mkdtemp(prefix="rltest_")
    yol = os.path.join(klasor, f"{modul_adi}.py")
    with open(yol, "w", encoding="utf-8") as dosya:
        dosya.write(kaynak)
    try:
        modul = _modulu_yukle(yol, modul_adi)
    except BaseException as hata:
        cikti["ice_aktarildi"] = False
        cikti["hata"] = f"{type(hata).__name__}: {hata}"
        return cikti
    kapsam = coverage.Coverage(branch=True, data_file=None, include=[yol])
    kapsam.set_option("run:disable_warnings", ["no-data-collected", "module-not-measured"])
    kapsam.start()
    kapsam.stop()
    ifadeler = kapsam.analysis2(yol)[1]
    ayar = {"adim": adim, "tohum": tohum, "egitim": egitim, "mutasyon": mutasyon}
    q = cikti["q_tablo"]
    for dugum in dugumler:
        fonksiyon = getattr(modul, dugum.name, None)
        if not callable(fonksiyon):
            continue
        cikti["fonksiyonlar"].append(
            _fonksiyonu_analiz_et(fonksiyon, dugum, kaynak, agac, kapsam, yol, ifadeler, ayar, q))
    _dal_kapsami(kapsam, yol, cikti["fonksiyonlar"])
    shutil.rmtree(klasor, ignore_errors=True)
    cikti["q_tablo"] = q
    cift = [(f["ad"], t) for f in cikti["fonksiyonlar"] for t in f["testler"]]
    if cift:
        cikti["test_dosyasi"] = test_dosyasi_yaz(modul_adi, cift)
    return cikti


def oturum_baslat(kaynak, zaman_asimi=120, **ayarlar):
    with tempfile.TemporaryDirectory(prefix="rlgiris_") as klasor:
        giris_yolu = os.path.join(klasor, "giris.json")
        cikis_yolu = os.path.join(klasor, "cikis.json")
        with open(giris_yolu, "w", encoding="utf-8") as dosya:
            json.dump({"kaynak": kaynak, "ayarlar": ayarlar, "cikis": cikis_yolu}, dosya)
        ortam = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        try:
            islem = subprocess.run([sys.executable, "-m", "motor.calistirici", giris_yolu], cwd=PROJE_KOKU,
                                   capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   timeout=zaman_asimi, env=ortam)
        except subprocess.TimeoutExpired:
            return {"derlendi": True, "ice_aktarildi": True, "hata": "Zaman asimi: analiz cok uzun surdu.",
                    "fonksiyonlar": [], "q_tablo": ayarlar.get("q_tablo") or {}, "test_dosyasi": "",
                    "zaman_asimi": True}
        if not os.path.exists(cikis_yolu):
            return {"derlendi": True, "ice_aktarildi": False,
                    "hata": "Analiz sureci beklenmedik sekilde kapandi: " + (islem.stderr or "")[-500:],
                    "fonksiyonlar": [], "q_tablo": ayarlar.get("q_tablo") or {}, "test_dosyasi": ""}
        with open(cikis_yolu, encoding="utf-8") as dosya:
            return json.load(dosya)


def _ana():
    with open(sys.argv[1], encoding="utf-8") as dosya:
        giris = json.load(dosya)
    sonuc = oturum(giris["kaynak"], **giris["ayarlar"])
    with open(giris["cikis"], "w", encoding="utf-8") as dosya:
        json.dump(sonuc, dosya, ensure_ascii=False)


if __name__ == "__main__":
    _ana()
