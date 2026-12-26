import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

from motor.mutasyon import mutantlari_uret

ORTAM = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
STANDART = set(getattr(sys, "stdlib_module_names", ())) | {"pytest", "unittest", "hypothesis"}


def modul_adi_tahmin(test_kodu, proje_kodu=None):
    try:
        agac = ast.parse(test_kodu)
    except SyntaxError:
        return "proje"
    adaylar = []
    for dugum in ast.walk(agac):
        if isinstance(dugum, ast.ImportFrom) and dugum.module and dugum.level == 0:
            adaylar.append(dugum.module.split(".")[0])
        elif isinstance(dugum, ast.Import):
            adaylar.extend(a.name.split(".")[0] for a in dugum.names)
    adaylar = [a for a in adaylar if a not in STANDART]
    return adaylar[0] if adaylar else "proje"


def test_derlenme_orani(test_kodu):
    try:
        agac = ast.parse(test_kodu)
    except SyntaxError:
        return {"toplam": 0, "derlenen": 0, "oran": 0.0, "dosya_derlendi": False}
    testler = [d for d in ast.walk(agac) if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef)) and d.name.startswith("test")]
    derlenen = 0
    for test in testler:
        try:
            compile(ast.Module(body=[test], type_ignores=[]), "<test>", "exec")
            derlenen += 1
        except (SyntaxError, ValueError, TypeError):
            pass
    oran = round(100 * derlenen / len(testler), 1) if testler else 0.0
    return {"toplam": len(testler), "derlenen": derlenen, "oran": oran, "dosya_derlendi": True}


def _junit_oku(yol):
    if not os.path.exists(yol):
        return {"toplam": 0, "basarisiz": 0, "hata": 0, "atlanan": 0, "sure_sn": 0.0}
    kok = ET.parse(yol).getroot()
    takim = kok if kok.tag == "testsuite" else kok.find("testsuite")
    if takim is None:
        return {"toplam": 0, "basarisiz": 0, "hata": 0, "atlanan": 0, "sure_sn": 0.0}
    return {"toplam": int(takim.get("tests", 0)), "basarisiz": int(takim.get("failures", 0)),
            "hata": int(takim.get("errors", 0)), "atlanan": int(takim.get("skipped", 0)),
            "sure_sn": round(float(takim.get("time", 0)), 3)}


def _klasor_hazirla(proje_kodu, test_kodu, modul_adi, ek_test_kodu):
    klasor = tempfile.mkdtemp(prefix="rlkapsam_")
    with open(os.path.join(klasor, f"{modul_adi}.py"), "w", encoding="utf-8") as dosya:
        dosya.write(proje_kodu)
    testler = []
    if test_kodu and test_kodu.strip():
        with open(os.path.join(klasor, "test_kullanici.py"), "w", encoding="utf-8") as dosya:
            dosya.write(test_kodu)
        testler.append("test_kullanici.py")
    if ek_test_kodu and ek_test_kodu.strip():
        with open(os.path.join(klasor, "test_rl_uretilen.py"), "w", encoding="utf-8") as dosya:
            dosya.write(ek_test_kodu)
        testler.append("test_rl_uretilen.py")
    return klasor, testler


def kapsam_olc(proje_kodu, test_kodu, modul_adi=None, ek_test_kodu=None, zaman_asimi=180):
    modul_adi = modul_adi or modul_adi_tahmin(test_kodu or ek_test_kodu or "", proje_kodu)
    klasor, testler = _klasor_hazirla(proje_kodu, test_kodu, modul_adi, ek_test_kodu)
    if not testler:
        return {"hata": "Test kodu bulunamadi.", "modul_adi": modul_adi}
    junit = os.path.join(klasor, "rapor.xml")
    komut = [sys.executable, "-m", "coverage", "run", "--branch", f"--include={modul_adi}.py", "-m", "pytest", "-q",
             "-p", "no:cacheprovider", f"--junitxml={junit}", *testler]
    baslangic = time.perf_counter()
    try:
        islem = subprocess.run(komut, cwd=klasor, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=zaman_asimi, env=ORTAM)
    except subprocess.TimeoutExpired:
        return {"hata": "Testler zaman asimina ugradi.", "modul_adi": modul_adi}
    toplam_sure = round(time.perf_counter() - baslangic, 3)
    subprocess.run([sys.executable, "-m", "coverage", "json", "-o", "kapsam.json"], cwd=klasor,
                   capture_output=True, text=True, timeout=60, env=ORTAM)
    sonuc = {"modul_adi": modul_adi, "pytest_cikti": islem.stdout[-4000:], "testler": _junit_oku(junit),
             "toplam_sure_sn": toplam_sure, "hata": None}
    rapor_yolu = os.path.join(klasor, "kapsam.json")
    if not os.path.exists(rapor_yolu):
        sonuc["hata"] = "Kapsam raporu olusmadi. Test kodu proje modulunu dogru import ediyor mu?"
        return sonuc
    with open(rapor_yolu, encoding="utf-8") as dosya:
        rapor = json.load(dosya)
    ozet = rapor.get("totals", {})
    sonuc["satir_kapsami"] = round(ozet.get("percent_covered", 0.0), 1)
    sonuc["ifade_sayisi"] = ozet.get("num_statements", 0)
    sonuc["kapsanan_ifade"] = ozet.get("covered_lines", 0)
    sonuc["dal_sayisi"] = ozet.get("num_branches", 0)
    sonuc["kapsanan_dal"] = ozet.get("covered_branches", 0)
    dosya_kaydi = next(iter(rapor.get("files", {}).values()), {})
    sonuc["eksik_satirlar"] = dosya_kaydi.get("missing_lines", [])
    sonuc["calisan_satirlar"] = dosya_kaydi.get("executed_lines", [])
    fonksiyonlar = []
    for ad, kayit in dosya_kaydi.get("functions", {}).items():
        if not ad:
            continue
        fonksiyonlar.append({"Fonksiyon": ad, "Kapsam %": round(kayit["summary"].get("percent_covered", 0), 1),
                             "Ifade": kayit["summary"].get("num_statements", 0),
                             "Eksik": kayit["summary"].get("missing_lines", 0)})
    sonuc["fonksiyonlar"] = fonksiyonlar
    return sonuc


def test_mutasyon_skoru(proje_kodu, test_kodu, modul_adi=None, en_fazla=15, zaman_asimi=30):
    modul_adi = modul_adi or modul_adi_tahmin(test_kodu, proje_kodu)
    try:
        agac = ast.parse(proje_kodu)
    except SyntaxError:
        return {"toplam": 0, "oldurulen": 0, "skor": None}
    mutantlar = []
    for dugum in agac.body:
        if isinstance(dugum, ast.FunctionDef):
            mutantlar.extend(mutantlari_uret(proje_kodu, dugum.name, en_fazla=5))
    mutantlar = mutantlar[:en_fazla]
    klasor, testler = _klasor_hazirla(proje_kodu, test_kodu, modul_adi, None)
    try:
        temel = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *testler],
                               cwd=klasor, capture_output=True, text=True, timeout=zaman_asimi, env=ORTAM)
    except subprocess.TimeoutExpired:
        return {"toplam": 0, "oldurulen": 0, "skor": None, "not": "Orijinal testler zaman asimina ugradi."}
    finally:
        shutil.rmtree(klasor, ignore_errors=True)
    if temel.returncode != 0:
        return {"toplam": 0, "oldurulen": 0, "skor": None,
                "not": "Orijinal kod uzerinde testler basarisiz; mutasyon skoru icin once tum testler gecmeli."}
    oldurulen = 0
    for mutant in mutantlar:
        klasor, testler = _klasor_hazirla(mutant["kaynak"], test_kodu, modul_adi, None)
        try:
            islem = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *testler],
                                   cwd=klasor, capture_output=True, text=True, timeout=zaman_asimi, env=ORTAM)
            if islem.returncode != 0:
                oldurulen += 1
        except subprocess.TimeoutExpired:
            oldurulen += 1
        finally:
            shutil.rmtree(klasor, ignore_errors=True)
    toplam = len(mutantlar)
    return {"toplam": toplam, "oldurulen": oldurulen, "skor": round(100 * oldurulen / toplam, 1) if toplam else None}
