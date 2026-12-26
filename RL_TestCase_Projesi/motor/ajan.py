import json
import os
import random
import threading

from motor.girdi import STRATEJILER

MODEL_YOLU = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "model", "q_tablo.json")


def durum_kodla(kapsam_orani, durgunluk):
    seviye = min(4, int(kapsam_orani * 5)) if kapsam_orani < 1 else 5
    return f"{seviye}-{min(durgunluk, 3)}"


class QAjani:
    def __init__(self, q_tablo=None, alfa=0.3, gama=0.8, epsilon=0.9, epsilon_min=0.1, azalma=0.95, tohum=0):
        self.q = q_tablo if q_tablo is not None else {}
        self.alfa = alfa
        self.gama = gama
        self.epsilon = epsilon
        self.epsilon_min = epsilon_min
        self.azalma = azalma
        self.rastgele = random.Random(tohum)

    def degerler(self, durum):
        if durum not in self.q:
            self.q[durum] = [0.0] * len(STRATEJILER)
        return self.q[durum]

    def eylem_sec(self, durum):
        if self.rastgele.random() < self.epsilon:
            return self.rastgele.randrange(len(STRATEJILER))
        satir = self.degerler(durum)
        en_iyi = max(satir)
        adaylar = [i for i, d in enumerate(satir) if d == en_iyi]
        return self.rastgele.choice(adaylar)

    def guncelle(self, durum, eylem, odul, yeni_durum):
        satir = self.degerler(durum)
        hedef = odul + self.gama * max(self.degerler(yeni_durum))
        satir[eylem] += self.alfa * (hedef - satir[eylem])

    def epsilon_azalt(self):
        self.epsilon = max(self.epsilon_min, self.epsilon * self.azalma)


class QTabloDeposu:
    _ornek = None
    _kilit = threading.Lock()

    def __new__(cls):
        with cls._kilit:
            if cls._ornek is None:
                cls._ornek = super().__new__(cls)
                cls._ornek.tablo = cls._ornek._yukle()
        return cls._ornek

    def _yukle(self):
        if os.path.exists(MODEL_YOLU):
            try:
                with open(MODEL_YOLU, encoding="utf-8") as dosya:
                    return json.load(dosya)
            except (OSError, ValueError):
                return {}
        return {}

    def kaydet(self, tablo=None):
        if tablo is not None:
            self.tablo = tablo
        os.makedirs(os.path.dirname(MODEL_YOLU), exist_ok=True)
        with open(MODEL_YOLU, "w", encoding="utf-8") as dosya:
            json.dump(self.tablo, dosya, indent=1)

    def sifirla(self):
        self.tablo = {}
        if os.path.exists(MODEL_YOLU):
            os.remove(MODEL_YOLU)

    def kopya(self):
        return json.loads(json.dumps(self.tablo))
