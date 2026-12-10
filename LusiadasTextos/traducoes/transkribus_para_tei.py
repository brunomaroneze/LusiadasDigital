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


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("slug")
    ap.add_argument("txt")
    ap.add_argument("--canto", type=int, required=True)
    ap.add_argument("--estrofe", type=int, required=True, help="número da primeira estrofe do trecho")
    ap.add_argument("--folha", type=int, required=True, help="folha do Internet Archive da 1ª página")
    ap.add_argument("--estrofes-na-abertura", type=int, default=2,
                    help="estrofes na página de abertura do canto (padrão: 2)")
    args = ap.parse_args()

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
