"""Texto interativo: os cantos da edição modernizada com as entidades
(pessoas, divindades e lugares) destacadas e as fichas de autoridades.

O texto e as marcações vêm de LusiadasModernizado.xml (persName, placeName e
rs com ref="autoridades.xml#id"); as fichas, de autoridades.xml. Os dois
arquivos são lidos do disco e guardados em memória até mudarem.
"""
import os
import re
from functools import lru_cache
from html import escape

from django.conf import settings
from lxml import etree

TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
ENTIDADES = {TEI + t for t in ("persName", "placeName", "rs")}

ORDINAIS = ["Primeiro", "Segundo", "Terceiro", "Quarto", "Quinto",
            "Sexto", "Sétimo", "Oitavo", "Nono", "Décimo"]


def _caminho(nome):
    return os.path.join(settings.BASE_DIR, "LusiadasTextos", nome)


def _parse(caminho):
    return etree.parse(caminho, etree.XMLParser(resolve_entities=False, no_network=True))


def _texto(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def _coordenadas(geo):
    numeros = re.findall(r"-?\d+(?:\.\d+)?", geo or "")
    if len(numeros) != 2:
        return None, None
    return float(numeros[0]), float(numeros[1])


def ler_autoridades(caminho):
    """xml:id -> ficha (nome, desc, wiki, img, tipo, lat, lon)."""
    fichas = {}
    for el in _parse(caminho).iter(TEI + "person", TEI + "personGrp", TEI + "place"):
        ident = el.get(XML_ID)
        if not ident:
            continue
        lugar = el.tag == TEI + "place"
        nome = el.find(TEI + ("placeName" if lugar else "persName"))
        if nome is None:
            nome = el.find(TEI + "persName")
        notas = {(n.get("type") or (n.get("source") or "").lstrip("#")): _texto(n)
                 for n in el.findall(TEI + "note")}
        grafico = el.find(f".//{TEI}graphic")
        lat, lon = _coordenadas(_texto(el.find(f".//{TEI}geo")))
        fichas[ident] = {
            "nome": _texto(nome) or ident,
            "desc": notas.get("peixoto") or notas.get("editorial") or "",
            "wiki": el.get("sameAs") or "",
            "img": grafico.get("url") if grafico is not None else "",
            "tipo": "lugar" if lugar else "pessoa",
            "lat": lat,
            "lon": lon,
        }
    return fichas


def _verso_html(el, fichas, usadas):
    """HTML do conteúdo de um <l>: só o texto, com as entidades em <span>."""
    partes = [escape(el.text or "")]
    for filho in el:
        if not isinstance(filho.tag, str):
            pass
        elif filho.tag in ENTIDADES:
            ident = (filho.get("ref") or "").split("#")[-1]
            classes = "entidade " + (filho.get("type") or etree.QName(filho).localname)
            if ident in fichas:
                usadas.add(ident)
                abre = f'<span class="{escape(classes)}" data-id="{escape(ident)}" tabindex="0">'
            else:
                abre = f'<span class="{escape(classes)} sem-ficha">'
            partes.append(abre + _verso_html(filho, fichas, usadas) + "</span>")
        else:
            partes.append(escape("".join(filho.itertext())))
        partes.append(escape(filho.tail or ""))
    return "".join(partes)


def ler_cantos(caminho, fichas):
    """número -> {'titulo', 'html', 'ids'} de cada canto."""
    cantos = {}
    for div in _parse(caminho).iterfind(f"{TEI}text/{TEI}body/{TEI}div[@type='canto']"):
        numero = int(div.get("n"))
        usadas = set()
        blocos = []
        # mesma marcação da tela de leitura (utils/tei.py), para herdar o
        # estilo do site: número da estrofe na margem e dos versos de 5 em 5
        for lg in div.iterfind(TEI + "lg"):
            n = escape(lg.get("n") or "")
            versos = "".join(f'<div class="verso">{_verso_html(l, fichas, usadas)}</div>'
                             for l in lg.iterfind(TEI + "l"))
            blocos.append(f'<div class="estrofe" id="estrofe-{n}" data-estrofe="{n}">{versos}</div>')
        titulo = _texto(div.find(TEI + "head")) or f"Canto {ORDINAIS[numero - 1]}"
        cantos[numero] = {"titulo": titulo, "html": "".join(blocos), "ids": sorted(usadas),
                          "estrofes": len(blocos)}
    return cantos


@lru_cache(maxsize=2)
def _carregar(caminho_poema, mtime_poema, caminho_catalogo, mtime_catalogo):
    fichas = ler_autoridades(caminho_catalogo)
    cantos = ler_cantos(caminho_poema, fichas)
    # lista usada pela barra "selecionar estrofe" (barra-estrofes.js)
    indice = [{"numero": n, "titulo": c["titulo"], "estrofes": c["estrofes"]}
              for n, c in sorted(cantos.items())]
    return cantos, fichas, indice


def canto_interativo(numero):
    """(canto, fichas usadas nele, índice dos cantos) ou (None, {}, índice)
    se o canto não existir. O índice lista número, título e número de
    estrofes de cada canto."""
    poema = _caminho("LusiadasModernizado.xml")
    catalogo = _caminho("autoridades.xml")
    cantos, fichas, indice = _carregar(poema, os.path.getmtime(poema),
                                       catalogo, os.path.getmtime(catalogo))
    canto = cantos.get(numero)
    if canto is None:
        return None, {}, indice
    return canto, {i: fichas[i] for i in canto["ids"]}, indice
