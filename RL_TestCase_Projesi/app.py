import ast
import hashlib

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from motor.ajan import QTabloDeposu
from motor.calistirici import oturum_baslat
from motor.girdi import STRATEJILER
from motor.graf import akis_grafi_olustur, grafi_ciz
from motor.kapsam import kapsam_olc, modul_adi_tahmin, test_derlenme_orani, test_mutasyon_skoru
from motor.metrikler import metrik_tablosu
from motor.toplu import DENEY_PROTOKOLU, excel_raporu, toplu_calistir
from motor.veri_setleri import VERI_SETLERI, veri_seti_yukle

st.set_page_config(page_title="RL ile Otomatik TestCase", layout="wide")

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.6rem;}
    div[data-testid="stMetric"] {background: #262730; border: 1px solid #3A3B45; border-radius: 10px; padding: 10px 14px;}
    .kucuk {color: #9CA3AF; font-size: 0.85rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def yerel_veri(ad):
    return veri_seti_yukle(ad)


def ozet_anahtar(*parcalar):
    return hashlib.sha256("|".join(str(p) for p in parcalar).encode("utf-8")).hexdigest()


def fonksiyon_adlari(kaynak):
    try:
        return [d.name for d in ast.parse(kaynak).body if isinstance(d, ast.FunctionDef)]
    except SyntaxError:
        return []


def yuzde(deger):
    return "-" if deger is None else f"%{deger:.1f}"


st.title("RL ile Otomatik TestCase Hazırlama")
st.markdown('<span class="kucuk">YZM 3111 Yazılım Sınama</span>',
            unsafe_allow_html=True)

sekme_analiz, sekme_proje, sekme_toplu, sekme_model = st.tabs(
    ["Kod Analizi", "Proje + Test Kodu", "Toplu Test", "RL Modeli"])

with sekme_analiz:
    sol, sag = st.columns([1, 2.2])
    with sol:
        st.subheader("Kod seçimi")
        kaynak_turu = st.radio("Kaynak", ["Veri setinden seç", "Kodu yapıştır / dosya yükle"], horizontal=False)
        kaynak = ""
        if kaynak_turu == "Veri setinden seç":
            veri_adi = st.selectbox("Veri seti", ["67_Python_Code_Small_DataSet", "HumanEval"])
            ornekler = yerel_veri(veri_adi)
            secim = st.selectbox("Örnek", range(len(ornekler)), format_func=lambda i: f"{i + 1}. {ornekler[i]['baslik']}")
            kaynak = ornekler[secim]["kaynak"]
            onerilen = ornekler[secim]["fonksiyonlar"]
        else:
            yuklenen = st.file_uploader("Python dosyası (.py)", type=["py"], key="analiz_dosya")
            if yuklenen is not None:
                kaynak = yuklenen.getvalue().decode("utf-8", errors="replace")
            kaynak = st.text_area("Kod", value=kaynak, height=260, placeholder="def fonksiyon(x: int) -> int:\n    ...")
            onerilen = None
        adlar = fonksiyon_adlari(kaynak)
        fonksiyon = None
        if adlar:
            varsayilan = adlar.index(onerilen[0]) if onerilen and onerilen[0] in adlar else 0
            fonksiyon = st.selectbox("Test edilecek fonksiyon", adlar, index=varsayilan)
        elif kaynak.strip():
            try:
                compile(kaynak, "<kod>", "exec")
                st.warning("Kodda üst seviye fonksiyon bulunamadı.")
            except SyntaxError as hata:
                st.error(f"Kod derlenemiyor (compilation hatası): {hata}")
        st.divider()
        st.subheader("RL ayarları")
        adim = st.slider("Bölüm başına adım (deneme sayısı)", 20, 300, 100, 10)
        egitim = st.checkbox("Ajanı bu çalıştırmayla eğit (Q-tablosunu güncelle)", value=False)
        mutasyon_ac = st.checkbox("Mutation score hesapla", value=True)
        tohum = st.number_input("Rastgelelik tohumu", 0, 9999, 0)
        calistir = st.button("RL ile Test Üret", type="primary", width="stretch", disabled=fonksiyon is None)

    with sag:
        if kaynak.strip():
            with st.expander("Kaynak kod", expanded=False):
                st.code(kaynak, language="python", line_numbers=True)
        anahtar = ozet_anahtar(kaynak, fonksiyon, adim, tohum, mutasyon_ac)
        if calistir and fonksiyon:
            with st.spinner("Q-learning ajanı girdileri deniyor, coverage ölçülüyor..."):
                depo = QTabloDeposu()
                sonuc = oturum_baslat(kaynak, fonksiyonlar=[fonksiyon], adim=adim, tohum=int(tohum),
                                      q_tablo=depo.kopya(), egitim=egitim, mutasyon=mutasyon_ac)
                if egitim and sonuc.get("q_tablo"):
                    depo.kaydet(sonuc["q_tablo"])
            st.session_state["analiz"] = {"anahtar": anahtar, "sonuc": sonuc}
        kayit = st.session_state.get("analiz")
        sonuc = kayit["sonuc"] if kayit and kayit["anahtar"] == anahtar else None
        fonk_sonuc = None
        if sonuc:
            if sonuc.get("hata"):
                st.error(sonuc["hata"])
            fonk_sonuc = next((f for f in sonuc["fonksiyonlar"] if f["ad"] == fonksiyon), None)

        alt_graf, alt_metrik, alt_test = st.tabs(["Akış Grafiği", "Kod Metrikleri", "RL Sonuçları"])
        with alt_graf:
            if fonksiyon:
                try:
                    graf = akis_grafi_olustur(kaynak, fonksiyon)
                    sekil = grafi_ciz(graf, fonk_sonuc["kapsanan_satirlar"] if fonk_sonuc else None)
                    st.pyplot(sekil, width="stretch")
                    plt.close(sekil)
                    if fonk_sonuc:
                        st.caption("Yeşil çerçeve: çalışan düğüm · Kırmızı çerçeve: çalışmayan düğüm")
                    st.caption(f"Düğüm sayısı: {graf.number_of_nodes()} · Kenar sayısı: {graf.number_of_edges()}")
                except Exception as hata:
                    st.error(f"Graf oluşturulamadı: {hata}")
            else:
                st.info("Graf için derlenebilen bir fonksiyon seçin.")
        with alt_metrik:
            if fonksiyon:
                try:
                    tablo = pd.DataFrame(metrik_tablosu(kaynak, fonksiyon))
                    tablo["Deger"] = tablo["Deger"].astype(str)
                    st.dataframe(tablo, width="stretch", hide_index=True, height=560)
                    degerler = dict(zip(tablo["Metrik"], tablo["Deger"]))
                    k1, k2 = st.columns(2)
                    k1.metric("Tahmini hata sayısı (Halstead)", degerler["tahmini_hata"])
                    k2.metric("Önerilen optimum test sayısı", degerler["optimum_test_sayisi"])
                except Exception as hata:
                    st.error(f"Metrikler hesaplanamadı: {hata}")
            else:
                st.info("Metrikler için derlenebilen bir fonksiyon seçin.")
        with alt_test:
            if not fonk_sonuc:
                st.info("Soldaki **RL ile Test Üret** butonuna basın.")
            else:
                m1, m2, m3 = st.columns(3)
                m1.metric("Satır Coverage", yuzde(fonk_sonuc["satir_kapsami"]))
                m2.metric("Dal (Branch) Coverage", yuzde(fonk_sonuc.get("dal_kapsami")))
                m3.metric("Test Sayısı", fonk_sonuc["test_sayisi"])
                m4, m5, m6 = st.columns(3)
                mut = fonk_sonuc.get("mutasyon") or {}
                m4.metric("Mutation Score", yuzde(mut.get("skor")),
                          f"{mut.get('oldurulen', 0)}/{mut.get('toplam', 0)} mutant öldürüldü" if mut else None,
                          delta_color="off")
                m5.metric("Test Execution Time", f"{fonk_sonuc['calisma_suresi_ms']} ms")
                m6.metric("Compilation Rate", yuzde(fonk_sonuc["derlenme_orani"]))
                if fonk_sonuc.get("supheli_girdiler"):
                    st.warning("Bazı girdilerde fonksiyon zaman aşımına uğradı ya da aşırı çıktı üretti. "
                               "Bu girdiler sonsuz döngüye veya aşırı yavaşlığa işaret ediyor olabilir: " +
                               ", ".join("(" + ", ".join(s["argumanlar"]) + ")" for s in fonk_sonuc["supheli_girdiler"]))
                g1, g2 = st.columns(2)
                with g1:
                    st.markdown("**Öğrenme eğrisi: adım başına coverage**")
                    st.line_chart(pd.DataFrame({"Coverage %": fonk_sonuc["egri"]}), height=230)
                with g2:
                    st.markdown("**Ajanın strateji seçimleri**")
                    ist = pd.DataFrame(fonk_sonuc["strateji_istatistik"]).T.reset_index()
                    ist.columns = ["Strateji", "Seçim", "Toplam Ödül"]
                    st.bar_chart(ist.set_index("Strateji")["Seçim"], height=230)
                st.markdown("**Üretilen test durumları**")
                vakalar = pd.DataFrame([{
                    "#": i + 1, "Girdi": ", ".join(v["argumanlar"]), "Strateji": v["strateji"],
                    "Sonuç": v["deger_repr"] if v["sonuc_tur"] == "deger" else f"{v['hata_tipi']} hatası",
                    "Ekran Çıktısı": (v["cikti"][:60] + "...") if len(v["cikti"]) > 60 else v["cikti"],
                } for i, v in enumerate(fonk_sonuc["vakalar"])])
                st.dataframe(vakalar, width="stretch", hide_index=True)
                if mut.get("detay"):
                    with st.expander("Mutant detayları"):
                        st.dataframe(pd.DataFrame(mut["detay"]), width="stretch", hide_index=True)
                if sonuc.get("test_dosyasi"):
                    st.markdown("**Üretilen pytest dosyası**")
                    st.code(sonuc["test_dosyasi"], language="python")
                    st.download_button("test_rl_uretilen.py indir", sonuc["test_dosyasi"],
                                       file_name="test_rl_uretilen.py", mime="text/x-python")

with sekme_proje:
    st.subheader("Proje kodu + test kodu ile coverage hesabı")
    p1, p2 = st.columns(2)
    with p1:
        proje_dosya = st.file_uploader("Proje kodu (.py)", type=["py"], key="proje_dosya")
        proje_kodu = proje_dosya.getvalue().decode("utf-8", errors="replace") if proje_dosya else ""
        proje_kodu = st.text_area("Proje kodu", value=proje_kodu, height=280, key="proje_metin")
    with p2:
        test_dosya = st.file_uploader("Test kodu (.py)", type=["py"], key="test_dosya")
        test_kodu = test_dosya.getvalue().decode("utf-8", errors="replace") if test_dosya else ""
        test_kodu = st.text_area("Test kodu", value=test_kodu, height=280, key="test_metin")
    tahmin = modul_adi_tahmin(test_kodu, proje_kodu) if test_kodu.strip() else "proje"
    if proje_dosya is not None and not test_kodu.strip():
        tahmin = proje_dosya.name.rsplit(".", 1)[0]
    modul_adi = st.text_input("Proje modül adı (testlerin import ettiği ad)", value=tahmin)
    b1, b2, b3 = st.columns(3)
    olc = b1.button("Coverage Hesapla", type="primary", width="stretch",
                    disabled=not (proje_kodu.strip() and test_kodu.strip()))
    rl_ekle = b2.button("RL ile Ek Test Üret ve Tekrar Ölç", width="stretch", disabled=not proje_kodu.strip())
    mutasyon_proje = b3.checkbox("Mutation score da hesapla (yavaş)", value=False)

    if olc:
        with st.spinner("Testler çalıştırılıyor..."):
            once = kapsam_olc(proje_kodu, test_kodu, modul_adi)
            once["derlenme"] = test_derlenme_orani(test_kodu)
            if mutasyon_proje and not once.get("hata"):
                once["mutasyon"] = test_mutasyon_skoru(proje_kodu, test_kodu, modul_adi)
        st.session_state["proje"] = {"once": once, "sonra": None, "rl_test": None}
    if rl_ekle:
        with st.spinner("RL ajanı her fonksiyon için test üretiyor..."):
            rl = oturum_baslat(proje_kodu, modul_adi=modul_adi, q_tablo=QTabloDeposu().kopya(), egitim=False,
                               mutasyon=False)
            onceki = st.session_state.get("proje") or {}
            once = onceki.get("once")
            if once is None and test_kodu.strip():
                once = kapsam_olc(proje_kodu, test_kodu, modul_adi)
                once["derlenme"] = test_derlenme_orani(test_kodu)
            sonra = kapsam_olc(proje_kodu, test_kodu, modul_adi, ek_test_kodu=rl.get("test_dosyasi"))
            sonra["derlenme"] = test_derlenme_orani((test_kodu or "") + "\n\n" + (rl.get("test_dosyasi") or ""))
            if mutasyon_proje and not sonra.get("hata"):
                birlesik = (test_kodu or "") + "\n\n" + (rl.get("test_dosyasi") or "")
                sonra["mutasyon"] = test_mutasyon_skoru(proje_kodu, birlesik, modul_adi)
        st.session_state["proje"] = {"once": once, "sonra": sonra, "rl_test": rl.get("test_dosyasi"),
                                     "rl_hata": rl.get("hata")}

    durum = st.session_state.get("proje")
    if durum:
        def kapsam_goster(baslik, veri):
            st.markdown(f"#### {baslik}")
            if veri.get("hata"):
                st.error(veri["hata"])
                if veri.get("pytest_cikti"):
                    st.code(veri["pytest_cikti"])
                return
            t = veri["testler"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Cover Rate (satır)", yuzde(veri["satir_kapsami"]))
            dal = round(100 * veri["kapsanan_dal"] / veri["dal_sayisi"], 1) if veri["dal_sayisi"] else None
            c2.metric("Branch Coverage", yuzde(dal))
            c3.metric("Test Sayısı", t["toplam"], f"{t['basarisiz'] + t['hata']} başarısız", delta_color="inverse")
            c4.metric("Test Execution Time", f"{t['sure_sn']} sn")
            c5, c6, c7 = st.columns(3)
            c5.metric("Compilation Rate", yuzde(veri.get("derlenme", {}).get("oran")))
            mut = veri.get("mutasyon")
            c6.metric("Mutation Score", yuzde(mut.get("skor")) if mut else "hesaplanmadı")
            c7.metric("Kapsanan ifade", f"{veri['kapsanan_ifade']}/{veri['ifade_sayisi']}")
            if mut and mut.get("not"):
                st.info(mut["not"])
            if veri.get("fonksiyonlar"):
                st.dataframe(pd.DataFrame(veri["fonksiyonlar"]), width="stretch", hide_index=True)
            if veri.get("eksik_satirlar"):
                st.caption("Çalışmayan satırlar: " + ", ".join(map(str, veri["eksik_satirlar"])))

        if durum.get("once"):
            kapsam_goster("Kullanıcı testleri", durum["once"])
        if durum.get("sonra"):
            if durum.get("rl_hata"):
                st.warning(durum["rl_hata"])
            kapsam_goster("Kullanıcı testleri + RL ile üretilen testler", durum["sonra"])
            once, sonra = durum.get("once"), durum["sonra"]
            if once and not once.get("hata") and not sonra.get("hata"):
                st.bar_chart(pd.DataFrame({"Coverage %": [once["satir_kapsami"], sonra["satir_kapsami"]]},
                                          index=["Önce", "RL sonrası"]), height=220)
            if durum.get("rl_test"):
                with st.expander("RL ile üretilen test dosyası"):
                    st.code(durum["rl_test"], language="python")
                st.download_button("test_rl_uretilen.py indir", durum["rl_test"], file_name="test_rl_uretilen.py")

with sekme_toplu:
    st.subheader("Toplu test modülü")
    mod = st.radio("Çalıştırma şekli", ["Deney protokolü (önerilen)", "Özel seçim"], horizontal=True)
    plan = []
    if mod.startswith("Deney"):
        st.markdown("""
| Adım | Veri seti | Amaç | Ajan |
|---|---|---|---|
| 1 | TestGenEvalLite | RL mekanizmasının geliştirilmesi ve ödül fonksiyonu ayarı | Eğitim |
| 2 | TestGenEval | Ana deney: coverage, mutation score ve süre ölçümü | Değerlendirme |
| 3 | HumanEval | Bağımsız dış test | Değerlendirme |
| 4 | 67_Python_Code_Small | Bağımsız dış test | Değerlendirme |

""")
        kolonlar = st.columns(4)
        varsayilan_adet = {"TestGenEvalLite": 20, "TestGenEval": 20, "HumanEval": 164, "67_Python_Code_Small_DataSet": 67}
        for kolon, (ad, egit, _) in zip(kolonlar, DENEY_PROTOKOLU):
            adet = kolon.number_input(f"{ad} örnek sayısı", 0, 2000, varsayilan_adet[ad], key=f"adet_{ad}")
            if adet:
                plan.append((ad, int(adet), egit))
    else:
        secilenler = st.multiselect("Veri setleri", list(VERI_SETLERI), default=["67_Python_Code_Small_DataSet", "HumanEval"])
        egit = st.checkbox("Bu çalıştırmada ajanı eğit", value=False)
        kolonlar = st.columns(max(1, len(secilenler)))
        for kolon, ad in zip(kolonlar, secilenler):
            adet = kolon.number_input(f"{ad} örnek sayısı", 1, 2000, 67 if ad.startswith("67") else 20, key=f"ozel_{ad}")
            plan.append((ad, int(adet), egit))
    toplu_adim = st.slider("Örnek başına RL adımı", 20, 300, 100, 10, key="toplu_adim")
    st.caption("TestGenEval veri setleri ilk kullanımda internetten indirilir.")
    if st.button("Toplu Testi Başlat", type="primary", disabled=not plan):
        cubuk = st.progress(0.0)
        yazi = st.empty()
        toplam_adet = sum(a for _, a, _ in plan)
        sayac = {"n": 0}

        def ilerleme(ad, sira, toplam, baslik):
            sayac["n"] += 1
            cubuk.progress(min(1.0, sayac["n"] / max(1, toplam_adet)))
            yazi.markdown(f"**{ad}** · {sira}/{toplam} · `{baslik}`")

        detay, ozet, hatalar = toplu_calistir(plan, adim=toplu_adim, ilerleme=ilerleme)
        cubuk.progress(1.0)
        yazi.markdown("Toplu test tamamlandı.")
        st.session_state["toplu"] = {"detay": detay, "ozet": ozet, "hatalar": hatalar}
    sonuc = st.session_state.get("toplu")
    if sonuc:
        for hata in sonuc["hatalar"]:
            st.warning(hata)
        ozet, detay = sonuc["ozet"], sonuc["detay"]
        if len(ozet):
            st.markdown("#### Veri seti bazlı rapor")
            st.dataframe(ozet, width="stretch", hide_index=True)
            grafik = ozet.set_index("Veri Seti")[["Ort. Satir Kapsami %", "Ort. Dal Kapsami %", "Ort. Mutation Score %", "Compilation Rate %"]]
            st.bar_chart(grafik, height=300, stack=False)
            st.markdown("#### Detay")
            filtre = st.multiselect("Veri seti filtresi", list(ozet["Veri Seti"]), default=list(ozet["Veri Seti"]))
            st.dataframe(detay[detay["Veri Seti"].isin(filtre)], width="stretch", hide_index=True, height=380)
            d1, d2 = st.columns(2)
            d1.download_button("Excel raporu indir", excel_raporu(detay, ozet), file_name="toplu_test_raporu.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            d2.download_button("CSV indir", detay.to_csv(index=False).encode("utf-8-sig"), file_name="toplu_test_detay.csv")

with sekme_model:
    st.subheader("Q-Learning ajanı")
    st.markdown("""
**Durum (state):** `kapsam seviyesi - durgunluk`. Kapsam seviyesi 0-5 arasıdır (5 = %100). Durgunluk, son kaç adımdır yeni satır kapsanmadığını gösterir (0-3).

**Eylem (action):** girdi üretme stratejisi seçimi: """ + ", ".join(f"`{s}`" for s in STRATEJILER) + """

**Ödül (reward):** yeni kapsanan satır başına +1, yeni sonuç türü (yeni dönüş tipi / yeni hata türü) +0.5, yeni farklı sonuç +0.1, her adım −0.05, zaman aşımı veya aşırı çıktı −0.5.

**Güncelleme:** Q(s,a) ← Q(s,a) + α · (r + γ · max Q(s',·) − Q(s,a)), α = 0.3, γ = 0.8, ε-greedy keşif (0.9'dan 0.1'e azalan).
""")
    depo = QTabloDeposu()
    if depo.tablo:
        tablo = pd.DataFrame(depo.tablo, index=STRATEJILER).T.sort_index()
        st.markdown(f"**Öğrenilmiş Q-tablosu** ({len(tablo)} durum)")
        st.dataframe(tablo.style.background_gradient(cmap="Greens", axis=None).format("{:.2f}"), width="stretch")
        en_iyi = tablo.idxmax(axis=1).value_counts()
        st.bar_chart(en_iyi, height=220)
    else:
        st.info("Henüz eğitilmiş bir Q-tablosu yok.")
    if st.button("Q-tablosunu sıfırla"):
        depo.sifirla()
        st.rerun()
