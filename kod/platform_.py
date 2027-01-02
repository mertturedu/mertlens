"""İşletim sistemine göre değişen her şey: GPU kilidi, bellek, uçbirim, dosya açma, yazı tipi, OpenCV yolları."""

import contextlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MAC = sys.platform == "darwin"
WINDOWS = sys.platform == "win32"

DOSYA_YONETICISI = "Finder" if MAC else "Explorer" if WINDOWS else "dosya yöneticisi"
BU_BILGISAYAR = "bu Mac'te" if MAC else "bu bilgisayarda"
OLLAMA_KURULUMU = "brew install ollama" if MAC else "https://ollama.com/download"
# %55 birleşik bellekli Mac için ölçüldü; ayrı ekran kartlı makinede sistem belleği için o kadarı beklemeyi bitirmez.
ASGARI_BOS_YUZDE = 55 if MAC else 20

MAC_YAZI_TIPI = "/System/Library/Fonts/Supplemental/Arial.ttf"
LINUX_YAZI_TIPLERI = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)


def kilitle(dosya):
    """Beklemeden özel kilit; başkası tutuyorsa False."""
    if WINDOWS:
        import msvcrt

        dosya.seek(0)
        try:
            msvcrt.locking(dosya.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return False
        return True
    import fcntl

    try:
        fcntl.flock(dosya, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


def birak(dosya):
    if WINDOWS:
        import msvcrt

        dosya.seek(0)
        with contextlib.suppress(OSError):  # kilit bizde değilse
            msvcrt.locking(dosya.fileno(), msvcrt.LK_UNLCK, 1)
        return
    import fcntl

    fcntl.flock(dosya, fcntl.LOCK_UN)


def kilit_kapat(dosya):
    # Windows kapatınca kilidi hemen bırakmayabilir; Unix'te kapatmak yeter.
    if WINDOWS:
        birak(dosya)
    dosya.close()


def bellek_durumu():
    """(baskı düzeyi, boş yüzde); 1 = baskı yok."""
    if MAC:
        baski = subprocess.check_output(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"], text=True)
        ozet = subprocess.check_output(["memory_pressure", "-Q"], text=True)
        bos = re.search(r"free percentage:\s*(\d+)%", ozet)
        return int(baski), int(bos.group(1))
    if WINDOWS:
        return _windows_bellek()
    return _linux_bellek()


def _linux_bellek():
    bilgi = {}
    for satir in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
        ad, _, deger = satir.partition(":")
        bilgi[ad] = int(deger.split()[0])
    baski = 1
    with contextlib.suppress(OSError):  # PSI her çekirdekte yok
        tam = re.search(r"^full avg10=([\d.]+)", Path("/proc/pressure/memory").read_text(encoding="ascii"), re.M)
        if tam and float(tam[1]) >= 10:
            baski = 2
    return baski, 100 * bilgi["MemAvailable"] // bilgi["MemTotal"]


def _windows_bellek():
    import ctypes

    class Durum(ctypes.Structure):
        _fields_ = [("boy", ctypes.c_uint32), ("yuk", ctypes.c_uint32)] + [
            (ad, ctypes.c_uint64) for ad in ("toplam", "bos", "t_sayfa", "b_sayfa", "t_sanal", "b_sanal", "b_ek")
        ]

    durum = Durum()
    durum.boy = ctypes.sizeof(Durum)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(durum)):
        raise OSError("Bellek durumu okunamadı.")
    return 1, 100 - int(durum.yuk)


def oncelik_dusur():
    if not WINDOWS:
        os.nice(10)
        return
    import ctypes

    cekirdek = ctypes.windll.kernel32
    cekirdek.GetCurrentProcess.restype = ctypes.c_void_p
    cekirdek.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    cekirdek.SetPriorityClass(cekirdek.GetCurrentProcess(), 0x4000)  # normalin altı


def ac(yol, uygulama=None):
    """Dosyayı ya da klasörü masaüstünde açar; açacak yer yoksa False. uygulama yalnız Mac'te geçerli."""
    if MAC:
        subprocess.run(["open", *(["-a", uygulama] if uygulama else []), str(yol)], check=False)
        return True
    try:
        if WINDOWS:
            os.startfile(str(yol))
            return True
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")) or not shutil.which("xdg-open"):
            return False
        subprocess.Popen(
            ["xdg-open", str(yol)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
        )
    except OSError:
        return False
    return True


def yazi_tipi():
    """Türkçe harfleri olan bir sistem yazı tipi; yoksa None."""
    if MAC:
        adaylar = (MAC_YAZI_TIPI,)
    elif WINDOWS:
        adaylar = (os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arial.ttf"),)
    else:
        adaylar = LINUX_YAZI_TIPLERI
    return next((a for a in adaylar if Path(a).exists()), None)


def resim_oku(yol):
    """cv2.imread; Windows'ta ASCII dışı yolları (C:\\Users\\Çağrı) açamadığı için baytlar ayrı okunur."""
    import cv2

    if not WINDOWS:
        return cv2.imread(str(yol))
    import numpy as np

    try:
        veri = np.fromfile(str(yol), np.uint8)
    except OSError:
        return None
    return cv2.imdecode(veri, cv2.IMREAD_COLOR) if veri.size else None


def resim_yaz(yol, resim):
    import cv2

    if not WINDOWS:
        return cv2.imwrite(str(yol), resim)
    tamam, veri = cv2.imencode(Path(yol).suffix, resim)
    if tamam:
        Path(yol).write_bytes(veri.tobytes())
    return tamam


@contextlib.contextmanager
def tus_kipi():
    """Tuşların Enter beklemeden okunduğu, imlecin gizlendiği kip."""
    if WINDOWS:
        sys.stdout.write("\033[?25l")
        try:
            yield None
        finally:
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()
        return
    import termios
    import tty

    fd = sys.stdin.fileno()
    eski = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd, termios.TCSANOW)
        sys.stdout.write("\033[?25l")
        yield fd
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, eski)
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


HARF_TUSLARI = {"k": "yukari", "j": "asagi", "h": "sol", "l": "sag", "q": "kacis"}


def tus(fd):
    if WINDOWS:
        return _windows_tus()
    import select

    ilk = os.read(fd, 1)
    if ilk == b"\x1b":
        devam = b""
        while len(devam) < 2 and select.select([fd], [], [], 0.05)[0]:
            devam += os.read(fd, 1)
        return {b"[A": "yukari", b"[B": "asagi", b"[C": "sag", b"[D": "sol"}.get(devam, "kacis")
    if ilk in (b"\r", b"\n"):
        return "gir"
    if not ilk:
        return "kacis"
    harf = ilk.decode("ascii", "ignore")
    return HARF_TUSLARI.get(harf, harf)


def _windows_tus():
    import msvcrt

    ilk = msvcrt.getwch()
    if ilk in ("\x00", "\xe0"):
        return {"H": "yukari", "P": "asagi", "M": "sag", "K": "sol"}.get(msvcrt.getwch(), "")
    if ilk == "\x03":
        raise KeyboardInterrupt
    if ilk in ("\r", "\n"):
        return "gir"
    if ilk == "\x1b":
        return "kacis"
    return HARF_TUSLARI.get(ilk, ilk)


def konsol_hazirla():
    """Windows: Türkçe ve simgeler UTF-8 yazılır, renk kodları açılır; alt süreçler de UTF-8 olur."""
    if not WINDOWS:
        return
    os.environ.setdefault("PYTHONUTF8", "1")
    for akis in (sys.stdin, sys.stdout, sys.stderr):
        if akis is not None and hasattr(akis, "reconfigure") and not akis.isatty():
            with contextlib.suppress(OSError, ValueError):
                akis.reconfigure(encoding="utf-8", errors="replace")
    import ctypes

    cekirdek = ctypes.windll.kernel32
    cekirdek.GetStdHandle.restype = ctypes.c_void_p
    for no in (-11, -12):  # stdout, stderr
        kol = ctypes.c_void_p(cekirdek.GetStdHandle(no))
        kip = ctypes.c_uint32()
        if cekirdek.GetConsoleMode(kol, ctypes.byref(kip)):
            cekirdek.SetConsoleMode(kol, kip.value | 0x0004)


konsol_hazirla()


_DIZILER = {
    "[A": "yukari", "[B": "asagi", "[C": "sag", "[D": "sol", "[H": "bas", "[F": "son", "OH": "bas", "OF": "son",
    "[1~": "bas", "[4~": "son", "[3~": "ileri_sil",
}
_DENETIM = {
    "\r": "gir", "\n": "gir", "\t": "sekme", "\x7f": "sil", "\x08": "sil", "\x01": "bas", "\x05": "son",
    "\x15": "satir_sil", "\x0b": "kalani_sil", "\x17": "sozcuk_sil",
}


def satir_tusu(fd):
    """Satır düzenleyicisi için bir tuş ya da bir harf."""
    if WINDOWS:
        return _windows_satir_tusu()
    import select

    def bayt():
        return os.read(fd, 1)

    def hazir():
        return bool(select.select([fd], [], [], 0.05)[0])

    ilk = bayt()
    if not ilk or ilk == b"\x04":
        return "bitti"
    if ilk == b"\x1b":
        dizi = ""
        while hazir():
            dizi += bayt().decode("latin-1")
            if len(dizi) > 1 and (dizi[-1].isalpha() or dizi[-1] == "~"):
                break
        return _DIZILER.get(dizi, "" if dizi else "kacis")
    boy = 4 if ilk >= b"\xf0" else 3 if ilk >= b"\xe0" else 2 if ilk >= b"\xc0" else 1
    while len(ilk) < boy:
        ilk += bayt()
    harf = ilk.decode("utf-8", "replace")
    return _DENETIM.get(harf, harf)


def _windows_satir_tusu():
    import msvcrt

    ilk = msvcrt.getwch()
    if ilk in ("\x00", "\xe0"):
        return {"H": "yukari", "P": "asagi", "M": "sag", "K": "sol", "G": "bas", "O": "son", "S": "ileri_sil"}.get(msvcrt.getwch(), "")
    if ilk == "\x03":
        raise KeyboardInterrupt
    if ilk in ("\x04", "\x1a"):
        return "bitti"
    return "kacis" if ilk == "\x1b" else _DENETIM.get(ilk, ilk)


@contextlib.contextmanager
def satir_kipi():
    """İmleci gizlemeden, Enter beklemeden okuma."""
    if WINDOWS:
        yield None
        return
    import termios
    import tty

    fd = sys.stdin.fileno()
    eski = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd, termios.TCSADRAIN)
        yield fd
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, eski)
