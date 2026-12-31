
import gzip, os, re, unicodedata, urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
from datetime import datetime, timedelta, timezone

p = "https://"
gh = p + "raw.githubusercontent." + "com/"
epgsh = p + "epgshare01." + "online/epgshare01/"
opn = p + "www.open-epg." + "com/files/"

M3U_URL = os.environ["M3U_URL"]
EPG_URLS = [
    gh + "davidmuma/EPG_dobleM/refs/heads/master/guiafanart_color2.xml.gz",
    gh + "davidmuma/EPG_dobleM/master/guiaiptv.xml",
    gh + "EPGgo/PlayTV/refs/heads/main/grupoiptvlatino.xml",
    p + "puticastillo.github." + "io/EPGCL/vilma/public/guia-de-programacion.xml",
    gh + "matthuisman/i.mjh.nz/master/PlutoTV/ar.xml",
    epgsh + "epg_ripper_CL1.xml.gz",
    epgsh + "epg_ripper_ES1.xml.gz",
    epgsh + "epg_ripper_PA1.xml.gz",
    epgsh + "epg_ripper_RAKUTEN1.xml.gz",
    opn + "guatemala.xml.gz",
    opn + "mexico.xml.gz",
    opn + "chile.xml.gz",
    opn + "spain.xml.gz",
    opn + "elsalvador.xml.gz",
    opn + "honduras.xml.gz",
    opn + "argentina.xml.gz",
    opn + "unitedstates.xml.gz",
    opn + "panama.xml.gz",
    opn + "peru.xml.gz",
    opn + "paraguay.xml.gz",
    opn + "unitedkingdom.xml.gz",
    epgsh + "epg_ripper_ALL_SOURCES1.xml.gz"
]

TEMP_FILE = "temp_epg"
OUTPUT_GZ = "epg_recortado.xml.gz"
PAISES = {
    "gt","mx","us","co","ar","cl","pe","ec","ve","uy","py",
    "bo","cr","pa","sv","hn","ni","do","pr","es","lat","la","uk","gb"
}

ALIAS = {
    "canal5mexico": "canal5", "xhgc": "canal5",
    "azteca7": "azteca7", "xhimtdt": "azteca7",
    "aztecauno": "aztecauno", "xhdf": "aztecauno",
    "tvaztecaguate": "aztecaguate",
    "amasplus": "amas", "amasguate": "amas",
    "canalnu9ve": "nu9ve", "canal9": "nu9ve",
    "canal6multimedios": "multimedios",
    "imagentv": "imagentelevision",
    "canal4elsalvador": "canal4", "tcs4": "canal4",
    "teleticacanal7": "teletica",
    "telemetropanama": "telemetro", "tvnchile": "tvn",
    "distritocomedia": "distritocomedia",
    "laligaporm": "laligatvporm",
    "ligadecampeonesporm": "ligadecampeonesporm",
    "deportesporm": "deportesporm", "vamosporm": "vamosporm",
    "espn4centroamerica": "espn4",
    "tudnmexico": "tudn", "tudnusa": "tudn",
    "foxsportsargentina": "foxsports",
    "tntsports": "tntsportspremium",
    "tvcdeporte": "tvcdeportes", "tdp": "teledeporte",
    "la1espana": "la1", "la2espana": "la2",
    "historychannel": "history", "historyenespanol": "history",
    "natgeoespana": "natgeo", "discoverychannel": "discovery",
    "amcusa": "amc", "esquirreldos": "squirrel2",
    "esquirrel": "squirrel", "tcmespana": "tcm", "tcmusa": "tcm",
    "abc": "wabc", "nbc": "wnbc", "cbs": "wcbs",
    "fox11losangeles": "kttv", "hallmarkchannel": "hallmark",
    "fxmoviechannel": "fxm", "tntusa": "tnt",
    "paramountnetwork": "paramount", "aeusa": "ae",
    "nforotv": "forotv", "rtnewsespanol": "rtespanol",
    "france24enespanol": "france24",
    "euronewsenespanol": "euronews"
}

NO_ESP = re.compile(
    r"[\u0400-\u04FF\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF"
    r"\u3040-\u30FF\u4E00-\u9FFFğışĞİŞűőŰŐîÎăĂșȘțȚčČćĆžŽšŠđĐëË]"
)
EXT = re.compile(
    r"\b(Raumschiff|Nachrichten|Mirmengjes|Emision|"
    r"Lajme|Dugovanje|svoj|zivotno|godina)\b", re.I
)
CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

def sano(s):
    return escape(CTRL.sub("", s or "").strip())

def es_valido(t1, t2):
    txt = f"{t1} {t2}"
    return not (NO_ESP.search(txt) or EXT.search(txt))

def limpiar(t):
    n = unicodedata.normalize("NFD", t)
    t = "".join(c for c in n if unicodedata.category(c) != "Mn")
    t = t.lower().strip().replace("+", "plus")
    t = re.sub(r"\.?\s*id\.?$", "", t)
    t = re.sub(
        r"\b(fhd|uhd|hd|sd|4k|tv|latino|lat|espanol|"
        r"channel|guate|guatemala)\b", "", t
    )
    t = re.sub(r"[^a-z0-9]", "", t)
    return ALIAS.get(t, t)

ahora = datetime.now(timezone.utc)
f_min = (ahora - timedelta(hours=12)).strftime("%Y%m%d%H%M%S")
f_max = (ahora + timedelta(hours=48)).strftime("%Y%m%d%H%M%S")

mapa_m3u = {}
req0 = urllib.request.Request(
    M3U_URL, headers={"User-Agent": "Mozilla/5.0"}
)
m3u = urllib.request.urlopen(req0, timeout=60).read().decode(
    "utf-8", errors="ignore"
)
for line in m3u.splitlines():
    if line.startswith("#EXTINF"):
        m = re.search(r'tvg-id="([^"]+)"', line, re.I)
        tid = m.group(1).strip() if m else ""
        nom = line.split(",", 1)[1].strip() if "," in line else ""
        if tid:
            for k in (limpiar(tid), limpiar(nom)):
                if len(k) >= 2:
                    mapa_m3u[k] = tid
print(f"Claves M3U: {len(mapa_m3u)}")

ids = set()
total_progs = 0
with gzip.open(OUTPUT_GZ, "wt", encoding="utf-8") as f_out:
    f_out.write('<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
    for idx, url in enumerate(EPG_URLS):
        try:
            print(f"[{idx+1}/{len(EPG_URLS)}] {url}")
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req, timeout=180) as r:
                with open(TEMP_FILE, "wb") as o:
                    o.write(r.read())
            if url.endswith(".gz"):
                f_in = gzip.open(TEMP_FILE, "rb")
            else:
                f_in = open(TEMP_FILE, "rb")
            mf, c_xml, p_xml = {}, {}, {}
            es_all = "ALL_SOURCES" in url
            with f_in:
                for _, el in ET.iterparse(f_in, events=("end",)):
                    if el.tag == "channel":
                        cid = (el.attrib.get("id") or "").strip()
                        suf = cid.rsplit(".", 1)[-1].lower() if "." in cid else ""
                        if es_all and suf and suf not in PAISES:
                            el.clear()
                            continue
                        b_id = cid.split(".")[0]
                        dest = mapa_m3u.get(limpiar(b_id)) or mapa_m3u.get(limpiar(cid))
                        dn_txt = ""
                        for dn in el.findall("display-name"):
                            if dn.text:
                                if not dn_txt:
                                    dn_txt = dn.text
                                k_dn = limpiar(dn.text)
                                if not dest and len(k_dn) >= 2 and k_dn in mapa_m3u:
                                    dest = mapa_m3u[k_dn]
                        if dest and dest not in ids:
                            mf[cid] = dest
                            c_xml[dest] = (
                                f'  <channel id="{sano(dest)}">'
                                f'<display-name>{sano(dn_txt or dest)}</display-name>'
                                f'</channel>\n'
                            )
                            p_xml[dest] = []
                        el.clear()
                    elif el.tag == "programme":
                        cid = (el.attrib.get("channel") or "").strip()
                        if cid in mf:
                            st = (el.attrib.get("start") or "").strip()
                            sp = (el.attrib.get("stop") or "").strip()
                            if f_min <= st[:14] <= f_max:
                                t1 = el.findtext("title") or ""
                                t2 = el.findtext("desc") or ""
                                if t1 and es_valido(t1, t2):
                                    dest = mf[cid]
                                    linea = (
                                        f'  <programme start="{sano(st)}" '
                                        f'stop="{sano(sp)}" channel="{sano(dest)}">'
                                        f'<title>{sano(t1)}</title>'
                                        f'<desc>{sano(t2)}</desc></programme>\n'
                                    )
                                    p_xml[dest].append(linea)
                        el.clear()
            ok = 0
            for dest, progs in p_xml.items():
                if progs and dest not in ids:
                    ids.add(dest)
                    f_out.write(c_xml[dest])
                    for pb in progs:
                        f_out.write(pb)
                    ok += 1
                    total_progs += len(progs)
            print(f"   -> Con guia: {ok}")
        except Exception as e:
            print(f"   -> Error {idx+1}: {e}")
    f_out.write("</tv>\n")

print(f"Total canales: {len(ids)} | Total programas: {total_progs}")
