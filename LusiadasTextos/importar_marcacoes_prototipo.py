# -*- coding: utf-8 -*-
"""Importa para LusiadasModernizado.xml as entidades do Canto I marcadas à mão
no protótipo da edição interativa (prototipos/edicao-modernizada/index.html).

O protótipo tem a revisão manual de Adriane Queiroz, com perífrases e epítetos
("Padre" para Júpiter, "Filho de David" para Cristo) que o XML não tinha. O
script:

- alinha o texto de cada estrofe do protótipo com o do XML (os dois diferem em
  espaços e em poucas grafias) e converte as posições;
- traduz os identificadores do protótipo para os xml:id de autoridades.xml;
- desfaz a marcação de entidades do verso e a refaz sobre os <w>/<pc>.

Prevalecem as marcações do protótipo. Uma marcação do XML continua quando não
se sobrepõe a nenhuma do protótipo, ou quando é um nome com ficha própria
dentro de uma perífrase do protótipo ("David" em "Filho de David").

Rode na raiz do repositório. Sem --aplicar, grava LusiadasModernizado_importacao_previa.xml:
    python -I LusiadasTextos/importar_marcacoes_prototipo.py [--aplicar]
"""
import argparse
import difflib
import html
import re
import sys
from pathlib import Path

from lxml import etree

TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
ENTIDADES = {TEI + t for t in ("persName", "placeName", "rs")}
TOKENS = {TEI + "w", TEI + "pc"}

PROTOTIPO = Path("prototipos/edicao-modernizada/index.html")
POEMA = Path("LusiadasTextos/LusiadasModernizado.xml")
CATALOGO = Path("LusiadasTextos/autoridades.xml")

# Identificadores do protótipo que têm outra grafia no catálogo.
IDS = {
    "india": "índia",
    "julio_césar": "julio_cesar",
    "mombaça": "mombaca",
    "moçambique": "mocambique",
    "ilha_de_moçambique": "mocambique",
    "ilha_moçambique": "mocambique",
    "quíloa": "quiloa",
    "ilha_de_são_lourenço": "madagascar",
    "prasso": "prasso_promontorio",
    "rio_indo": "indo",
    "castro": "joao_castro",
}

PADRAO_ESTROFE = re.compile(
    r'<div class="estrofe"><span class="num-estrofe">(\d+)</span>(.*?)\n\s*</div>', re.S)
PADRAO_VERSO = re.compile(r'<span class="verso">(.*?)</span>\s*(?=<span class="verso">|$)', re.S)
PADRAO_ENTIDADE = re.compile(
    r'<span class="entidade (\w+)" onclick="mostrarEntidade\(\'([^\']*)\'\)">(.*?)</span>', re.S)


def ler_catalogo():
    """xml:id -> 'person' ou 'place'."""
    tipos = {}
    for el in etree.parse(str(CATALOGO)).iter(TEI + "person", TEI + "personGrp", TEI + "place"):
        tipos[el.get(XML_ID)] = "place" if el.tag == TEI + "place" else "person"
    return tipos


def ler_prototipo():
    """estrofe -> (texto com versos separados por \\n, [(início, fim, classe, id)])."""
    fonte = PROTOTIPO.read_text(encoding="utf-8")
    estrofes = {}
    for est in PADRAO_ESTROFE.finditer(fonte):
        texto, marcas = [], []
        cursor = 0
        for verso in PADRAO_VERSO.findall(est.group(2).strip()):
            pos = 0
            partes = []
            for m in PADRAO_ENTIDADE.finditer(verso):
                partes.append(html.unescape(re.sub("<[^>]+>", "", verso[pos:m.start()])))
                inicio = cursor + sum(map(len, partes))
                nome = html.unescape(re.sub("<[^>]+>", "", m.group(3)))
                partes.append(nome)
                marcas.append((inicio, inicio + len(nome), m.group(1), m.group(2)))
                pos = m.end()
            partes.append(html.unescape(re.sub("<[^>]+>", "", verso[pos:])))
            linha = "".join(partes)
            texto.append(linha)
            cursor += len(linha) + 1
        estrofes[int(est.group(1))] = ("\n".join(texto), marcas)
    return estrofes


def mapear_posicoes(origem, destino):
    """Função que leva uma posição de `origem` para a posição de `destino`."""
    blocos = difflib.SequenceMatcher(None, origem, destino, autojunk=False).get_matching_blocks()

    def mapear(pos):
        for a, b, n in blocos:
            if a <= pos <= a + n:
                return b + (pos - a)
        anteriores = [(a, b, n) for a, b, n in blocos if a + n <= pos]
        a, b, n = anteriores[-1] if anteriores else (0, 0, 0)
        return b + n
    return mapear


def desfazer_entidades(verso):
    """Tira persName/placeName/rs do verso, deixando os <w>/<pc> no lugar."""
    for el in list(verso.iter(*ENTIDADES)):
        pai = el.getparent()
        indice = pai.index(el)
        filhos = list(el)
        if el.text and el.text.strip():
            raise ValueError(f"texto solto dentro de entidade: {el.text!r}")
        for i, filho in enumerate(filhos):
            pai.insert(indice + i, filho)
        if filhos:
            filhos[-1].tail = (filhos[-1].tail or "") + (el.tail or "")
        pai.remove(el)


def tokens_do_verso(verso, deslocamento):
    """[(elemento, início, fim)] dos <w>/<pc> em posições da estrofe."""
    itens = []
    cursor = deslocamento + len(verso.text or "")
    for filho in verso:
        if filho.tag not in TOKENS:
            raise ValueError(f"elemento inesperado no verso: {filho.tag}")
        texto = "".join(filho.itertext())
        itens.append((filho, cursor, cursor + len(texto)))
        cursor += len(texto) + len(filho.tail or "")
    return itens


def montar(pai, itens, marcas):
    """Envolve os itens com as marcas (aninhadas quando uma contém a outra)."""
    for el, *_ in itens:
        pai.append(el)
    marcas = sorted(marcas, key=lambda m: (m[0], -m[1]))
    while marcas:
        inicio, fim, elemento, tipo, ref = marcas.pop(0)
        dentro = [m for m in marcas if m[0] >= inicio and m[1] <= fim]
        marcas = [m for m in marcas if m not in dentro]
        cobertos = [it for it in itens if it[1] >= inicio and it[2] <= fim]
        wrapper = etree.Element(TEI + elemento)
        if tipo:
            wrapper.set("type", tipo)
        if ref:
            wrapper.set("ref", f"autoridades.xml#{ref}")
        posicao = pai.index(cobertos[0][0])
        for el, *_ in cobertos:
            wrapper.append(el)
        wrapper.tail = cobertos[-1][0].tail
        cobertos[-1][0].tail = None
        pai.insert(posicao, wrapper)
        if dentro:
            montar(wrapper, cobertos, dentro)


def marcas_do_xml(verso, deslocamento):
    """Marcas que o XML já tinha no verso, em posições da estrofe."""
    marcas = []
    cursor = [deslocamento + len(verso.text or "")]

    def visitar(el):
        for filho in el:
            inicio = cursor[0]
            if filho.tag in ENTIDADES:
                visitar(filho)
                ref = (filho.get("ref") or "").split("#")[-1] or None
                marcas.append((inicio, cursor[0], etree.QName(filho).localname, filho.get("type"), ref))
            else:
                cursor[0] += len("".join(filho.itertext()))
            cursor[0] += len(filho.tail or "")
    visitar(verso)
    return marcas


def importar(canto, prototipo, catalogo, relatorio):
    for lg in canto.findall(TEI + "lg"):
        numero = int(lg.get("n"))
        if numero not in prototipo:
            relatorio.append(f"estrofe {numero}: ausente do protótipo")
            continue
        texto_p, marcas_p = prototipo[numero]
        versos = lg.findall(TEI + "l")
        textos = ["".join(v.itertext()) for v in versos]
        texto_x = "\n".join(textos)
        mapear = mapear_posicoes(texto_p, texto_x)

        # marcas do protótipo convertidas para posições e ids do XML
        novas = []
        for inicio, fim, classe, ident in marcas_p:
            a, b = mapear(inicio), mapear(fim)
            while a < b and texto_x[a].isspace():
                a += 1
            while b > a and texto_x[b - 1].isspace():
                b -= 1
            ref = IDS.get(ident, ident) or None
            if ref and ref not in catalogo:
                relatorio.append(f"{numero}: '{texto_x[a:b]}' -> '{ref}' não está no catálogo; ficou sem ref")
                ref = None
            if classe in ("person", "place"):
                elemento = "rs"
            else:
                elemento = "placeName" if catalogo.get(ref) == "place" else "persName"
            novas.append((a, b, elemento, classe, ref))

        deslocamentos, pos = [], 0
        for t in textos:
            deslocamentos.append(pos)
            pos += len(t) + 1
        antigas = [m for v, d in zip(versos, deslocamentos) for m in marcas_do_xml(v, d)]

        def mantida(m):
            sobrepostas = [n for n in novas if m[0] < n[1] and n[0] < m[1]]
            if not sobrepostas:
                return True
            return (m[4] and all(n[0] <= m[0] and m[1] <= n[1] and (n[0], n[1]) != (m[0], m[1])
                                 and n[4] != m[4] for n in sobrepostas))
        finais = novas + [m for m in antigas if mantida(m)]
        for m in antigas:
            if not mantida(m) and (m[0], m[1], m[4]) not in {(n[0], n[1], n[4]) for n in novas}:
                relatorio.append(f"{numero}: marcação do XML substituída: '{texto_x[m[0]:m[1]]}' ({m[4]})")

        for verso, desl, texto in zip(versos, deslocamentos, textos):
            desfazer_entidades(verso)
            itens = tokens_do_verso(verso, desl)
            if not itens:
                continue
            do_verso = [m for m in finais if desl <= m[0] and m[1] <= desl + len(texto)]
            inicios = {it[1] for it in itens}
            fins = {it[2] for it in itens}
            validas = []
            for m in do_verso:
                if m[0] in inicios and m[1] in fins:
                    validas.append(m)
                else:
                    relatorio.append(f"{numero}: '{texto_x[m[0]:m[1]]}' não coincide com limites de palavras; ignorada")
            for el, *_ in itens:
                verso.remove(el)
            montar(verso, itens, validas)
        for m in finais:
            if not any(d <= m[0] and m[1] <= d + len(t) for d, t in zip(deslocamentos, textos)):
                relatorio.append(f"{numero}: '{texto_x[m[0]:m[1]]}' atravessa versos; ignorada")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--aplicar", action="store_true", help="atualiza o próprio LusiadasModernizado.xml")
    args = cli.parse_args()

    original = POEMA.read_bytes()
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    arvore = etree.fromstring(original, parser).getroottree()
    canto = arvore.find(f"{TEI}text/{TEI}body/{TEI}div[@n='1']")
    relatorio = []
    importar(canto, ler_prototipo(), ler_catalogo(), relatorio)

    corpo = etree.tostring(arvore, encoding="UTF-8")
    declaracao = re.match(rb"<\?xml[^>]*\?>\s*", original)
    resultado = (declaracao.group() if declaracao else b"") + corpo
    resultado += re.search(rb"[ \t\r\n]*\Z", original).group()
    if b"\r\n" in original:
        resultado = re.sub(rb"(?<!\r)\n", b"\r\n", resultado)
    etree.fromstring(resultado, parser)
    destino = POEMA if args.aplicar else POEMA.with_name(POEMA.stem + "_importacao_previa.xml")
    destino.write_bytes(resultado)

    for linha in relatorio:
        print(linha)
    print(f"{len(relatorio)} avisos. XML salvo em {destino}.")


if __name__ == "__main__":
    sys.exit(main())
