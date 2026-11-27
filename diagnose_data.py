#!/usr/bin/env python3
"""
Hito 3 · Paso 1: diagnostico de los datos reales (que hay de verdad en cada fuente).

  python diagnose_data.py                   # revisa data/raw/ y data/processed/
  python diagnose_data.py --limit 5000      # mas mensajes por fuente (por defecto 3000)

Responde: (1) por que Nazario no aparece en el conjunto procesado, (2) que contiene la carpeta 'nigerian',
(3) de que anios es cada fuente, (4) si las palabras 'phishing' / 'sample' (y otras) delatan la fuente o la clase,
y en que parte del correo estan (encabezado o cuerpo).

Salida en consola (con ejemplos cortos, direcciones enmascaradas) y experiments/hito3/diagnostico_datos.json
(SOLO conteos: se puede subir). No guarda texto de correos.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from phishguard import dataprep as dp  # noqa: E402

# Mismas reglas de lectura que anonymize.py (include/exclude por fuente)
SPECS = {
    "spamassassin": dict(include=r"(easy_ham|hard_ham)", exclude=r"spam(?!assassin)"),
    "enron": dict(include=None, exclude=None),
    "nazario": dict(include=None, exclude=r"private"),
    "nigerian": dict(include=None, exclude=None),
}
KEYWORDS = ["phishing", "sample", "nigeria", "cialis", "viagra", "million", "dear friend", "click here",
            "paypal", "bank", "password", "verify"]
WATCH = ["phishing", "sample"]            # las que sospechamos que delatan la clase
YEAR_RE = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")


def mask(s: str) -> str:
    return dp.EMAIL_RE.sub("<email>", s)


def snippet(text: str, kw: str, width: int = 45) -> str:
    i = text.lower().find(kw)
    if i < 0:
        return ""
    return mask(text[max(0, i - width): i + len(kw) + width].replace("\n", " | "))


def raw_year(raw: bytes) -> str:
    head = raw.split(b"\n\n", 1)[0][:6000].decode("latin-1", errors="replace")
    m = re.search(r"^Date:(.*)$", head, re.M | re.I)
    y = YEAR_RE.search(m.group(1)) if m else None
    return y.group(1) if y else "sin_fecha"


def diagnose_raw(name: str, src_dir: pathlib.Path, limit: int) -> dict:
    spec = SPECS[name]
    files = [p for p in src_dir.rglob("*") if p.is_file()]
    info = {"archivos": len(files), "bytes_total": sum(p.stat().st_size for p in files),
            "ejemplos_nombres": sorted(p.name for p in files)[:8],
            "extensiones": dict(Counter(p.suffix.lower() or "(sin extension)" for p in files).most_common(6))}
    n, in_head, in_body, years = 0, Counter(), Counter(), Counter()
    ejemplos = defaultdict(list)
    try:
        for _, raw in dp.expand_messages((nm, rd()) for nm, rd in
                                         dp.iter_raw_messages(src_dir, spec["include"], spec["exclude"])):
            n += 1
            years[raw_year(raw)] += 1
            text = raw.decode("latin-1", errors="replace").replace("\r\n", "\n")
            head, _, body = text.partition("\n\n")
            hl, bl = head.lower(), body.lower()
            for k in KEYWORDS:
                in_head[k] += k in hl
                in_body[k] += k in bl
            for k in WATCH:
                if len(ejemplos[k]) < 4 and (k in hl or k in bl):
                    ejemplos[k].append(("encabezado" if k in hl else "cuerpo") + ": " + snippet(text, k))
            if n >= limit:
                break
    except Exception as e:  # noqa: BLE001
        info["error_lectura"] = f"{type(e).__name__}: {e}"
    info.update(mensajes_leidos=n,
                pct_en_encabezado={k: round(100 * in_head[k] / n, 1) for k in KEYWORDS} if n else {},
                pct_en_cuerpo={k: round(100 * in_body[k] / n, 1) for k in KEYWORDS} if n else {},
                anios=dict(sorted(years.items())))
    info["_ejemplos"] = dict(ejemplos)   # solo consola
    return info


def diagnose_processed(path: pathlib.Path) -> dict:
    df = dp.read_jsonl_gz(path)
    out = {"total": int(len(df)),
           "por_fuente_clase": {f"{s}|{l}": int(c) for (s, l), c in df.groupby(["source", "label"]).size().items()}}
    kw = {}
    for (s, l), g in df.groupby(["source", "label"]):
        low = g["text"].str.lower()
        kw[f"{s}|{l}"] = {k: round(float(100 * low.str.contains(k, regex=False).mean()), 1) for k in WATCH}
    out["pct_con_palabra_vigilada"] = kw
    out["_ejemplos"] = {k: [f"{r.source}: " + snippet(r.text, k)
                            for r in df[df["text"].str.lower().str.contains(k, regex=False)].head(4).itertuples()]
                        for k in WATCH}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--processed", default=str(ROOT / "data" / "processed"))
    ap.add_argument("--out", default=str(ROOT / "experiments" / "hito3"))
    ap.add_argument("--limit", type=int, default=3000, help="mensajes a leer por fuente")
    a = ap.parse_args()
    raw_dir, proc_dir, out_dir = pathlib.Path(a.raw), pathlib.Path(a.processed), pathlib.Path(a.out)
    result: dict = {"crudos": {}, "procesados": {}, "alertas": []}

    print("=== 1. DATOS CRUDOS ===")
    for name in SPECS:
        d = raw_dir / name
        if not d.exists():
            result["crudos"][name] = {"estado": "NO EXISTE la carpeta"}
            print(f"\n[{name}] NO EXISTE {d}")
            result["alertas"].append(f"{name}: no hay carpeta en data/raw/")
            continue
        r = diagnose_raw(name, d, a.limit)
        ej = r.pop("_ejemplos")
        result["crudos"][name] = r
        print(f"\n[{name}] {r['archivos']} archivos, {r['bytes_total']/1e6:.1f} MB, {r['mensajes_leidos']} mensajes leidos"
              f"{' (ERROR: ' + r['error_lectura'] + ')' if 'error_lectura' in r else ''}")
        print("  archivos de ejemplo:", ", ".join(r["ejemplos_nombres"]))
        print("  anios (cabecera Date):", r["anios"])
        for k in WATCH:
            h, b = r["pct_en_encabezado"].get(k, 0), r["pct_en_cuerpo"].get(k, 0)
            print(f"  '{k}': {h}% en encabezado, {b}% en cuerpo")
            for e in ej.get(k, [])[:3]:
                print("     ej:", e)
        if r["mensajes_leidos"] == 0:
            result["alertas"].append(f"{name}: 0 mensajes legibles (formato o filtro include/exclude)")

    print("\n=== 2. DATOS PROCESADOS ===")
    for fname in ("emails.jsonl.gz", "emails_dedup.jsonl.gz"):
        p = proc_dir / fname
        if not p.exists():
            print(f"\n[{fname}] no existe")
            continue
        r = diagnose_processed(p)
        ej = r.pop("_ejemplos")
        result["procesados"][fname] = r
        print(f"\n[{fname}] {r['total']} correos")
        for k, v in r["por_fuente_clase"].items():
            print(f"  {k}: {v} correos | % con palabras vigiladas: {r['pct_con_palabra_vigilada'][k]}")
        for k in WATCH:
            for e in ej[k][:3]:
                print(f"  ej '{k}':", e)
        if "nazario" not in {k.split('|')[0] for k in r["por_fuente_clase"]}:
            result["alertas"].append(f"{fname}: NO hay correos de nazario")
        for k, v in r["pct_con_palabra_vigilada"].items():
            if k.endswith("|1") and max(v.values()) > 50:
                result["alertas"].append(f"{fname}: {k} contiene palabras vigiladas en >50% de sus correos: {v}")

    print("\n=== 3. ALERTAS ===")
    for al in result["alertas"] or ["(ninguna)"]:
        print(" -", al)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "diagnostico_datos.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nGuardado: {out_dir / 'diagnostico_datos.json'} (solo conteos)")


if __name__ == "__main__":
    main()
