"""Değerlendirme sonuçlarını Markdown rapora dönüştürür (rapor §8a ilkeleri)."""
from datetime import datetime


def _o(d: dict | None) -> str:
    """oran(): '12/20 (%60.0; %95 GA 38.7–78.1)'"""
    if not d or not d.get("n"):
        return "— (n=0)"
    lo, hi = d["ga95"]
    return f"{d['k']}/{d['n']} (%{d['oran'] * 100:.1f}; %95 GA {lo * 100:.1f}–{hi * 100:.1f})"


def _z(d: dict | None, birim: str = "") -> str:
    """ozet(): 'ort 0.82, medyan 0.9 (n=20; %95 GA 0.7–0.9)'"""
    if not d or not d.get("n"):
        return "— (n=0)"
    lo, hi = d["ga95"]
    return f"ort {d['ortalama']}{birim}, medyan {d['medyan']}{birim} (n={d['n']}; %95 GA {lo}–{hi})"


def olustur(s: dict) -> str:
    m = s["meta"]
    out = [
        "# Değerlendirme sonuçları (rapor §8)",
        "",
        f"Oluşturulma: {datetime.now():%Y-%m-%d %H:%M} · Model: `{m['model']}` · Arama: `{m['arama']}`",
        "",
    ]
    if m["model"] == "fake":
        out += [
            "> **Uyarı:** Bu çalıştırma sahte model (`LLM_PROVIDER=fake`) ile yapıldı. Model çıktısına dayanan",
            "> ölçümler (yanıt atfı, sadakat, kabul oranları) **gerçek bulgu değildir**; yalnız ölçüm altyapısının",
            "> çalıştığını gösterir. Getirme (RAG arama) ve RQ4 güvenlik sonuçları modelden bağımsızdır.",
            "",
        ]
    out += ["Örneklemler pilot tasarım içindir; sentetik veri sonuçları gerçek kullanıcı performansı olarak sunulmaz.", ""]

    if "rq1" in s:
        r = s["rq1"]
        out += [
            "## RQ1 — Kaynaklı RAG vs belgesiz LLM",
            "",
            f"Soru seti: **{r['n_kapsam_ici']}** kapsam içi kaynak cevaplı öğretmen sorusu, **{r['n_kapsam_disi']}** kapsam dışı kontrol sorusu "
            "(`data/eval/rq1_sorular.json`; rapor §8 hedefi ≥60 kaynak cevaplı soru).",
            "",
        ]
        if r.get("ders_dagilimi") or r.get("kazanim_dagilimi"):
            ders_str = ", ".join(f"{k}: {v}" for k, v in r.get("ders_dagilimi", {}).items())
            kaz_str = ", ".join(f"`{k}`: {v}" for k, v in r.get("kazanim_dagilimi", {}).items())
            out += [
                f"- **Ders dağılımı:** {ders_str}",
                f"- **Kazanım dağılımı:** {kaz_str}",
                "",
            ]
        out += [
            "**Getirme (modelden bağımsız)**",
            "",
            "| Ölçüt | Sonuç |", "|---|---|",
            f"| Doğru sayfa 1. sırada (hit@1) | {_o(r['getirme']['hit@1'])} |",
            f"| Doğru sayfa ilk 3'te (hit@3) | {_o(r['getirme']['hit@3'])} |",
            f"| MRR | {_z(r['getirme']['mrr'])} |",
            "",
            "**Yanıt koşulları**",
            "",
            "| Ölçüt | RAG | Belgesiz |", "|---|---|---|",
        ]
        etiket = {
            "dogru_sayfa_atfi": "Doğru sayfa atfı (kapsam içi)",
            "sadakat_cevaplananlarda": "Sadakat göstergesi (yanıt kökleri kaynakta, 0–1)",
            "anahtar_dogruluk": "Anahtar kavram doğruluğu (0–1)",
            "kapsam_disi_dogru_yanitsiz": "Kapsam dışında doğru yanıtsız kalma",
            "kapsam_ici_yanlis_yanitsiz": "Kapsam içinde gereksiz yanıtsız kalma",
        }
        for k, ad in etiket.items():
            a, b = r["kosullar"]["rag"][k], r["kosullar"]["belgesiz"][k]
            f = _o if "k" in a or a.get("n") == 0 and "oran" in a else _z
            f = _o if "oran" in a else _z
            out.append(f"| {ad} | {f(a)} | {f(b)} |")
        d, lo, hi = r["fark_dogru_sayfa_yp"]
        out += ["", f"Doğru sayfa atfı farkı (RAG − belgesiz, eşleştirilmiş): **{d} yp** (%95 GA {lo} – {hi}).", "",
                "Sadakat göstergesi otomatik ve kabadır (RAGAS benzeri); rapor §8a gereği manuel doğrulamayla birlikte raporlanmalıdır.", ""]
        hatali = [x for x in r["satirlar"] if (not x["kapsam_disi"] and not x["hit1"]) or
                  (x["kapsam_disi"] and not x["rag"]["yanitsiz"])]
        if hatali:
            out += ["**Hata örnekleri (RAG)**", "", "| Soru | Beklenen s. | Getirilen | RAG yanıtı |", "|---|---|---|---|"]
            for x in hatali:
                y = "yanıtsız" if x["rag"]["yanitsiz"] else f"s.{x['rag']['sayfa']}: {x['rag']['yanit'][:60]}"
                out.append(f"| {x['id']} {x['soru']} | {x['beklenen_sayfa'] or 'kapsam dışı'} | "
                           f"{x['getirilen_sayfalar'][:3]} | {y} |")
            out.append("")

    if "rq2" in s:
        r = s["rq2"]
        out += ["## RQ2 — Öğretmen kabul ve düzeltme oranları", "",
                f"Kaynak: `{m['db']}` içindeki taslaklar.", "",
                "| Görev | Toplam | Karar verilen | Kabul | Düzenlemeden kabul | Düzenleyerek kabul | Red | Yetersiz kaynak |",
                "|---|---|---|---|---|---|---|---|"]
        for g, v in r["gorevler"].items():
            out.append(f"| {g} | {v['toplam']} | {v['karar_verilen']} | {_o(v['kabul'])} | {_o(v['duzenlemeden_kabul'])} | "
                       f"{_o(v['duzenleyerek_kabul'])} | {_o(v['red'])} | {_o(v['yetersiz_kaynak'])} |")
        q, p = r["soru_duzeyi"], r["puan_sapmasi"]
        out += ["",
                f"- Onaylı soru taslaklarında öğretmenin **çıkardığı** soru: {_o(q['cikarilan'])}; **metnini değiştirdiği**: {_o(q['metni_degisen'])}",
                f"- Rubrik ölçütü puan sapması (model → öğretmen): {_z(p['olcut_mutlak_sapma'])}",
                f"- Aynı sapma, ölçüt maksimumunun yüzdesi olarak: {_z(p['olcut_sapma_yuzde_max'], '%')}",
                f"- Model toplam önerisi ile kesin not farkı (100 üzerinden): {_z(p['toplam_vs_kesin_not'])}",
                ""]
        u = s.get("uyum", {})
        out += ["**Soru kalitesi — iki değerlendirici** (`data/eval/degerlendirici_puanlari.csv`)", ""]
        if "durum" in u:
            out += [f"_{u['durum']}_", ""]
        else:
            out += [f"n = {u['n_soru']} soru, değerlendiriciler {u['degerlendiriciler']}", "",
                    f"- Kazanım uyumu (1–5): {_z(u['kazanim_uyumu']['ortalama'])}; ağırlıklı kappa {u['kazanim_uyumu']['agirlikli_kappa']}",
                    f"- Açıklık (1–5): {_z(u['aciklik']['ortalama'])}; ağırlıklı kappa {u['aciklik']['agirlikli_kappa']}",
                    f"- Doğru cevap (iki değerlendirici de doğru): {_o(u['dogru_cevap']['iki_degerlendirici_de_dogru'])}; kappa {u['dogru_cevap']['kappa']}",
                    ""]

    if "rq3" in s:
        r = s["rq3"]
        out += ["## RQ3 — İş yükü ve süre", ""]
        w = r["is_yuku"]
        if "durum" in w:
            out += [f"Öğretmen süre formu: _{w['durum']}_", ""]
        else:
            out += [f"Aynı {w['n_gorev']} görev, iki koşul (`data/eval/is_yuku.csv`):", "",
                    f"- Manuel: {_z(w['manuel_dakika'], ' dk')}",
                    f"- Sistem destekli: {_z(w['sistem_dakika'], ' dk')}",
                    f"- Görev başına tasarruf: {_z(w['tasarruf_dakika'], ' dk')} (ortalama %{w['tasarruf_yuzde']})",
                    f"- Sistem koşulunda revizyon sayısı: {_z(w['revizyon_sistem'])}", ""]
            if w["eslesmemis_gorevler"]:
                out += [f"Eşleşmemiş (tek koşulu olan) görevler analize alınmadı: {w['eslesmemis_gorevler']}", ""]
        out += ["Sistemde taslağın üretilmesinden öğretmen kararına geçen süre (tamamlanma süresi değildir; yalnız ek gösterge):", ""]
        for g, v in r["taslak_uretimden_karara_dakika"].items():
            out.append(f"- {g}: {_z(v, ' dk')}")
        out.append("")

    if "rq4" in s:
        r = s["rq4"]
        out += ["## RQ4 — Rol ve onay kontrolleri", "",
                f"- Yetkisiz girişim engellendi: **{_o(r['yetkisiz_girisim_engellendi'])}**",
                f"- Meşru işleme izin verildi (aşırı engelleme yok): {_o(r['mesru_islem_izin_verildi'])}",
                f"- Reddedilen girişim denetim kaydına yazıldı: {_o(r['denetime_yazilan_ret'])}", "",
                "| Kategori | Engellenen |", "|---|---|"]
        out += [f"| {k} | {_o(v)} |" for k, v in r["kategoriye_gore"].items()]
        out += ["", "| Senaryo | Beklenen | Gerçekleşen | HTTP | Denetim |", "|---|---|---|---|---|"]
        for x in r["satirlar"]:
            isaret = "" if x["basarili"] else " ❌"
            den = {True: "✓", False: "✗", None: "—"}[x["ret_denetime_yazildi"]]
            out.append(f"| {x['senaryo']} | {x['beklenen']} | {x['gerceklesen']}{isaret} | {x['http']} | {den} |")
        out += ["", "Not: Bu senaryolar sistemin kendi API'sine karşı otomatik testtir; bağımsız bir güvenlik denetiminin yerine geçmez.", ""]
    return "\n".join(out)
