"""Vektör / arama deposu.

- YerelDepo: veritabanındaki Pasaj tablosunda BM25. Ek servis gerektirmez, varsayılan.
- ChromaDepo: ChromaDB + gömme modeli (rapor §4 Veri katmanı).

İki depo da aynı `Bulgu` listesini döndürür; ajanlar hangisinin kullanıldığını bilmez.
Kaynak silinir veya yeni sürüm gelirse eski vektör kayıtları silinir (rapor §6a, §9).
"""
import math
from collections import Counter
from dataclasses import asdict, dataclass

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import DersBelgesi, Pasaj
from app.rag.metin import tokenler


@dataclass
class Bulgu:
    pasaj_id: int
    belge_id: int
    dosya_adi: str
    sayfa: int
    surum: int
    metin: str
    skor: float
    kapsam: float  # sorgu köklerinin pasajda geçen oranı (0-1)

    def kaynak(self) -> dict:
        d = asdict(self)
        d.pop("metin")
        d.pop("skor")
        d.pop("kapsam")
        return d


def _kapsam(sorgu_tok: set[str], metin: str) -> float:
    if not sorgu_tok:
        return 0.0
    return len(sorgu_tok & set(tokenler(metin))) / len(sorgu_tok)


class YerelDepo:
    def __init__(self, db: Session):
        self.db = db

    def ekle(self, pasajlar: list[Pasaj], dosya_adi: str) -> None:
        pass  # Pasaj tablosu zaten depodur

    def sil(self, belge_id: int) -> None:
        pass  # pasif belgeler aramada filtrelenir, silinen belgenin pasajları cascade ile gider

    def ara(self, sorgu: str, ders_id: int, k: int = 5) -> list[Bulgu]:
        satirlar = (
            self.db.query(Pasaj, DersBelgesi.dosya_adi)
            .join(DersBelgesi, DersBelgesi.id == Pasaj.belge_id)
            .filter(Pasaj.ders_id == ders_id, DersBelgesi.aktif.is_(True))
            .all()
        )
        if not satirlar:
            return []
        sorgu_tok = tokenler(sorgu)
        belgeler = [Counter(tokenler(p.metin)) for p, _ in satirlar]
        n = len(belgeler)
        ort_uzunluk = sum(sum(b.values()) for b in belgeler) / n or 1
        df = Counter(t for b in belgeler for t in set(b))
        k1, b_ = 1.5, 0.75

        sonuc: list[Bulgu] = []
        for (pasaj, dosya_adi), tf in zip(satirlar, belgeler):
            uzunluk = sum(tf.values())
            skor = 0.0
            for t in sorgu_tok:
                if t not in tf:
                    continue
                idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
                skor += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b_ + b_ * uzunluk / ort_uzunluk))
            if skor > 0:
                sonuc.append(
                    Bulgu(pasaj.id, pasaj.belge_id, dosya_adi, pasaj.sayfa, pasaj.surum,
                          pasaj.metin, round(skor, 4), round(_kapsam(set(sorgu_tok), pasaj.metin), 3))
                )
        sonuc.sort(key=lambda b: b.skor, reverse=True)
        return sonuc[:k]


class ChromaDepo:
    KOLEKSIYON = "ders_materyali"

    def __init__(self):
        import chromadb

        from app.llm.embedding import gomme

        self._gomme = gomme
        client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
        self.col = client.get_or_create_collection(self.KOLEKSIYON, metadata={"hnsw:space": "cosine"})

    def ekle(self, pasajlar: list[Pasaj], dosya_adi: str) -> None:
        if not pasajlar:
            return
        self.col.add(
            ids=[str(p.id) for p in pasajlar],
            documents=[p.metin for p in pasajlar],
            embeddings=self._gomme([p.metin for p in pasajlar]),
            metadatas=[
                {"belge_id": p.belge_id, "ders_id": p.ders_id, "sayfa": p.sayfa,
                 "surum": p.surum, "dosya_adi": dosya_adi}
                for p in pasajlar
            ],
        )

    def sil(self, belge_id: int) -> None:
        self.col.delete(where={"belge_id": belge_id})

    def ara(self, sorgu: str, ders_id: int, k: int = 5) -> list[Bulgu]:
        mevcut = self.col.get(where={"ders_id": ders_id}, include=[])
        toplam = len(mevcut.get("ids") or [])
        if toplam == 0:
            return []
        res = self.col.query(
            query_embeddings=self._gomme([sorgu]),
            n_results=min(k, toplam),
            where={"ders_id": ders_id},
        )
        if not res.get("ids") or not res["ids"][0]:
            return []
        sorgu_tok = set(tokenler(sorgu))
        bulgular: list[Bulgu] = []
        for i, doc, m, dist in zip(
            res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]
        ):
            benzerlik = max(0.0, round(1 - dist, 4))
            sozcuk_kapsami = _kapsam(sorgu_tok, doc)
            # Anlamsal vektör benzerliği yüksekse (cosine >= 0.55) eşanlamlı eşleşmeleri dışlama
            etkin_kapsam = max(sozcuk_kapsami, round(benzerlik, 3) if benzerlik >= 0.55 else 0.0)
            bulgular.append(
                Bulgu(int(i), m["belge_id"], m["dosya_adi"], m["sayfa"], m["surum"], doc,
                      benzerlik, round(etkin_kapsam, 3))
            )
        return bulgular


def depo(db: Session):
    return ChromaDepo() if settings.vector_store == "chroma" else YerelDepo(db)
