import json
import queue
import socket
import threading

VARSAYILAN_PORT = 5050


def yerel_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as gecici:
            gecici.connect(("8.8.8.8", 80))
            return gecici.getsockname()[0]
    except OSError:
        return socket.gethostbyname(socket.gethostname())


class Baglanti:
    def __init__(self):
        self.soket = None
        self.gelenler = queue.Queue()
        self.bagli = False
        self.hata = None
        self._dinleyici = None

    def sunucu_baslat(self, port=VARSAYILAN_PORT):
        def bekle():
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sunucu:
                    sunucu.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    sunucu.bind(("", port))
                    sunucu.listen(1)
                    self._dinleyici = sunucu
                    istemci, _ = sunucu.accept()
                    self._baglandi(istemci)
            except OSError as hata:
                if not self.bagli:
                    self.hata = str(hata)

        threading.Thread(target=bekle, daemon=True).start()

    def istemci_baglan(self, adres, port=VARSAYILAN_PORT, zaman_asimi=5):
        def baglan():
            try:
                soket = socket.create_connection((adres, port), timeout=zaman_asimi)
                soket.settimeout(None)
                self._baglandi(soket)
            except OSError as hata:
                self.hata = str(hata)

        threading.Thread(target=baglan, daemon=True).start()

    def _baglandi(self, soket):
        self.soket = soket
        self.bagli = True
        threading.Thread(target=self._oku, daemon=True).start()

    def _oku(self):
        tampon = b""
        try:
            while True:
                parca = self.soket.recv(4096)
                if not parca:
                    break
                tampon += parca
                while b"\n" in tampon:
                    satir, tampon = tampon.split(b"\n", 1)
                    if satir.strip():
                        self.gelenler.put(json.loads(satir.decode("utf-8")))
        except (OSError, ValueError):
            pass
        self.bagli = False
        self.gelenler.put({"tip": "koptu"})

    def gonder(self, mesaj):
        if not self.soket:
            return False
        try:
            self.soket.sendall((json.dumps(mesaj) + "\n").encode("utf-8"))
            return True
        except OSError:
            self.bagli = False
            return False

    def al(self):
        mesajlar = []
        while not self.gelenler.empty():
            mesajlar.append(self.gelenler.get_nowait())
        return mesajlar

    def kapat(self):
        for nesne in (self.soket, self._dinleyici):
            if nesne:
                try:
                    nesne.close()
                except OSError:
                    pass
        self.bagli = False
