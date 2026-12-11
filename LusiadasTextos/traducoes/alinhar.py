"""Alinhamento verso a verso entre as traduções e o original português.

O original é LusiadasModernizado.xml. Cada verso dele tem um identificador
no mesmo padrão das palavras (w1.1.2.3 é a 3.ª palavra do verso 1.1.2):

    <l xml:id="l1.1.2">          canto 1, estrofe 1, verso 2

Na tradução, cada verso (ou trecho, em <seg>) aponta para o verso ou os
versos portugueses que traduz:

    <l corresp="../LusiadasModernizado.xml#l1.1.2">...</l>
    <l corresp="../LusiadasModernizado.xml#l1.1.3 ../LusiadasModernizado.xml#l1.1.4">...</l>

Comandos (rodar com python -I, de qualquer pasta):

    python -I alinhar.py ids
        Dá xml:id aos versos de LusiadasModernizado.xml. Pode rodar de novo:
        só acrescenta os que faltam e confere os que existem.

    python -I alinhar.py versos espanhol1580 [--canto 1]
        Primeiro alinhamento de uma tradução em oitavas: o verso n de cada
        estrofe aponta para o verso n da mesma estrofe do original. Não mexe
        em versos que já têm @corresp (alinhamentos revisados ficam como
        estão) e lista as estrofes que não puderam ser alinhadas assim
        (número de versos diferente do original, estrofes agrupadas como
        "5-7").

Os dois comandos inserem os atributos no texto do arquivo, sem regravar o
XML: o resto do arquivo (recuos, quebras de linha) não muda.
"""
import argparse
import re
import sys
from pathlib import Path

from lxml import etree

AQUI = Path(__file__).resolve().parent
ORIGINAL = AQUI.parent / "LusiadasModernizado.xml"
PREFIXO = "../LusiadasModernizado.xml#"
TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"

# abertura de um <l> (não pega <lb>, <lg>, <label>...)
ABERTURA_L = re.compile(r"<l(?=[\s/>])([^>]*?)(/?)>")


def id_do_verso(canto, estrofe, verso):
    return f"l{canto}.{estrofe}.{verso}"


def ler(caminho):
    """Texto do arquivo, sem converter as quebras de linha."""
    return caminho.read_bytes().decode("utf-8")


def gravar(caminho, texto):
    etree.fromstring(texto.encode("utf-8"))  # só grava se continuar bem formado
    caminho.write_bytes(texto.encode("utf-8"))


def inserir_atributos(texto, valores):
    """Acrescenta atributos às aberturas de <l> do texto.

    valores: lista com um item por <l>, na ordem do documento; cada item é
    None (não mexe) ou (nome, valor). Confere que o texto tem tantos <l>
    quanto a lista."""
    aberturas = list(ABERTURA_L.finditer(texto))
    if len(aberturas) != len(valores):
        sys.exit(f"Erro: {len(aberturas)} aberturas de <l> no texto, "
                 f"mas {len(valores)} elementos <l> no XML. Nada foi gravado.")
    partes, fim = [], 0
    for m, item in zip(aberturas, valores):
        partes.append(texto[fim:m.start()])
        if item is None:
            partes.append(m.group(0))
        else:
            nome, valor = item
            partes.append(f'<l{m.group(1)} {nome}="{valor}"{m.group(2)}>')
        fim = m.end()
    partes.append(texto[fim:])
    return "".join(partes)


def versos_do_original(raiz):
    """[(canto, estrofe, verso, l)] na ordem do documento."""
    saida = []
    for div in raiz.iterfind(f"{TEI}text/{TEI}body/{TEI}div[@type='canto']"):
        for lg in div.iterfind(f"{TEI}lg"):
            for k, l in enumerate(lg.iterfind(f"{TEI}l"), start=1):
                saida.append((div.get("n"), lg.get("n"), k, l))
    return saida


def estrofes_do_original():
    """(canto, estrofe) -> número de versos, ambos como int."""
    raiz = etree.parse(str(ORIGINAL)).getroot()
    contagem = {}
    for canto, estrofe, _, _ in versos_do_original(raiz):
        chave = (int(canto), int(estrofe))
        contagem[chave] = contagem.get(chave, 0) + 1
    return contagem


# ---------------------------------------------------------------------------
# Os elementos <l> são identificados pela posição na lista de todos os <l> do
# documento, que é a mesma ordem das aberturas encontradas no texto.

def comando_ids(_args):
    texto = ler(ORIGINAL)
    raiz = etree.fromstring(texto.encode("utf-8"))
    todos = list(raiz.iter(f"{TEI}l"))
    posicao = {el: i for i, el in enumerate(todos)}
    valores = [None] * len(todos)
    novos, errados, total = 0, [], 0
    for canto, estrofe, k, l in versos_do_original(raiz):
        total += 1
        esperado = id_do_verso(canto, estrofe, k)
        atual = l.get(XML_ID)
        if atual is None:
            valores[posicao[l]] = ("xml:id", esperado)
            novos += 1
        elif atual != esperado:
            errados.append((atual, esperado))
    if errados:
        for atual, esperado in errados[:10]:
            print(f"  xml:id {atual}, mas a posição pede {esperado}")
        sys.exit(f"Erro: {len(errados)} versos com xml:id fora de posição. Nada foi gravado.")
    if not novos:
        print(f"Os {total} versos já têm xml:id.")
        return
    gravar(ORIGINAL, inserir_atributos(texto, valores))
    print(f"{novos} xml:id novos em {ORIGINAL.name} ({total} versos).")


def comando_versos(args):
    caminho = AQUI / f"{args.slug}.xml"
    if not caminho.is_file():
        sys.exit(f"Erro: {caminho} não existe.")
    original = estrofes_do_original()
    texto = ler(caminho)
    raiz = etree.fromstring(texto.encode("utf-8"))
    todos = list(raiz.iter(f"{TEI}l"))
    posicao = {el: i for i, el in enumerate(todos)}
    valores = [None] * len(todos)
    alinhadas, ja_tinham, novos, problemas = 0, 0, 0, []
    corpo = raiz.find(f"{TEI}text/{TEI}body")
    for div in (corpo.iter(f"{TEI}div") if corpo is not None else []):
        if div.get("type") != "canto" or not (div.get("n") or "").isdigit():
            continue
        canto = int(div.get("n"))
        if args.canto and canto != args.canto:
            continue
        for lg in div.iterfind(f"{TEI}lg"):
            n = (lg.get("n") or "").strip()
            if not n.isdigit():
                problemas.append(f"{canto}.{n or '?'}: estrofes agrupadas ou sem número")
                continue
            estrofe = int(n)
            versos = list(lg.iterfind(f"{TEI}l"))
            no_original = original.get((canto, estrofe), 0)
            if not no_original:
                problemas.append(f"{canto}.{estrofe}: estrofe não existe no original")
                continue
            if len(versos) != no_original:
                problemas.append(f"{canto}.{estrofe}: {len(versos)} versos na tradução, "
                                 f"{no_original} no original")
                continue
            if all(l.get("corresp") for l in versos):
                ja_tinham += 1
                continue
            for k, l in enumerate(versos, start=1):
                if not l.get("corresp"):
                    valores[posicao[l]] = ("corresp", PREFIXO + id_do_verso(canto, estrofe, k))
                    novos += 1
            alinhadas += 1
    if novos:
        gravar(caminho, inserir_atributos(texto, valores))
    print(f"{caminho.name}: {alinhadas} estrofes alinhadas verso a verso "
          f"({novos} versos); {ja_tinham} já estavam alinhadas.")
    if problemas:
        print(f"{len(problemas)} estrofes ficaram sem alinhamento automático "
              "(alinhar à mão ou na revisão):")
        for p in problemas:
            print("  " + p)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cli = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = cli.add_subparsers(dest="comando", required=True)
    sub.add_parser("ids", help="dá xml:id aos versos do original").set_defaults(func=comando_ids)
    p = sub.add_parser("versos", help="alinha verso a verso uma tradução em oitavas")
    p.add_argument("slug", help="nome do arquivo da tradução, sem .xml (ex.: espanhol1591)")
    p.add_argument("--canto", type=int, help="só este canto")
    p.set_defaults(func=comando_versos)
    args = cli.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
