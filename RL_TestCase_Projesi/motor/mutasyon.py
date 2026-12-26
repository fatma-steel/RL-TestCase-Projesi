import ast
import copy

ARITMETIK = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.Div: ast.Mult,
             ast.FloorDiv: ast.Div, ast.Mod: ast.FloorDiv, ast.Pow: ast.Mult}
KARSILASTIRMA = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
                 ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In,
                 ast.Is: ast.IsNot, ast.IsNot: ast.Is}
MANTIKSAL = {ast.And: ast.Or, ast.Or: ast.And}


def _adaylar(fonksiyon):
    adaylar = []
    for dugum in ast.walk(fonksiyon):
        if isinstance(dugum, ast.BinOp) and type(dugum.op) in ARITMETIK:
            adaylar.append(("aritmetik", dugum))
        elif isinstance(dugum, ast.Compare):
            for i, op in enumerate(dugum.ops):
                if type(op) in KARSILASTIRMA:
                    adaylar.append(("karsilastirma", (dugum, i)))
        elif isinstance(dugum, ast.BoolOp) and type(dugum.op) in MANTIKSAL:
            adaylar.append(("mantiksal", dugum))
        elif isinstance(dugum, ast.Constant) and not isinstance(dugum.value, str):
            if isinstance(dugum.value, bool):
                adaylar.append(("sabit", dugum))
            elif isinstance(dugum.value, (int, float)):
                adaylar.append(("sabit", dugum))
        elif isinstance(dugum, ast.UnaryOp) and isinstance(dugum.op, ast.Not):
            adaylar.append(("degil_sil", dugum))
        elif isinstance(dugum, ast.Return) and dugum.value is not None:
            adaylar.append(("donus", dugum))
    return adaylar


def _uygula(tur, hedef):
    if tur == "aritmetik":
        hedef.op = ARITMETIK[type(hedef.op)]()
    elif tur == "karsilastirma":
        dugum, i = hedef
        dugum.ops[i] = KARSILASTIRMA[type(dugum.ops[i])]()
    elif tur == "mantiksal":
        hedef.op = MANTIKSAL[type(hedef.op)]()
    elif tur == "sabit":
        if isinstance(hedef.value, bool):
            hedef.value = not hedef.value
        else:
            hedef.value = hedef.value + 1
    elif tur == "donus":
        hedef.value = ast.Constant(value=None)


def mutantlari_uret(kaynak, fonksiyon_adi, en_fazla=30):
    agac = ast.parse(kaynak)
    hedef_indeks = None
    for i, dugum in enumerate(agac.body):
        if isinstance(dugum, ast.FunctionDef) and dugum.name == fonksiyon_adi:
            hedef_indeks = i
            break
    if hedef_indeks is None:
        return []
    aday_sayisi = len(_adaylar(agac.body[hedef_indeks]))
    mutantlar = []
    for sira in range(aday_sayisi):
        kopya_agac = copy.deepcopy(agac)
        tur, hedef = _adaylar(kopya_agac.body[hedef_indeks])[sira]
        if tur == "degil_sil":
            ust = None
            for dugum in ast.walk(kopya_agac.body[hedef_indeks]):
                for alan, deger in ast.iter_fields(dugum):
                    if deger is hedef:
                        ust = (dugum, alan, None)
                    elif isinstance(deger, list) and hedef in deger:
                        ust = (dugum, alan, deger.index(hedef))
            if ust is None:
                continue
            dugum, alan, konum = ust
            if konum is None:
                setattr(dugum, alan, hedef.operand)
            else:
                getattr(dugum, alan)[konum] = hedef.operand
        else:
            _uygula(tur, hedef)
        ast.fix_missing_locations(kopya_agac)
        try:
            yeni_kaynak = ast.unparse(kopya_agac)
            compile(yeni_kaynak, "<mutant>", "exec")
        except (SyntaxError, ValueError, TypeError):
            continue
        satir = getattr(hedef[0] if isinstance(hedef, tuple) else hedef, "lineno", 0)
        mutantlar.append({"tur": tur, "satir": satir, "kaynak": yeni_kaynak})
        if len(mutantlar) >= en_fazla:
            break
    return mutantlar
