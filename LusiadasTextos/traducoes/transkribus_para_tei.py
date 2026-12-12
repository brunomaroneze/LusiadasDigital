"""Incorpora ao TEI de uma tradução em verso um trecho exportado do Transkribus.

Entrada: um .txt com uma página do impresso por bloco, separados por uma
linha em branco (o texto exportado do Transkribus, colado página a página).
Em cada página:

- a primeira linha, se começar por "CANTO" (o título corrente), vira
  <fw type="header">;
- as linhas seguintes são versos, em estrofes de 8;
- as linhas curtas que sobram no fim viram <fw type="sig"> (assinatura:
  "B 2", "A3") ou <fw type="catch"> (reclamo: "Cessen");
- numa página de abertura de canto (com "ARGVMENTO"), as linhas antes dele
  são o título do canto (<head>). As linhas depois dele formam o argumento,
  até onde começam as estrofes, cujo número é dado por --estrofes-na-abertura.

As estrofes recebem números a partir de --estrofe, e as páginas recebem folhas
do Internet Archive a partir de --folha, uma por página, em sequência. As
estrofes que já existem no canto com os mesmos números são substituídas; as
demais são mantidas. O texto entra como está, sem revisão; as linhas
conservam as quebras do impresso.

Uso (na raiz do repositório):
    python -I LusiadasTextos/traducoes/transkribus_para_tei.py \\
        espanhol1580 LusiadasTextos/traducoes/espanhol1580.txt \\
        --canto 1 --estrofe 1 --folha 24 --estrofes-na-abertura 2

O relatório no fim aponta páginas cujo número de versos não é múltiplo de 8.
Isso costuma indicar uma linha partida ou juntada pelo Transkribus.

Exportação em PAGE XML (o livro inteiro)
----------------------------------------
Se o segundo argumento for a pasta de uma exportação do Transkribus em PAGE
XML (a que contém page/, ou a própria page/), o script refaz todos os cantos:

    python -I LusiadasTextos/traducoes/transkribus_para_tei.py \\
        espanhol1580 LusiadasTextos/traducoes/lusiadas-espanhol-1580

- A página n do Transkribus (0023_p023.xml) é a folha n + --desvio do Internet
  Archive (padrão: 1, o que vale para Caldera: p023 = n24).
- O poema começa na primeira página com "ARGVMENTO". Cada "CANTO …" seguido
  de "ARGVMENTO" abre um canto, mesmo no meio da página: o que vem antes é o
  fim do canto anterior.
- Linhas curtas no meio da página (os números de estrofe escritos à mão na
  margem, borrões) são descartadas. No fim da página, uma linha curta vira
  assinatura (fw type="sig") ou reclamo (fw type="catch", se coincide com o
  começo da página seguinte).
- Numa página com versos a mais (não múltiplo de 8), duas linhas curtas
  vizinhas que juntas cabem num verso são juntadas (verso partido pelo
  Transkribus).
- As estrofes que já existem no XML são mantidas como estão (correções à mão,
  @corresp); o título e o argumento de um canto também. Para trocar algum
  deles pelo texto do Transkribus, apague-o do XML e rode de novo.
- O relatório lista páginas com contagem errada e cantos cujo número de
  estrofes difere do original português.
"""
import argparse
import re
import sys
from pathlib import Path

from lxml import etree

PASTA = Path(__file__).resolve().parent
TEI = "{http://www.tei-c.org/ns/1.0}"
VERSOS = 8
CURTA = 12      # caracteres: assinatura ("B 2") ou reclamo ("Cessen")


def paginas(caminho):
    texto = Path(caminho).read_text(encoding="utf-8").replace("\r\n", "\n")
    return [[l.rstrip() for l in bloco.split("\n") if l.strip()]
            for bloco in re.split(r"\n\s*\n", texto) if bloco.strip()]


def analisar(pagina, abertura, estrofes_na_abertura):
    """{"cabecalho", "titulo", "argumento", "versos", "fw", "aviso"} de uma página."""
    linhas = list(pagina)
    saida = {"cabecalho": None, "titulo": [], "argumento": [], "versos": [], "fw": [], "aviso": ""}
    def tirar_fw(limite_de_versos=None):
        """Tira do fim até 2 linhas curtas (assinatura, reclamo). Numa página
        comum, só enquanto o resto não fechar estrofes de 8: assim um verso
        curto no fim da página não se perde."""
        for _ in range(2):
            if not linhas or len(linhas[-1].strip()) > CURTA:
                return
            if limite_de_versos is not None and limite_de_versos() % VERSOS == 0:
                return
            saida["fw"].insert(0, linhas.pop().strip())

    if abertura:
        tirar_fw()
        i = next((k for k, l in enumerate(linhas) if l.strip().upper().startswith("ARGVMENTO")
                  or l.strip().upper().startswith("ARGUMENTO")), None)
        if i is None:
            saida["aviso"] = "página de abertura sem ARGVMENTO"
            return saida
        saida["titulo"] = linhas[:i]
        resto = linhas[i + 1:]
        n = VERSOS * estrofes_na_abertura
        saida["argumento"], saida["versos"] = resto[:-n], resto[-n:]
    else:
        if linhas and re.match(r"^\s*CANTO\b", linhas[0], re.IGNORECASE):
            saida["cabecalho"] = linhas.pop(0).strip()
        tirar_fw(lambda: len(linhas))
        saida["versos"] = linhas
    if len(saida["versos"]) % VERSOS:
        saida["aviso"] = f"{len(saida['versos'])} versos (não é múltiplo de {VERSOS})"
    return saida


def elemento(nome, texto=None, **atributos):
    el = etree.Element(TEI + nome, {k: v for k, v in atributos.items() if v is not None})
    el.text = texto
    return el


def com_lb(nome, linhas):
    """Elemento com as linhas separadas por <lb/>, como no impresso."""
    el = elemento(nome, linhas[0] if linhas else "")
    for linha in linhas[1:]:
        lb = etree.SubElement(el, TEI + "lb")
        lb.tail = linha
    return el


# ---------------------------------------------------------------------------
# PAGE XML: o livro inteiro
# ---------------------------------------------------------------------------

PAGE = "{http://schema.primaresearch.org/PAGE/gts/pagecontent/2013-07-15}"
RUIDO = 10          # menos letras que isto, no meio da página: anotação, borrão
ARGVMENTO = re.compile(r"^\W*ARG[VU]MENTO", re.IGNORECASE)
CANTO = re.compile(r"^\W*C\s*A\s*N\s*T\s*O", re.IGNORECASE)
ASSINATURA = re.compile(r"[A-Z]{1,2}\s?[0-9ij]{0,3}[.,:;]?")
LETRAS = re.compile(r"[^\W\d_]")


def letras(linha):
    return len(LETRAS.findall(linha))


def maiusculas(linha):
    """Linha em caixa alta (título corrente, mesmo estropiado: "CANRO TERCEPO.")."""
    todas = LETRAS.findall(linha)
    return len(todas) >= 6 and sum(c.isupper() for c in todas) >= 0.8 * len(todas)


def normalizar(linha):
    # s longo: alguns modelos dão "ſ", outros "$"; o resto do texto usa "s"
    return re.sub(r"\s+", " ", linha.replace("$", "s").replace("ſ", "s")).strip()


def paginas_page(pasta):
    """[(número da página no Transkribus, [linhas])], na ordem de leitura."""
    pasta = Path(pasta)
    if (pasta / "page").is_dir():
        pasta = pasta / "page"
    elif not pasta.name == "page":
        achadas = sorted(pasta.rglob("page"))
        if not achadas:
            sys.exit(f"{pasta}: nenhuma pasta page/ com PAGE XML")
        pasta = achadas[0]

    def ordem(el):
        m = re.search(r"index:(\d+)", el.get("custom", ""))
        return int(m.group(1)) if m else 0

    saida = []
    for arquivo in sorted(pasta.glob("*.xml")):
        raiz = etree.parse(str(arquivo)).getroot()
        meta = raiz.find(f"{PAGE}Metadata/{PAGE}TranskribusMetadata")
        nr = int(meta.get("pageNr")) if meta is not None else int(re.match(r"\d+", arquivo.name).group())
        linhas = []
        for regiao in sorted(raiz.iter(PAGE + "TextRegion"), key=ordem):
            for linha in sorted(regiao.findall(PAGE + "TextLine"), key=ordem):
                texto = normalizar(linha.findtext(f"{PAGE}TextEquiv/{PAGE}Unicode") or "")
                if texto:
                    linhas.append(texto)
        saida.append((nr, linhas))
    return saida


def chave(texto):
    return re.sub(r"[^a-z]", "", texto.lower().replace("v", "u").replace("j", "i"))


def separar_fw(linhas, seguinte):
    """Tira do fim da página a assinatura e o reclamo; descarta o ruído curto.
    Devolve (linhas, [(tipo, texto)])."""
    fim = []
    while linhas and letras(linhas[-1]) < RUIDO:
        fim.insert(0, linhas.pop())
    inicio = chave(seguinte)[:5]
    fw = []
    for texto in fim:
        k = chave(texto)
        if len(k) >= 3 and inicio.startswith(k[:5]) and not any(t == "catch" for t, _ in fw):
            fw.append(("catch", texto))
        elif ASSINATURA.fullmatch(texto) and not any(t == "sig" for t, _ in fw):
            fw.append(("sig", texto))
    return linhas, fw


def juntar_partidos(versos, avisos, onde):
    """Página com versos a mais: junta pares de linhas curtas vizinhas."""
    while len(versos) % VERSOS and len(versos) % VERSOS <= 3:
        pares = [(len(versos[i]) + len(versos[i + 1]), i) for i in range(len(versos) - 1)
                 if min(len(versos[i]), len(versos[i + 1])) < 22
                 and not maiusculas(versos[i]) and not maiusculas(versos[i + 1])
                 and len(versos[i]) + len(versos[i + 1]) <= 48]
        if not pares:
            return
        _, i = min(pares)
        avisos.append(f"{onde}: juntei «{versos[i]}» + «{versos[i + 1]}»")
        versos[i:i + 2] = [versos[i] + " " + versos[i + 1]]


def estrofes_da_pagina(versos, avisos, onde):
    """Os versos de uma página (ou de um trecho dela) em estrofes de 8. Se a
    conta não fecha, junta versos partidos; se ainda não fecha, a última
    estrofe fica com as linhas a mais ou a menos (e o relatório avisa)."""
    versos = list(versos)
    juntar_partidos(versos, avisos, onde)
    if len(versos) % VERSOS:
        avisos.append(f"{onde}: {len(versos)} versos (não é múltiplo de {VERSOS})")
    quantas = max(1, round(len(versos) / VERSOS))
    estrofes = [versos[i * VERSOS:(i + 1) * VERSOS] for i in range(quantas - 1)]
    return estrofes + [versos[(quantas - 1) * VERSOS:]]


def com_lb_hifen(nome, linhas):
    """Como com_lb, mas uma linha terminada em hífen vira <lb break="no"/>."""
    el = elemento(nome, "")
    alvo = None
    for k, linha in enumerate(linhas):
        partida = k > 0 and linhas[k - 1].endswith(("-", "="))
        texto = linha
        if k + 1 < len(linhas) and linha.endswith(("-", "=")):
            texto = linha[:-1]
        if k == 0:
            el.text = texto
        else:
            lb = etree.SubElement(el, TEI + "lb", {"break": "no"} if partida else {})
            lb.tail = texto
    return el


def estrofes_do_original():
    """canto -> número de estrofes em LusiadasModernizado.xml."""
    arquivo = PASTA.parent / "LusiadasModernizado.xml"
    if not arquivo.exists():
        return {}
    raiz = etree.parse(str(arquivo)).getroot()
    return {int(d.get("n")): len(d.findall(TEI + "lg"))
            for d in raiz.iter(TEI + "div") if d.get("type") == "canto" and (d.get("n") or "").isdigit()}


def livro_page(args):
    paginas = paginas_page(args.txt)
    inicio = next((k for k, (_, linhas) in enumerate(paginas)
                   if any(ARGVMENTO.match(l) for l in linhas)), None)
    if inicio is None:
        sys.exit("nenhuma página com ARGVMENTO: onde começa o poema?")
    paginas = paginas[inicio:]

    # 1. eventos, em ordem: ("pb", folha) ("fw", tipo, texto) ("canto", titulo, argumento) ("verso", texto)
    eventos, avisos = [], []
    for k, (nr, linhas) in enumerate(paginas):
        folha = f"n{nr + args.desvio}"
        onde = f"p{nr:03d} ({folha})"
        linhas = list(linhas)
        seguinte = next((l for l in (paginas[k + 1][1] if k + 1 < len(paginas) else [])
                         if letras(l) >= RUIDO and not CANTO.match(l)), "")
        eventos.append(("pb", folha))
        # título corrente: a primeira linha com texto, se for "CANTO …" e não abrir canto
        while linhas and letras(linhas[0]) < RUIDO and not CANTO.match(linhas[0]):
            linhas.pop(0)
        if (linhas and (CANTO.match(linhas[0]) or maiusculas(linhas[0])) and len(linhas[0]) < 30
                and not any(ARGVMENTO.match(l) for l in linhas[1:4])):
            eventos.append(("fw", "header", linhas.pop(0)))
        # fim do poema: "LAVS DEO." e o colofão
        fecho = next((i for i, l in enumerate(linhas) if re.match(r"^\W*(LAVS DEO|FIN)\b", l)), None)
        if fecho is not None:
            linhas, fecho = linhas[:fecho], linhas[fecho:]
        linhas, fw = separar_fw(linhas, seguinte)
        a = next((i for i, l in enumerate(linhas) if ARGVMENTO.match(l)), None)
        if a is not None:
            t = max((i for i in range(a) if CANTO.match(linhas[i])), default=a)
            antes = [l for l in linhas[:t] if letras(l) >= RUIDO]
            titulo = [l for l in linhas[t:a] if letras(l) >= 4]
            depois = [l for l in linhas[a + 1:] if letras(l) >= RUIDO]
            # o argumento é prosa (linhas longas); as estrofes que o seguem na
            # mesma página são as últimas linhas, em blocos de 8
            n = 0
            while (len(depois) - n - VERSOS >= 1
                   and sum(len(l) for l in depois[-n - VERSOS:len(depois) - n]) / VERSOS < 45):
                n += VERSOS
            argumento = depois[:len(depois) - n]
            versos_depois = depois[len(depois) - n:]
            if antes:
                eventos.append(("versos", antes, onde))
            eventos.append(("canto", titulo, argumento, onde))
            if versos_depois:
                eventos.append(("versos", versos_depois, onde))
        else:
            eventos.append(("versos", [l for l in linhas if letras(l) >= RUIDO], onde))
        eventos += [("fw", tipo, texto) for tipo, texto in fw]
        if fecho:
            eventos.append(("fecho", fecho))

    # 2. monta os cantos: os versos se agrupam de 8 em 8, sem passar da página
    destino = PASTA / f"{args.slug}.xml"
    arvore = etree.parse(str(destino), etree.XMLParser(remove_blank_text=True))
    corpo = arvore.find(f"{TEI}text/{TEI}body")
    antigos = {}
    for div in corpo.findall(f"{TEI}div[@type='canto']"):
        n = int(div.get("n"))
        antigos[n] = {"head": div.find(TEI + "head"), "argument": div.find(TEI + "argument"),
                      "lg": {lg.get("n"): lg for lg in div.findall(TEI + "lg")}}
        corpo.remove(div)

    div, canto, numero, mantidas, contagens = None, 0, 0, 0, {}
    pendentes = []          # pb/fw antes do primeiro canto
    def destino_de(el):
        if div is None:
            pendentes.append(el)
        else:
            div.append(el)

    for ev in eventos:
        tipo = ev[0]
        if tipo == "pb":
            destino_de(elemento("pb", facs=ev[1]))
        elif tipo == "fw":
            destino_de(elemento("fw", ev[2], type=ev[1]))
        elif tipo == "fecho":
            div.append(com_lb_hifen("trailer", ev[1]))
        elif tipo == "canto":
            canto += 1
            numero = 0
            div = etree.SubElement(corpo, TEI + "div", type="canto", n=str(canto))
            # a quebra de página e o título corrente vêm antes do título do canto
            # só se nada do canto anterior estiver na página
            for el in pendentes:
                div.append(el)
            pendentes = []
            velho = antigos.get(canto, {})
            if velho.get("head") is not None:
                div.append(velho["head"])
                if velho.get("argument") is not None:
                    div.append(velho["argument"])
            else:
                div.append(com_lb_hifen("head", ev[1]))
                argumento = elemento("argument")
                argumento.append(com_lb_hifen("p", ev[2]))
                div.append(argumento)
        else:
            versos, onde = ev[1], ev[2]
            if div is None:
                avisos.append(f"{onde}: {len(versos)} versos antes do primeiro canto, descartados")
                continue
            for estrofe in estrofes_da_pagina(versos, avisos, onde):
                numero += 1
                lg = elemento("lg", type="estrofe", n=str(numero))
                for verso in estrofe:
                    lg.append(elemento("l", verso))
                div.append(lg)
            contagens[canto] = numero

    # 3. as estrofes já existentes ficam como estavam
    for div in corpo.findall(f"{TEI}div[@type='canto']"):
        velhas = antigos.get(int(div.get("n")), {}).get("lg", {})
        for lg in div.findall(TEI + "lg"):
            velha = velhas.get(lg.get("n"))
            if velha is not None:
                div.replace(lg, velha)
                mantidas += 1

    etree.indent(arvore.getroot(), space="  ")
    arvore.write(str(destino), encoding="UTF-8", xml_declaration=True, pretty_print=True)

    original = estrofes_do_original()
    print(f"{destino.name}: {canto} cantos, {sum(contagens.values())} estrofes "
          f"({mantidas} mantidas do XML), páginas p{paginas[0][0]:03d}-p{paginas[-1][0]:03d}")
    for c in sorted(contagens):
        dif = "" if original.get(c) in (None, contagens[c]) else f"  <- o original tem {original[c]}"
        print(f"  canto {c}: {contagens[c]} estrofes{dif}")
    for aviso in avisos:
        print("aviso:", aviso)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("slug")
    ap.add_argument("txt", help=".txt com as páginas, ou pasta da exportação em PAGE XML")
    ap.add_argument("--canto", type=int)
    ap.add_argument("--estrofe", type=int, help="número da primeira estrofe do trecho")
    ap.add_argument("--folha", type=int, help="folha do Internet Archive da 1ª página")
    ap.add_argument("--estrofes-na-abertura", type=int, default=2,
                    help="estrofes na página de abertura do canto (padrão: 2)")
    ap.add_argument("--desvio", type=int, default=1,
                    help="PAGE XML: folha do Internet Archive = página do Transkribus + desvio (padrão: 1)")
    args = ap.parse_args()
    if Path(args.txt).is_dir():
        return livro_page(args)
    if None in (args.canto, args.estrofe, args.folha):
        ap.error("com um .txt, --canto, --estrofe e --folha são obrigatórios")

    destino = PASTA / f"{args.slug}.xml"
    arvore = etree.parse(str(destino), etree.XMLParser(remove_blank_text=True))
    corpo = arvore.find(f"{TEI}text/{TEI}body")
    div = corpo.find(f"{TEI}div[@type='canto'][@n='{args.canto}']")
    if div is None:
        div = etree.SubElement(corpo, TEI + "div", type="canto", n=str(args.canto))

    # monta os grupos novos: cada um é [pb, fw, lg, lg, lg, fw...]
    novos, numero, avisos, titulo, argumento = [], args.estrofe, [], None, None
    for k, pagina in enumerate(paginas(args.txt)):
        abertura = k == 0 and any(l.strip().upper().startswith(("ARGVMENTO", "ARGUMENTO")) for l in pagina)
        dados = analisar(pagina, abertura, args.estrofes_na_abertura)
        folha = f"n{args.folha + k}"
        if dados["aviso"]:
            avisos.append(f"página {k + 1} ({folha}): {dados['aviso']}")
        grupo = [elemento("pb", facs=folha)]
        if dados["cabecalho"]:
            grupo.append(elemento("fw", dados["cabecalho"], type="header"))
        if abertura:
            titulo = com_lb("head", dados["titulo"])
            argumento = elemento("argument")
            argumento.append(com_lb("p", dados["argumento"]))
        versos = dados["versos"]
        for ini in range(0, len(versos) - len(versos) % VERSOS, VERSOS):
            lg = elemento("lg", type="estrofe", n=str(numero))
            for verso in versos[ini:ini + VERSOS]:
                lg.append(elemento("l", verso.strip()))
            grupo.append(lg)
            numero += 1
        for fw in dados["fw"]:
            tipo = "sig" if re.fullmatch(r"[A-Z]{1,2}\s?\d{0,2}", fw) else "catch"
            grupo.append(elemento("fw", fw, type=tipo))
        novos.append(grupo)
    substituidas = set(range(args.estrofe, numero))

    # grupos já existentes, menos as estrofes substituídas
    existentes, atual = [], None
    for filho in list(div):
        if filho.tag in (TEI + "head", TEI + "argument"):
            continue
        if (titulo is not None and filho.tag == TEI + "pb" and not existentes
                and filho.getprevious() is None):
            div.remove(filho)      # quebra antes do título: será refeita
            continue
        div.remove(filho)
        if filho.tag == TEI + "pb" or atual is None:
            atual = []
            existentes.append(atual)
        if filho.tag == TEI + "lg" and int(filho.get("n", 0)) in substituidas:
            continue
        atual.append(filho)
    existentes = [g for g in existentes if any(e.tag == TEI + "lg" for e in g)]

    def primeira(grupo):
        return min(int(e.get("n")) for e in grupo if e.tag == TEI + "lg")

    if titulo is not None:
        # o título e o argumento estão na 1ª página do trecho: a quebra vem
        # antes. Se o canto já tem título, ele é mantido (pode ter sido
        # revisto à mão); para trocá-lo, apague-o do XML e rode de novo.
        if div.find(TEI + "head") is None:
            for velho in div.findall(TEI + "argument"):
                div.remove(velho)
            div.insert(0, titulo)
            div.insert(1, argumento)
        else:
            avisos.append("o canto já tem título e argumento: mantidos como estão")
        div.insert(0, novos[0].pop(0))
    for grupo in sorted(existentes + [g for g in novos if any(e.tag == TEI + "lg" for e in g)],
                        key=primeira):
        div.extend(grupo)

    etree.indent(arvore.getroot(), space="  ")
    arvore.write(str(destino), encoding="UTF-8", xml_declaration=True, pretty_print=True)
    print(f"{destino.name}: canto {args.canto}, estrofes {args.estrofe}-{numero - 1} "
          f"({len(novos)} páginas, folhas n{args.folha}-n{args.folha + len(novos) - 1})")
    for aviso in avisos:
        print("aviso:", aviso)


if __name__ == "__main__":
    main()
