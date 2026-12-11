"""Traduções d'Os Lusíadas: leitura dos TEI de LusiadasTextos/traducoes/.

Cada tradução é um arquivo TEI (o formato está descrito no README daquela
pasta). O nome do arquivo, sem .xml, é o identificador usado na URL
(/traducoes/frances1841/1/). Como o texto interativo, as páginas são geradas
direto dos arquivos, sem passar pelo banco: basta acrescentar ou corrigir um
XML para a mudança aparecer.

Em cada canto, a tradução é dividida em blocos (lg ou p) que apontam, por
@n, para uma estrofe do original ("5") ou um intervalo ("5-7", nas traduções
que não seguem a divisão em estrofes). Cada bloco vem acompanhado das estrofes
correspondentes da edição modernizada (LusiadasModernizado.xml) e da folha do
fac-símile em que começa (pb/@facs, uma folha do item do Internet Archive).

Alinhamento fino (opcional): um <l> ou <seg> da tradução pode apontar, por
@corresp, para os versos portugueses que traduz
(corresp="../LusiadasModernizado.xml#l1.1.2"). Na página, os versos e trechos
alinhados levam data-corresp com esses identificadores, e os versos
portugueses levam data-verso; traducoes.js liga uns aos outros.
"""
import os
import re
from functools import lru_cache
from html import escape
from pathlib import Path

from django.conf import settings
from lxml import etree

TEI = "{http://www.tei-c.org/ns/1.0}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"

# alvo de @corresp: um verso de LusiadasModernizado.xml (l{canto}.{estrofe}.{verso})
ALVO_PORTUGUES = re.compile(r"(?:^|/)LusiadasModernizado\.xml#(l\d+\.\d+\.\d+)$")

# status do revisionDesc -> aviso mostrado ao leitor
SITUACOES = {
    "ocr": "Transcrição automática (OCR), ainda não revisada: pode conter erros de leitura.",
    "draft": "Transcrição em revisão.",
    "published": "",
}

# @n de um bloco: "5" ou "5-7"
INTERVALO = re.compile(r"^\s*(\d+)\s*(?:[-–]\s*(\d+))?\s*$")


def pasta():
    return Path(settings.BASE_DIR) / "LusiadasTextos" / "traducoes"


def _parse(caminho):
    return etree.parse(str(caminho), etree.XMLParser(resolve_entities=False, no_network=True))


def _texto(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def _texto_lb(el):
    """Texto de um título ou argumento transcrito linha a linha: <lb/> vale
    um espaço; <lb break="no"/> junta a palavra partida (e tira o hífen)."""
    if el is None:
        return ""

    def juntar(e, partes):
        partes.append(e.text or "")
        for filho in e:
            if filho.tag == f"{TEI}lb" and filho.get("break") == "no":
                partes[-1] = partes[-1].rstrip().rstrip("-")
            elif filho.tag == f"{TEI}lb":
                partes.append(" ")
            elif isinstance(filho.tag, str) and filho.tag not in (f"{TEI}note", f"{TEI}fw"):
                juntar(filho, partes)
            partes.append(filho.tail or "")

    partes = []
    juntar(el, partes)
    return " ".join("".join(partes).split())


def estrofes_do_bloco(n):
    """'5' -> [5]; '5-7' -> [5, 6, 7]; inválido -> []."""
    m = INTERVALO.match(n or "")
    if not m:
        return []
    ini = int(m.group(1))
    fim = int(m.group(2) or ini)
    return list(range(ini, fim + 1)) if fim >= ini else []


FOLHA_IA = re.compile(r"n\d+")
ARQUIVO_LOCAL = re.compile(r"[\w-]+(?:/[\w-]+)*\.(?:jpe?g|png|webp)", re.IGNORECASE)


def url_imagem(ia, facs, slug="", largura=1000):
    """URL da imagem de uma página do fac-símile. pb/@facs pode ser:
    - uma folha do item do Internet Archive ("n80"), se o cabeçalho tem idno;
    - uma URL completa (https://...);
    - um arquivo servido pelo site, em media/traducoes/<slug>/ ("p017.jpg"),
      para fac-símiles que só existem em PDF (ver README de LusiadasTextos/traducoes)."""
    facs = (facs or "").lstrip("#")
    if ia and FOLHA_IA.fullmatch(facs):
        return f"https://archive.org/download/{ia}/page/{facs}_w{largura}.jpg"
    if facs.startswith("https://"):
        return facs
    if slug and ARQUIVO_LOCAL.fullmatch(facs):
        return f"{settings.MEDIA_URL}traducoes/{slug}/{facs}"
    return ""


def url_fonte(ia, facs, url_fonte_geral=""):
    """Onde ver a página na fonte: o visualizador do Internet Archive ou,
    para outros fac-símiles, o endereço da fonte declarado no cabeçalho."""
    if ia and FOLHA_IA.fullmatch(facs or ""):
        return f"https://archive.org/details/{ia}/page/{facs}/mode/1up"
    return url_fonte_geral


# ---------------------------------------------------------------------------
# Cabeçalho
# ---------------------------------------------------------------------------

def ler_metadados(raiz, slug):
    cab = raiz.find(f"{TEI}teiHeader")
    bibl = cab.find(f".//{TEI}sourceDesc/{TEI}bibl") if cab is not None else None

    def campo(caminho, base=bibl):
        return _texto(base.find(caminho)) if base is not None else ""

    lingua = cab.find(f".//{TEI}langUsage/{TEI}language") if cab is not None else None
    ia = bibl.find(f"{TEI}idno[@type='archive.org']") if bibl is not None else None
    fonte = bibl.find(f"{TEI}ref") if bibl is not None else None
    forma = cab.find(f".//{TEI}keywords[@scheme='#forma']/{TEI}term") if cab is not None else None
    revisao = cab.find(f"{TEI}revisionDesc") if cab is not None else None
    situacao = revisao.get("status", "") if revisao is not None else ""
    tradutores = [_texto(p) for r in cab.iterfind(f".//{TEI}titleStmt/{TEI}respStmt")
                  for p in r.iterfind(f"{TEI}persName")] if cab is not None else []
    return {
        "slug": slug,
        "titulo": campo(f"{TEI}title") or slug,
        "lingua": _texto(lingua) or "",
        "codigo_lingua": lingua.get("ident", "") if lingua is not None else "",
        "tradutores": tradutores,
        "local": campo(f"{TEI}pubPlace"),
        "editora": campo(f"{TEI}publisher"),
        "data": campo(f"{TEI}date"),
        "ia": _texto(ia),
        # para fac-símiles fora do Internet Archive: a página da fonte
        "url_fonte": fonte.get("target", "") if fonte is not None else "",
        "forma": _texto(forma),
        "situacao": situacao,
        "aviso": SITUACOES.get(situacao, ""),
    }


# ---------------------------------------------------------------------------
# Páginas e blocos de texto
# ---------------------------------------------------------------------------

class _Paginas:
    """Acompanha a página corrente enquanto se percorre o canto."""

    def __init__(self, ia, slug):
        self.ia = ia
        self.slug = slug
        self.facs = ""
        self.n = ""
        self.todas = []     # todas as páginas, na ordem, para folhear o fac-símile
        self._vistas = set()

    def virar(self, pb):
        self.facs = pb.get("facs", "").lstrip("#")
        self.n = pb.get("n", "")
        url = url_imagem(self.ia, self.facs, self.slug)
        if url and self.facs not in self._vistas:
            self._vistas.add(self.facs)
            self.todas.append({"facs": self.facs, "n": self.n, "url": url,
                               "fonte": url_fonte(self.ia, self.facs)})

    def marcador(self, pb):
        """HTML da quebra de página no meio do texto: um botão que mostra a
        página no fac-símile."""
        self.virar(pb)
        if not url_imagem(self.ia, self.facs, self.slug):
            return ""
        rotulo = f"p. {self.n}" if self.n else "página"
        return (f'<button type="button" class="quebra-pagina" data-facs="{escape(self.facs)}" '
                f'data-pagina="{escape(self.n)}" title="Mostrar a página no fac-símile">'
                f'{escape(rotulo)}</button>')


def _alvos(el):
    """Versos portugueses para os quais o elemento aponta, por @corresp:
    "l1.1.2 l1.1.3", ou "" se não houver."""
    alvos = []
    for ponteiro in (el.get("corresp") or "").split():
        m = ALVO_PORTUGUES.search(ponteiro)
        if m:
            alvos.append(m.group(1))
    return " ".join(alvos)


def _atributo_alvos(el):
    alvos = _alvos(el)
    return f' data-corresp="{escape(alvos)}"' if alvos else ""


def _inline_html(el, paginas):
    """Conteúdo de um p ou l: texto, com as quebras de página como botões."""
    partes = [escape(el.text or "")]
    for filho in el:
        if not isinstance(filho.tag, str):
            pass
        elif filho.tag == f"{TEI}pb":
            junto = filho.get("break") == "no"
            partes.append(paginas.marcador(filho) if junto else f" {paginas.marcador(filho)} ")
        elif filho.tag == f"{TEI}lb" and filho.get("break") == "no":
            partes[-1] = partes[-1].rstrip().rstrip("-")
        elif filho.tag == f"{TEI}lb":
            partes.append(" ")
        elif filho.tag in (f"{TEI}note", f"{TEI}fw"):
            pass
        elif filho.tag == f"{TEI}seg" and _alvos(filho):
            partes.append(f'<span class="trecho-alinhado"{_atributo_alvos(filho)}>'
                          f'{_inline_html(filho, paginas)}</span>')
        else:
            partes.append(_inline_html(filho, paginas))
        partes.append(escape(filho.tail or ""))
    return re.sub(r"\s+", " ", "".join(partes)).strip()


def _bloco_html(bloco, paginas):
    if bloco.tag == f"{TEI}lg":
        versos = []
        for filho in bloco:
            if filho.tag == f"{TEI}l":
                versos.append(f'<div class="verso"{_atributo_alvos(filho)}>'
                              f'{_inline_html(filho, paginas)}</div>')
            elif filho.tag == f"{TEI}pb":
                versos.append(paginas.marcador(filho))
        return "".join(versos)
    return f'<p class="prosa"{_atributo_alvos(bloco)}>{_inline_html(bloco, paginas)}</p>'


# ---------------------------------------------------------------------------
# Elementos pré-textuais (<front>)
# ---------------------------------------------------------------------------

# elemento TEI -> (elemento HTML, classe); as classes seguem pretextual.css
HTML_PRETEXTUAL = {
    "titlePage": ("div", "folha-rosto"), "docTitle": ("div", "doc-titulo"),
    "docAuthor": ("div", "doc-autor"), "docImprint": ("div", "doc-impressao"),
    "titlePart": ("div", "titulo-parte"), "byline": ("div", "doc-autor"),
    "div": ("div", "documento-pretextual"), "head": ("h3", "documento-titulo"),
    "p": ("p", ""), "lg": ("div", "estrofe-pretextual"), "l": ("div", "verso"),
    "trailer": ("p", "documento-fecho"), "name": ("span", "nome-proprio"),
    "persName": ("span", "nome-proprio"), "pubPlace": ("span", "local-publicacao"),
    "date": ("span", "data-publicacao"), "title": ("em", ""),
    "supplied": ("span", "suprido"),
}


def _pretextual_html(el, paginas, na_folha_de_rosto=False):
    """HTML de um elemento do <front>. Na folha de rosto, <lb/> quebra a
    linha, como no impresso; no resto, só separa palavras."""
    nome = etree.QName(el).localname
    na_folha_de_rosto = na_folha_de_rosto or nome == "titlePage"
    partes = [escape(el.text or "")]
    for filho in el:
        if not isinstance(filho.tag, str):
            partes.append(escape(filho.tail or ""))
            continue
        local = etree.QName(filho).localname
        if local == "pb":
            partes.append(f" {paginas.marcador(filho)} ")
        elif local == "lb" and filho.get("break") == "no":
            partes[-1] = partes[-1].rstrip().rstrip("-")
        elif local == "lb":
            partes.append("<br>" if na_folha_de_rosto else " ")
        elif local in ("fw", "note") or (local == "div" and filho.get("type") == "canto"):
            pass
        else:
            partes.append(_pretextual_html(filho, paginas, na_folha_de_rosto))
        partes.append(escape(filho.tail or ""))
    conteudo = re.sub(r"\s+", " ", "".join(partes)).strip()
    tag, classe = HTML_PRETEXTUAL.get(nome, (None, ""))
    if tag is None:
        return conteudo
    if nome == "div" and el.get("type"):
        classe += f" documento-{re.sub(r'[^a-z0-9-]', '', el.get('type').lower())}"
    atributo = f' class="{classe}"' if classe else ""
    return f"<{tag}{atributo}>{conteudo}</{tag}>"


def ler_pretextuais(raiz, paginas):
    """Seções do <front>: [{"html", "facs", "pagina"}], na ordem.
    Cada filho do <front> (folha de rosto, licenças, dedicatórias) é uma
    seção; as quebras de página entre elas mudam a página do fac-símile."""
    front = raiz.find(f"{TEI}text/{TEI}front")
    secoes = []
    if front is None:
        return secoes
    for filho in front:
        if not isinstance(filho.tag, str):
            continue
        local = etree.QName(filho).localname
        if local == "pb":
            paginas.virar(filho)
        elif local in ("fw", "note") or filho.get("type") == "canto":
            continue
        else:
            facs, pagina = paginas.facs, paginas.n
            html = _pretextual_html(filho, paginas)
            if re.sub(r"<[^>]+>", "", html).strip():
                secoes.append({"html": html, "facs": facs, "pagina": pagina})
    return secoes


# ---------------------------------------------------------------------------
# Cantos
# ---------------------------------------------------------------------------

def ler_cantos(raiz, paginas):
    """número -> {"titulo", "argumento", "blocos": [...]}.

    Cada bloco: {"estrofes": [int], "rotulo": "5" ou "5–7", "html",
    "facs": folha em que o bloco começa, "pagina": página impressa}."""
    cantos = {}
    corpo = raiz.find(f"{TEI}text/{TEI}body")
    if corpo is None:
        return cantos
    for div in corpo.iter(f"{TEI}div"):
        if div.get("type") != "canto" or not (div.get("n") or "").isdigit():
            continue
        numero = int(div.get("n"))
        blocos, argumento = [], ""
        for filho in div:
            if not isinstance(filho.tag, str):
                continue
            if filho.tag == f"{TEI}pb":
                paginas.virar(filho)
            elif filho.tag == f"{TEI}argument":
                argumento = _texto_lb(filho)
            elif filho.tag in (f"{TEI}lg", f"{TEI}p"):
                estrofes = estrofes_do_bloco(filho.get("n"))
                if not estrofes:
                    continue
                # o bloco começa na página corrente, a não ser que abra com uma
                # quebra de página (sem texto antes)
                primeiro = filho[0] if len(filho) else None
                if (primeiro is not None and primeiro.tag == f"{TEI}pb"
                        and not (filho.text or "").strip()):
                    paginas.virar(primeiro)
                facs, pagina = paginas.facs, paginas.n
                html = _bloco_html(filho, paginas)
                rotulo = (str(estrofes[0]) if len(estrofes) == 1
                          else f"{estrofes[0]}–{estrofes[-1]}")
                blocos.append({"estrofes": estrofes, "rotulo": rotulo, "html": html,
                               "facs": facs, "pagina": pagina,
                               "alinhado": "data-corresp=" in html})
        cantos[numero] = {"titulo": _texto_lb(div.find(f"{TEI}head")),
                          "argumento": argumento, "blocos": blocos}
    return cantos


@lru_cache(maxsize=16)
def _carregar(caminho, mtime):
    raiz = _parse(caminho).getroot()
    meta = ler_metadados(raiz, Path(caminho).stem)
    texto = raiz.find(f"{TEI}text")
    if not meta["codigo_lingua"] and texto is not None:
        meta["codigo_lingua"] = texto.get(XML_LANG, "")
    # as páginas na ordem do livro: primeiro as do <front>, depois as dos cantos
    paginas = _Paginas(meta["ia"], meta["slug"])
    meta["pretextuais"] = ler_pretextuais(raiz, paginas)
    cantos = ler_cantos(raiz, paginas)
    meta["paginas"] = paginas.todas
    meta["cantos"] = {n: len({e for b in c["blocos"] for e in b["estrofes"]})
                      for n, c in sorted(cantos.items())}
    return meta, cantos


def _arquivos():
    return sorted(p for p in pasta().glob("*.xml") if p.is_file())


def listar_traducoes():
    """Metadados de todas as traduções, ordenados por língua e data."""
    lista = []
    for caminho in _arquivos():
        try:
            meta, _ = _carregar(str(caminho), os.path.getmtime(caminho))
        except (OSError, etree.XMLSyntaxError):
            continue
        lista.append(meta)
    return sorted(lista, key=lambda m: (m["lingua"], m["data"], m["slug"]))


def ler_traducao(slug):
    """(metadados, cantos) da tradução, ou (None, None) se não existir."""
    if not re.fullmatch(r"[\w-]+", slug or ""):
        return None, None
    caminho = pasta() / f"{slug}.xml"
    if not caminho.is_file():
        return None, None
    return _carregar(str(caminho), os.path.getmtime(caminho))


# ---------------------------------------------------------------------------
# Original português (edição modernizada)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=2)
def _carregar_portugues(caminho, mtime):
    cantos = {}
    for div in _parse(caminho).iterfind(f"{TEI}text/{TEI}body/{TEI}div[@type='canto']"):
        estrofes = {}
        for lg in div.iterfind(f"{TEI}lg"):
            if not (lg.get("n") or "").isdigit():
                continue
            versos = []
            for k, l in enumerate(lg.iterfind(f"{TEI}l"), start=1):
                ident = l.get(XML_ID) or f"l{div.get('n')}.{lg.get('n')}.{k}"
                versos.append({"id": ident, "texto": _texto(l)})
            estrofes[int(lg.get("n"))] = versos
        cantos[int(div.get("n"))] = estrofes
    return cantos


def estrofes_portuguesas(canto):
    """número da estrofe -> [{"id": "l1.1.2", "texto"}], na edição modernizada."""
    caminho = os.path.join(settings.BASE_DIR, "LusiadasTextos", "LusiadasModernizado.xml")
    return _carregar_portugues(caminho, os.path.getmtime(caminho)).get(canto, {})


def pares_do_canto(cantos, numero):
    """Blocos da tradução no canto, cada um com as estrofes portuguesas que
    traduz: [{"bloco": ..., "portugues": [(n, [versos])]}]."""
    canto = cantos.get(numero)
    if canto is None:
        return []
    originais = estrofes_portuguesas(numero)
    return [{"bloco": b,
             "portugues": [(n, originais.get(n, [])) for n in b["estrofes"]]}
            for b in canto["blocos"]]
