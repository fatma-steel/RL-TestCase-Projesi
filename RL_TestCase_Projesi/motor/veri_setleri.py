import ast
import gzip
import json
import os
import urllib.parse
import urllib.request

import openpyxl

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI_KLASORU = os.path.join(PROJE_KOKU, "data")
ONBELLEK = os.path.join(VERI_KLASORU, "onbellek")

VERI_SETLERI = {
    "67_Python_Code_Small_DataSet": {"tur": "yerel"},
    "HumanEval": {"tur": "yerel"},
    "TestGenEvalLite": {"tur": "hf", "kimlik": "kjain14/testgenevallite"},
    "TestGenEval": {"tur": "hf", "kimlik": "kjain14/testgeneval"},
}

HF_ADRES = "https://datasets-server.huggingface.co"


def _ilk_fonksiyon(kaynak):
    try:
        agac = ast.parse(kaynak)
    except SyntaxError:
        return None
    for dugum in agac.body:
        if isinstance(dugum, ast.FunctionDef):
            return dugum.name
    return None


def kucuk_veri_seti():
    yol = os.path.join(VERI_KLASORU, "67_Python_Code_Small_DataSet.xlsx")
    kitap = openpyxl.load_workbook(yol, read_only=True)
    ornekler = []
    for sira, satir in enumerate(kitap.active.iter_rows(values_only=True), 1):
        kaynak = satir[0]
        if not kaynak:
            continue
        kaynak = str(kaynak)
        fonksiyon = _ilk_fonksiyon(kaynak)
        ornekler.append({"veri_seti": "67_Python_Code_Small_DataSet", "kimlik": f"Kod-{sira}",
                         "kaynak": kaynak, "fonksiyonlar": [fonksiyon] if fonksiyon else None,
                         "baslik": fonksiyon or f"Kod-{sira} (ayristirilamadi)"})
    kitap.close()
    return ornekler


def humaneval():
    yol = os.path.join(VERI_KLASORU, "HumanEval.jsonl.gz")
    ornekler = []
    with gzip.open(yol, "rt", encoding="utf-8") as dosya:
        for satir in dosya:
            kayit = json.loads(satir)
            ornekler.append({"veri_seti": "HumanEval", "kimlik": kayit["task_id"],
                             "kaynak": kayit["prompt"] + kayit["canonical_solution"],
                             "fonksiyonlar": [kayit["entry_point"]],
                             "baslik": f"{kayit['task_id']} - {kayit['entry_point']}",
                             "orijinal_test": kayit["test"]})
    return ornekler


def _hf_istek(yol, parametreler):
    adres = f"{HF_ADRES}/{yol}?{urllib.parse.urlencode(parametreler)}"
    istek = urllib.request.Request(adres, headers={"User-Agent": "rl-testgen"})
    with urllib.request.urlopen(istek, timeout=60) as yanit:
        return json.loads(yanit.read().decode("utf-8"))


def _kod_alani(satir):
    for alan in ("code_src", "code", "src_code", "source_code", "focal_code"):
        if satir.get(alan):
            return alan
    metinler = [k for k, v in satir.items() if isinstance(v, str) and "def " in v and "test" not in k.lower()]
    return metinler[0] if metinler else None


def hf_veri_seti(ad, adet=20):
    bilgi = VERI_SETLERI[ad]
    os.makedirs(ONBELLEK, exist_ok=True)
    onbellek_yolu = os.path.join(ONBELLEK, f"{ad}.jsonl")
    satirlar = []
    if os.path.exists(onbellek_yolu):
        with open(onbellek_yolu, encoding="utf-8") as dosya:
            satirlar = [json.loads(s) for s in dosya if s.strip()]
    if len(satirlar) < adet:
        bolumler = _hf_istek("splits", {"dataset": bilgi["kimlik"]})["splits"]
        secilen = next((b for b in bolumler if b["split"] == "test"), bolumler[0])
        satirlar = []
        while len(satirlar) < adet:
            parca = _hf_istek("rows", {"dataset": bilgi["kimlik"], "config": secilen["config"],
                                       "split": secilen["split"], "offset": len(satirlar),
                                       "length": min(100, adet - len(satirlar))})
            yeni = [r["row"] for r in parca.get("rows", [])]
            if not yeni:
                break
            satirlar.extend(yeni)
        with open(onbellek_yolu, "w", encoding="utf-8") as dosya:
            for satir in satirlar:
                dosya.write(json.dumps(satir, ensure_ascii=False) + "\n")
    ornekler = []
    for sira, satir in enumerate(satirlar[:adet], 1):
        alan = _kod_alani(satir)
        if alan is None:
            continue
        kaynak = satir[alan]
        kimlik = satir.get("instance_id") or satir.get("id") or f"{ad}-{sira}"
        dosya_adi = satir.get("code_file") or ""
        try:
            fonksiyonlar = [d.name for d in ast.parse(kaynak).body if isinstance(d, ast.FunctionDef)][:5]
        except SyntaxError:
            fonksiyonlar = []
        ornekler.append({"veri_seti": ad, "kimlik": str(kimlik), "kaynak": kaynak,
                         "fonksiyonlar": fonksiyonlar or None,
                         "baslik": f"{kimlik} {os.path.basename(dosya_adi)}".strip()})
    return ornekler


def veri_seti_yukle(ad, adet=None):
    if ad == "67_Python_Code_Small_DataSet":
        ornekler = kucuk_veri_seti()
    elif ad == "HumanEval":
        ornekler = humaneval()
    else:
        return hf_veri_seti(ad, adet or 20)
    return ornekler[:adet] if adet else ornekler
