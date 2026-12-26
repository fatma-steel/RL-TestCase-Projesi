# Reinforcement Learning ile Otomatik TestCase Hazırlama

YZM 3111 Yazılım Sınama dersi projesi. Python fonksiyonları için Q-Learning ajanıyla otomatik test durumu üretir; coverage, mutation score, test çalışma süresi ve derlenme oranını ölçer; veri setlerini toplu test eder.

## Kurulum ve çalıştırma (Windows)

1. Python 3.12 veya 3.13 kurulu olmalı (python.org, kurulumda "Add python.exe to PATH" işaretli).
2. `BASLAT.bat` dosyasına çift tıklayın. İlk çalıştırmada kütüphaneler kurulur (birkaç dakika sürebilir).
3. Tarayıcıda `http://localhost:8501` açılır.

Beyaz kutu testleri: `TESTLERI_CALISTIR.bat`

## Klasör yapısı

```
rl_testgen/
├── app.py                  Arayüz katmanı (Streamlit)
├── motor/                  İş katmanı
│   ├── ajan.py             Q-Learning ajanı ve Q-tablosu deposu (Singleton)
│   ├── girdi.py            Girdi üretme stratejileri (ajanın eylemleri)
│   ├── calistirici.py      Fonksiyonu güvenli çalıştırma, coverage ölçümü, RL döngüsü
│   ├── test_uretici.py     pytest test kodu üretimi
│   ├── mutasyon.py         Mutant üretimi (mutation testing)
│   ├── metrikler.py        25 kod metriği (radon)
│   ├── graf.py             Kontrol akış grafiği
│   ├── kapsam.py           Proje kodu + test kodu ile coverage, mutation score
│   ├── toplu.py            Toplu test modülü ve Excel raporu
│   └── veri_setleri.py     Veri katmanı: veri seti yükleme
├── data/                   67_Python_Code_Small_DataSet.xlsx, HumanEval.jsonl.gz
├── model/                  Eğitilmiş Q-tablosu (q_tablo.json)
├── ornekler/               Proje + Test Kodu sekmesi için örnek dosyalar
└── testler/                Beyaz kutu testleri (pytest)
```

## User story karşılıkları

| User Story | Nerede |
|---|---|
| US-1 Kodun graf olarak gösterimi | Kod Analizi → Akış Grafiği (`motor/graf.py`) |
| US-2 En az 10 metrik | Kod Analizi → Kod Metrikleri, 25 metrik (`motor/metrikler.py`) |
| US-3 RL ile cover rate | Kod Analizi → RL Sonuçları; Proje + Test Kodu sekmesi (`motor/calistirici.py`, `motor/kapsam.py`) |
| US-4 Cover rate ve test sayısı | RL Sonuçları ve Proje + Test Kodu ekranındaki metrik kutuları |
| US-5 Mutation score, execution time, compilation rate | Aynı ekranlar (`motor/mutasyon.py`) |
| US-6 Toplu test ve veri seti bazlı rapor | Toplu Test sekmesi, Excel raporu (`motor/toplu.py`) |
| Opsiyonel: tahmini hata ve optimum test sayısı | Kod Metrikleri (Halstead hata tahmini, cyclomatic karmaşıklık) |

## RL modeli

- Durum: kapsam seviyesi (0-5) ve durgunluk (0-3)
- Eylem: 8 girdi stratejisi (sıfır/boş, küçük pozitif, negatif, koddaki sabitlerin sınırı, büyük, rastgele, yanlış tip, özel değer)
- Ödül: yeni kapsanan satır +1, yeni sonuç türü +0.5, yeni farklı sonuç +0.1, adım −0.05, zaman aşımı −0.5
- Q(s,a) ← Q(s,a) + α(r + γ·max Q(s',·) − Q(s,a)), α=0.3, γ=0.8, ε-greedy
- LLM kullanılmaz.

Data leakage olmaması için: TestGenEvalLite ile eğitim, TestGenEval ile ana deney, HumanEval ve 67_Python_Code_Small ile bağımsız dış test (Toplu Test → Deney protokolü).

## Ek uygulamalar ve dokümanlar

```
ek_uygulamalar/
├── amiral_batti/           Amiral Battı (soket programlama, bilgisayara ve ağ üzerinden insana karşı) → OYNA.bat
└── labirent/               Labirent ve Fare (RL, kullanıcı ve ağ üzerinden çoklu oyuncu modları) → OYNA.bat
dokumanlar/
├── RL_Projesi_Sozlesme_ve_Sartname.docx
├── RL_Projesi_STD_Test_Dokumani.docx
├── Ek_Uygulama_Amiral_Batti.docx
├── Ek_Uygulama_Labirent_ve_Fare.docx
└── Odev2_Snake_Game_Test_Case.docx
```
