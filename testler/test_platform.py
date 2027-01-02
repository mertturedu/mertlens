"""Linux ve Windows dalları sahte modüllerle; gerçek makinede doğrulamanın yerini tutmaz."""

import io
import re
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

GERCEK_KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GERCEK_KOK / "kod"))

import fotograf
import platform_


def sistem(mac=False, windows=False):
    return mock.patch.multiple(platform_, MAC=mac, WINDOWS=windows)


class SahteMsvcrt:
    LK_NBLCK, LK_UNLCK = 2, 0

    def __init__(self, dolu=False, tuslar=""):
        self.dolu, self.tuslar, self.cagrilar = dolu, list(tuslar), []

    def locking(self, fd, kip, boy):
        self.cagrilar.append((kip, boy))
        if self.dolu:
            raise OSError("kilitli")

    def getwch(self):
        return self.tuslar.pop(0)


class Kilit(unittest.TestCase):
    def test_windows_ilk_bayti_kilitler_ve_birakir(self):
        sahte, dosya = SahteMsvcrt(), mock.Mock(fileno=lambda: 3)
        with sistem(windows=True), mock.patch.dict(sys.modules, {"msvcrt": sahte}):
            self.assertTrue(platform_.kilitle(dosya))
            platform_.kilit_kapat(dosya)
        self.assertEqual(sahte.cagrilar, [(2, 1), (0, 1)])
        self.assertEqual(dosya.seek.call_args_list, [mock.call(0), mock.call(0)])
        dosya.close.assert_called_once()

    def test_windows_dolu_kilit(self):
        with sistem(windows=True), mock.patch.dict(sys.modules, {"msvcrt": SahteMsvcrt(dolu=True)}):
            self.assertFalse(platform_.kilitle(mock.Mock()))
            platform_.birak(mock.Mock())

    def test_unix_flock_ve_kapatirken_ayrica_birakmaz(self):
        sahte = types.SimpleNamespace(LOCK_EX=2, LOCK_NB=4, LOCK_UN=8, flock=mock.Mock(side_effect=BlockingIOError))
        with sistem(mac=True), mock.patch.dict(sys.modules, {"fcntl": sahte}):
            self.assertFalse(platform_.kilitle("dosya"))
            platform_.kilit_kapat(mock.Mock())
        sahte.flock.assert_called_once_with("dosya", 6)


class Bellek(unittest.TestCase):
    def linux(self, baski):
        def oku(yol, encoding=None):
            if yol.name == "meminfo":
                return "MemTotal:  32000000 kB\nMemAvailable:  8000000 kB\nHugePages_Total:   0\n"
            if baski is None:
                raise OSError
            return f"some avg10=0.00 avg60=0.00\nfull avg10={baski} avg60=0.00\n"

        with sistem(), mock.patch.object(Path, "read_text", oku):
            return platform_.bellek_durumu()

    def test_linux(self):
        self.assertEqual(self.linux(None), (1, 25))
        self.assertEqual(self.linux("0.50"), (1, 25))
        self.assertEqual(self.linux("42.10"), (2, 25))

    def test_mac_komutlari(self):
        cevaplar = ["1\n", "System-wide memory free percentage: 61%\n"]
        with sistem(mac=True), mock.patch.object(platform_.subprocess, "check_output", side_effect=cevaplar) as cagri:
            self.assertEqual(platform_.bellek_durumu(), (1, 61))
        self.assertEqual([c.args[0][0] for c in cagri.call_args_list], ["sysctl", "memory_pressure"])


class Acma(unittest.TestCase):
    def test_mac_komutu_degismedi(self):
        with sistem(mac=True), mock.patch.object(platform_.subprocess, "run") as run:
            platform_.ac(Path("a.jpg"), "Preview")
            platform_.ac(Path("k"))
        self.assertEqual([c.args[0] for c in run.call_args_list], [["open", "-a", "Preview", "a.jpg"], ["open", "k"]])

    def test_windows_startfile(self):
        with sistem(windows=True), mock.patch.object(platform_.os, "startfile", create=True) as ac:
            self.assertTrue(platform_.ac("a.jpg", "Preview"))
            ac.side_effect = OSError
            self.assertFalse(platform_.ac("a.jpg"))

    def test_linux_xdg_open(self):
        with sistem(), mock.patch.object(platform_.subprocess, "Popen") as popen, mock.patch.object(
            platform_.shutil, "which", return_value="/usr/bin/xdg-open"
        ):
            with mock.patch.dict(platform_.os.environ, {"DISPLAY": ":0"}):
                self.assertTrue(platform_.ac("a.jpg"))
            with mock.patch.dict(platform_.os.environ, {}, clear=True):
                self.assertFalse(platform_.ac("a.jpg"))
        popen.assert_called_once()


class Tuslar(unittest.TestCase):
    def test_windows(self):
        sahte = SahteMsvcrt(tuslar="\xe0H\xe0P\x00K\xe0M\r\x1bjx")
        with sistem(windows=True), mock.patch.dict(sys.modules, {"msvcrt": sahte}):
            okunan = [platform_.tus(None) for _ in range(8)]
        self.assertEqual(okunan, ["yukari", "asagi", "sol", "sag", "gir", "kacis", "asagi", "x"])

    def test_windows_ctrl_c(self):
        with sistem(windows=True), mock.patch.dict(sys.modules, {"msvcrt": SahteMsvcrt(tuslar="\x03")}):
            with self.assertRaises(KeyboardInterrupt):
                platform_.tus(None)


class Digerleri(unittest.TestCase):
    def test_oncelik(self):
        with sistem(), mock.patch.object(platform_.os, "nice", create=True) as nice:
            platform_.oncelik_dusur()
        nice.assert_called_once_with(10)

    def test_windows_ascii_disi_yolda_resim(self):
        import numpy as np

        with tempfile.TemporaryDirectory() as gecici, sistem(windows=True):
            yol = Path(gecici) / "Çağrı Şık.png"
            resim = np.full((4, 6, 3), 7, np.uint8)
            platform_.resim_yaz(yol, resim)
            np.testing.assert_array_equal(platform_.resim_oku(yol), resim)
            self.assertIsNone(platform_.resim_oku(yol.with_name("yok.png")))

    def test_windows_yazi_tipi(self):
        with tempfile.TemporaryDirectory() as gecici, sistem(windows=True):
            (Path(gecici) / "Fonts").mkdir()
            with mock.patch.dict(platform_.os.environ, {"WINDIR": gecici}):
                self.assertIsNone(platform_.yazi_tipi())
                (Path(gecici) / "Fonts" / "arial.ttf").write_bytes(b"")
                self.assertTrue(platform_.yazi_tipi().endswith("arial.ttf"))

    def test_windows_konsolu_disinda_dokunulmaz(self):
        akis = mock.Mock(isatty=lambda: False)
        with sistem(mac=True), mock.patch.object(sys, "stdout", akis):
            platform_.konsol_hazirla()
        akis.reconfigure.assert_not_called()


class WindowsYollari(unittest.TestCase):
    def ayikla(self, metin):
        with mock.patch.object(fotograf, "_YOL", fotograf._yol_deseni(True)):
            yol, kalan = fotograf.ayikla(metin)
        return yol and str(yol), kalan

    def test_surukle_birak(self):
        for yazilan, yol in (
            ("C:\\Users\\Ece\\cikti\\01-t5.png parkta", "C:\\Users\\Ece\\cikti\\01-t5.png"),
            ('"C:\\Users\\Ece Tan\\01-t5.png" parkta', "C:\\Users\\Ece Tan\\01-t5.png"),
            ("'D:\\a b\\x.jpg' parkta", "D:\\a b\\x.jpg"),
            ("\\\\sunucu\\pay\\x.png parkta", "\\\\sunucu\\pay\\x.png"),
        ):
            with self.subTest(yazilan):
                self.assertEqual(self.ayikla(yazilan), (str(Path(yol)), "parkta"))

    def test_yolsuz_cumle(self):
        metin = "kafe/pastane olsun, Ankara'da"
        self.assertEqual(self.ayikla(metin), (None, metin))


class Tasinabilirlik(unittest.TestCase):
    def test_unix_ve_mlx_modulleri_olmadan_yuklenir(self):
        adlar = [y.stem for y in sorted((GERCEK_KOK / "kod").glob("*.py"))]
        betik = (
            "import sys\n"
            "for ad in ('fcntl', 'termios', 'tty', 'readline', 'mlx', 'mflux'): sys.modules[ad] = None\n"
            f"sys.path.insert(0, {str(GERCEK_KOK / 'kod')!r})\n"
            f"for ad in {adlar!r}: __import__(ad)\n"
        )
        if sys.platform == "win32":  # stdlib'in kendisi msvcrt yolunu seçer
            betik = betik.replace("'fcntl', ", "")
        sonuc = subprocess.run([sys.executable, "-B", "-c", betik], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)

    def test_platform_disinda_unix_cagrisi_yok(self):
        yasak = re.compile(r"^\s*(?:import|from) (?:fcntl|termios|tty)\b|os\.nice\(|\[\"open\"", re.M)
        bulunan = [y.name for y in (GERCEK_KOK / "kod").rglob("*.py") if y.name not in ("platform_.py", "uret.py") and yasak.search(y.read_text(encoding="utf-8"))]
        self.assertEqual(bulunan, [])

    def test_kurulum_gereksinim_dosyalari_var(self):
        for betik in ("kur.sh", "kur.ps1"):
            adlar = re.findall(r"gereksinim[\w-]*\.txt", (GERCEK_KOK / betik).read_text(encoding="utf-8-sig"))
            self.assertTrue(adlar)
            for ad in adlar:
                self.assertTrue((GERCEK_KOK / ad).is_file(), ad)

    def test_kurulum_surumleri_ayni(self):
        desen = re.compile(r"indir (opencv/\S+) ([0-9a-f]{40}) (\S+)")
        bash = desen.findall((GERCEK_KOK / "kur.sh").read_text(encoding="utf-8"))
        windows = desen.findall((GERCEK_KOK / "kur.ps1").read_text(encoding="utf-8-sig"))
        self.assertEqual(len(bash), 2)
        self.assertEqual(bash, windows)


if __name__ == "__main__":
    unittest.main()
