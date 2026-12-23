"""PDF içe alma: sayfa/ders etiketleri korunur ve Türkçe font/kodlama bozulmaları onarılır (rapor §6a)."""
import hashlib
import io
import math
import re
import unicodedata
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.generic import DecodedStreamObject, NameObject

from app.rag.metin import cumleler

_LIGATURLER = str.maketrans({
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
})
_CP1254_LATIN1 = str.maketrans({
    "þ": "ş", "Þ": "Ş",
    "ð": "ğ", "Ð": "Ğ",
    "ý": "ı", "Ý": "İ",
})


@dataclass
class PasajTaslagi:
    sayfa: int
    sira: int
    metin: str


def dosya_ozeti(veri: bytes) -> str:
    return hashlib.sha256(veri).hexdigest()


def turkce_metin_onar(metin: str) -> str:
    """PDF'lerden çıkan ayrık aksan, ligatür, CP1254 mojibake ve bozuk 'i' (!) karakterlerini onarır."""
    if not metin:
        return ""
    metin = metin.translate(_LIGATURLER)
    # Ayrık nokta işaretleri (LaTeX / macOS PDF): i + U+0307 -> i, I + U+0307 -> İ
    metin = metin.replace("i\u0307", "i").replace("I\u0307", "İ")
    metin = unicodedata.normalize("NFC", metin)
    # Eski Windows-1254 kodlaması Latin-1 olarak okunmuşsa (þ, ð, ý)
    if any(c in metin for c in "þðÞÐ"):
        metin = metin.translate(_CP1254_LATIN1)
    # Bazı Canva/Quartz PDF'lerinde eşlenmemiş 'i.trk' glifi kelime içinde veya başında '!' olarak düşer
    metin = re.sub(r"(?<=[A-Za-zÇĞİÖŞÜçğıöşü])!(?=[A-Za-zÇĞİÖŞÜçğıöşü])", "i", metin)
    metin = re.sub(r"(?<![A-Za-zÇĞİÖŞÜçğıöşü])!(?=[çğıöşüa-z]{2,})", "i", metin)
    metin = re.sub(r"(?<=[bcçdfgğhjklmnprsştvyzBCÇDFGĞHJKLMNPRSŞTVYZ])!(?=\s|$|[.,;:])", "i", metin)
    # Noktalama düşmüş cümle birleşmelerini ayır ("çıkarBuna" -> "çıkar Buna", "Kuvvetİ" korunur)
    metin = re.sub(r"([a-zçğıöşü])([A-ZÇĞİÖŞÜ][a-zçğıöşü])", r"\1 \2", metin)
    return metin


def _tounicode_onar(page) -> None:
    """macOS Quartz / Canva Türkçe alt-küme fontlarında eksik <21> -> 'i' (U+0069) eşlemesini tamamlar."""
    res = page.get("/Resources")
    if not res:
        return
    fonts = res.get_object().get("/Font")
    if not fonts:
        return
    fonts = fonts.get_object()
    for k in list(fonts.keys()):
        try:
            f = fonts[k].get_object()
            if "/ToUnicode" in f and "/Encoding" not in f:
                cmap = f["/ToUnicode"].get_object().get_data().decode("latin1", "ignore")
                if "/Adobe-Identity-UCS" in cmap and "<21>" not in cmap.lower():
                    ek = "\n1 beginbfchar\n<21> <0069>\nendbfchar\n"
                    yeni = DecodedStreamObject()
                    yeni.set_data(cmap.replace("endcmap", ek + "endcmap", 1).encode("latin1"))
                    f[NameObject("/ToUnicode")] = yeni
        except Exception:
            continue


def _cid_genislikleri(w_arr) -> dict[int, float]:
    sonuc: dict[int, float] = {}
    i, n = 0, len(w_arr)
    while i < n:
        c1 = int(w_arr[i])
        sonraki = w_arr[i + 1].get_object() if hasattr(w_arr[i + 1], "get_object") else w_arr[i + 1]
        if isinstance(sonraki, list):
            for idx, deger in enumerate(sonraki):
                sonuc[c1 + idx] = float(deger)
            i += 2
        else:
            c2 = int(sonraki)
            deger = float(w_arr[i + 2])
            for cid in range(c1, c2 + 1):
                sonuc[cid] = deger
            i += 3
    return sonuc


def _font_bilgisi(fdict) -> tuple[str, dict[str, int], float, dict[int, float]]:
    if not fdict:
        return "unicode", {}, 520.0, {}
    obj = fdict.get_object() if hasattr(fdict, "get_object") else fdict
    enc = obj.get("/Encoding")
    mod = "mac_roman" if enc == "/MacRomanEncoding" else ("cp1252" if enc == "/WinAnsiEncoding" else "unicode")
    ters_harita: dict[str, int] = {}
    if "/ToUnicode" in obj:
        try:
            cmap = obj["/ToUnicode"].get_object().get_data().decode("latin1", "ignore")
            for b_s, b_e, u_h in re.findall(
                r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>",
                "\n".join(re.findall(r"beginbfrange(.*?)endbfrange", cmap, re.S)),
            ):
                bs, be, us = int(b_s, 16), int(b_e, 16), int(u_h, 16)
                for off in range(be - bs + 1):
                    ters_harita[chr(us + off)] = bs + off
            for b_h, u_h in re.findall(
                r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>",
                "\n".join(re.findall(r"beginbfchar(.*?)endbfchar", cmap, re.S)),
            ):
                ters_harita[chr(int(u_h, 16))] = int(b_h, 16)
        except Exception:
            pass

    genislikler: dict[int, float] = {}
    if "/Widths" in obj:
        ilk = int(obj.get("/FirstChar", 0))
        for idx, w in enumerate(obj["/Widths"]):
            fw = float(w)
            if fw > 0:
                genislikler[ilk + idx] = fw
    elif "/DescendantFonts" in obj:
        try:
            df = obj["/DescendantFonts"][0].get_object()
            if "/W" in df:
                genislikler = _cid_genislikleri(df["/W"].get_object())
        except Exception:
            pass
    ort = (sum(genislikler.values()) / len(genislikler)) if genislikler else 520.0
    return mod, ters_harita, ort, genislikler


def _harf_genisligi(ch: str, mod: str, ters_harita: dict[str, int], ort: float, genislikler: dict[int, float]) -> float:
    kod = ters_harita.get(ch)
    if kod is None and mod in ("mac_roman", "cp1252"):
        try:
            b = ch.encode(mod)
            if len(b) == 1:
                kod = b[0]
        except Exception:
            pass
    if kod is None:
        kod = ord(ch)
    if kod in genislikler:
        return genislikler[kod]
    return 270.0 if ch in "iıIl!.,;: " else ort


def _sayfa_metni_cikar(page) -> str:
    _tounicode_onar(page)
    parcalar: list[tuple[float, float, float, float, int, str]] = []
    font_onbellek: dict[int, tuple[str, dict[str, int], float, dict[int, float]]] = {}

    def ziyaretci(metin, cm, tm, fdict, fsize):
        if not metin:
            return
        t = metin.strip("\r\n")
        if not t:
            return
        fid = id(fdict) if fdict is not None else 0
        if fid not in font_onbellek:
            font_onbellek[fid] = _font_bilgisi(fdict)
        mod, ters_harita, ort, genislikler = font_onbellek[fid]
        m0 = tm[0] * cm[0] + tm[1] * cm[2]
        m1 = tm[0] * cm[1] + tm[1] * cm[3]
        m2 = tm[2] * cm[0] + tm[3] * cm[2]
        m3 = tm[2] * cm[1] + tm[3] * cm[3]
        mx = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
        my = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
        olcek_x = math.hypot(m0, m1) or 1.0
        olcek_y = math.hypot(m2, m3) or 1.0
        etkin_boyut = (fsize * olcek_y) if fsize else olcek_y
        w_1000 = sum(_harf_genisligi(ch, mod, ters_harita, ort, genislikler) for ch in t)
        w_px = (w_1000 / 1000.0) * (fsize or 1.0) * olcek_x
        parcalar.append((mx, my, w_px, etkin_boyut, fid, t))

    try:
        page.extract_text(visitor_text=ziyaretci)
    except Exception:
        return turkce_metin_onar((page.extract_text() or "").strip())

    if not parcalar:
        return turkce_metin_onar((page.extract_text() or "").strip())

    cikti = [parcalar[0][5]]
    px, py, pw, pboyut, pfid, _ = parcalar[0]
    for x, y, w, boyut, fid, t in parcalar[1:]:
        ref = max(boyut, pboyut, 8.0)
        dy = abs(y - py)
        dx = x - (px + pw)
        if dy > ref * 0.65:
            cikti.append("\n" + t)
        else:
            # Aynı fonttaki ayrı BT..ET blokları kelime sınırıdır; Türkçe alt-küme font geçişinde eşik yüksektir
            esik = ref * (0.045 if fid == pfid else 0.23)
            if dx > esik and not cikti[-1].endswith(" ") and not t.startswith(" "):
                cikti.append(" " + t)
            else:
                cikti.append(t)
        px, py, pw, pboyut, pfid = x, y, w, boyut, fid

    return turkce_metin_onar("".join(cikti)).strip()


def pdf_sayfalari(veri: bytes) -> list[str]:
    reader = PdfReader(io.BytesIO(veri))
    return [_sayfa_metni_cikar(p) for p in reader.pages]


def pasajlara_bol(
    sayfalar: list[str], max_karakter: int = 900, ortusme_cumle: int = 1
) -> list[PasajTaslagi]:
    """Her sayfayı cümle sınırlarında, sayfa numarasını ve bağlam sürekliliğini koruyarak parçalar."""
    pasajlar: list[PasajTaslagi] = []
    for no, metin in enumerate(sayfalar, start=1):
        if not metin.strip():
            continue
        parca_cumleler: list[str] = []
        sira = 0
        for cumle in cumleler(metin):
            aday = " ".join([*parca_cumleler, cumle])
            if parca_cumleler and len(aday) > max_karakter:
                pasajlar.append(PasajTaslagi(no, sira, " ".join(parca_cumleler)))
                sira += 1
                tasinan = parca_cumleler[-ortusme_cumle:] if ortusme_cumle > 0 else []
                tasinan_metin = " ".join(tasinan)
                if (
                    tasinan
                    and len(tasinan_metin) <= int(max_karakter * 0.65)
                    and len(tasinan_metin) + 1 + len(cumle) <= max_karakter
                ):
                    parca_cumleler = [*tasinan, cumle]
                else:
                    parca_cumleler = [cumle]
            else:
                parca_cumleler.append(cumle)
        if parca_cumleler:
            pasajlar.append(PasajTaslagi(no, sira, " ".join(parca_cumleler)))
    return pasajlar


def bos_sayfalar(sayfalar: list[str]) -> list[int]:
    """Metin çıkarılamayan (taranmış olabilecek) sayfalar: OCR gerektirir."""
    return [i for i, s in enumerate(sayfalar, start=1) if not s.strip()]
