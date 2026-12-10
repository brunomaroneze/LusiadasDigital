"""Converte o OCR do Internet Archive de uma tradução d'Os Lusíadas em TEI.

Lê o djvu.xml do item (páginas > parágrafos > linhas, com coordenadas),
remove cabeçalhos, rodapés e notas, separa os cantos e as estrofes e grava um
TEI no formato que o site lê (ver README.md desta pasta). Cada estrofe recebe
`n` = número da estrofe portuguesa correspondente, e cada página um
`<pb n="página impressa" facs="nFOLHA"/>`, que liga o texto ao fac-símile.

O resultado é uma transcrição automática, NÃO revisada: o cabeçalho TEI
registra isso (`revisionDesc/@status="ocr"`), e o site avisa o leitor.

Uso (na raiz do repositório):
    python -I LusiadasTextos/traducoes/ocr_para_tei.py frances1841
    python -I LusiadasTextos/traducoes/ocr_para_tei.py italiano1772

O djvu.xml é baixado para fonte/ na primeira vez (não vai para o Git).
O relatório no fim lista, por canto, as estrofes que faltaram.
"""
import itertools
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from lxml import etree

PASTA = Path(__file__).resolve().parent
FONTE = PASTA / "fonte"
TEI_NS = "http://www.tei-c.org/ns/1.0"
XML_NS = "http://www.w3.org/XML/1998/namespace"

# número de estrofes de cada canto no original (LusiadasModernizado.xml)
ESTROFES_PT = [106, 113, 143, 104, 100, 99, 87, 99, 95, 156]

# ---------------------------------------------------------------------------
# Leitura do djvu.xml
# ---------------------------------------------------------------------------


def baixar(ia_id, nome):
    FONTE.mkdir(exist_ok=True)
    destino = FONTE / f"{ia_id}_djvu.xml"
    if not destino.exists():
        url = f"https://archive.org/download/{ia_id}/{urllib.parse.quote(nome)}"
        print("baixando", url)
        urllib.request.urlretrieve(url, destino)
    return destino


def paginas(caminho, primeira, ultima):
    """Gera (folha, [parágrafo]), em que parágrafo = [linha] e linha =
    {"texto", "y0", "y1", "x0"} (coordenadas em pixels da imagem)."""
    arvore = etree.parse(str(caminho), etree.XMLParser(huge_tree=True, recover=True))
    for folha, obj in enumerate(arvore.iter("OBJECT")):
        if folha < primeira:
            continue
        if folha > ultima:
            break
        paragrafos = []
        for p in obj.iter("PARAGRAPH"):
            linhas = []
            for l in p.iter("LINE"):
                palavras = list(l.iter("WORD"))
                texto = " ".join((w.text or "").strip() for w in palavras).strip()
                if not texto:
                    continue
                # coords = "x0,y1,x1,y0[,base]" (y1 = base da palavra)
                cs = [list(map(int, w.get("coords").split(",")[:4])) for w in palavras]
                linhas.append({"texto": texto,
                               "x0": min(c[0] for c in cs),
                               "y0": min(c[3] for c in cs),
                               "y1": max(c[1] for c in cs)})
            if linhas:
                paragrafos.append(linhas)
        yield folha, paragrafos


# ---------------------------------------------------------------------------
# Limpeza de texto
# ---------------------------------------------------------------------------

def juntar_linhas(linhas):
    """Une as linhas de um parágrafo em prosa, desfazendo a hifenização."""
    texto = ""
    for linha in linhas:
        linha = linha.strip()
        if not texto:
            texto = linha
        elif texto.endswith("-") and linha[:1].islower():
            texto = texto[:-1] + linha
        else:
            texto += " " + linha
    return normalizar(texto)


def normalizar(texto):
    texto = re.sub(r"\s+", " ", texto)
    texto = re.sub(r"\s+([,.;:!?)])", r"\1", texto)   # espaço antes de pontuação
    texto = re.sub(r"([(])\s+", r"\1", texto)
    return texto.strip()


ROMANO = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
# leituras possíveis de cada caractere de um algarismo romano mal lido pelo
# OCR: "vu" = VII, "xli" = XLI, "VIL" = VII, "ix*" = IX
LEITURAS = {"I": ["I", "L"], "l": ["I", "L"], "L": ["L", "I"], "1": ["I"], "|": ["I"],
            "!": ["I"], "i": ["I"], "ï": ["I"], "í": ["I"], "J": ["I"], "j": ["I"],
            "T": ["I"], "V": ["V"], "v": ["V"], "Y": ["V"], "y": ["V"],
            "U": ["V", "II"], "u": ["V", "II", "LI"], "X": ["X"], "x": ["X"], "C": ["C"],
            "c": ["C"], "m": ["III"], "n": ["II"], "w": ["X", "VV"], "W": ["X", "VV"]}


def _valor(algarismos):
    total = 0
    for a, b in zip(algarismos, algarismos[1:] + " "):
        v = ROMANO[a]
        total += -v if b in ROMANO and ROMANO[b] > v else v
    return total


def romanos(token):
    """Valores que um algarismo romano lido pelo OCR pode ter. Um caractere
    estranho no fim ("LXXé") é ignorado."""
    if len(token) > 1 and token[-1] not in LEITURAS:
        token = token[:-1]
    opcoes = [LEITURAS.get(c) for c in token]
    if not token or None in opcoes:
        return set()
    valores = set()
    for combinacao in itertools.product(*opcoes):
        valores.add(_valor("".join(combinacao)))
    return valores


PALAVRAS_CURTAS = {"il", "le", "la", "les", "et", "un", "une", "de", "je", "ne", "se", "on", "ce",
                   "en", "tu", "or", "si", "ou", "oh", "ah", "ô", "o", "a", "à", "y", "mais", "car",
                   "dit", "lui", "moi", "toi", "vous", "nous", "qui", "que", "puis", "ainsi", "alors"}


def parece_algarismo(token):
    """O token pode ser um algarismo romano, mesmo ilegível ("JOTS", "\\i")?
    Exclui palavras curtas do texto e tokens com vogais que não i/u."""
    if romanos(token):
        return True
    t = token.lower()
    if len(t) > 6 or t in PALAVRAS_CURTAS or t.isdigit():
        return False
    return not re.search(r"[aeoéèêàâ]", t) or (token.isupper() and len(t) <= 5)


# início de estrofe numerada: algarismo (às vezes ilegível), pontuação, um
# pouco de sujeira do OCR ("t>", "♦>", "*") e o começo do texto em maiúscula
INICIO_ESTROFE = re.compile(
    r"^[»«\"'•♦*\s]*(\S{1,7}?)"
    r"(?:\s?[.,;:*)]+[^\w\s]{0,3}\s*(?:[a-z]?[>»*♦]\s*)?(?=[»«\"A-ZÀ-ÝÉ0-9])|\s+(?=[»«A-ZÀ-Ý]))(.*)$")


def colar_algarismo(linha):
    """'XL vu. Là' -> 'XLvu. Là': o OCR às vezes parte o algarismo em dois."""
    return re.sub(r"^([»«\"'•♦*\s]*[IVXLCivxlc]{1,4}) ([IVXLCivxlcunm]{1,4}[.,*])", r"\1\2", linha)


def romanos_ou_ilegivel(linha):
    m = INICIO_ESTROFE.match(colar_algarismo(linha))
    return bool(m) and parece_algarismo(m.group(1))


def numerar(candidatos, total):
    """Escolhe o número de cada candidato a início de estrofe de um canto.

    candidatos: lista de (leituras, fim_de_frase), em que leituras é o
    conjunto de valores possíveis do algarismo (vazio se ilegível) e
    fim_de_frase diz se o texto anterior terminava uma frase. Devolve, para
    cada candidato, o número da estrofe que ele abre ou None (o candidato é
    continuação da estrofe anterior).

    Programação dinâmica: os números crescem de 1 em 1; pular estrofes custa
    caro, e a numeração que mais concorda com os algarismos legíveis vence.
    Assim, um algarismo mal lido não desloca o resto do canto."""
    NEG = float("-inf")
    m = len(candidatos)
    # melhor[j][k]: melhor pontuação com os j primeiros candidatos e última estrofe k
    melhor = [[NEG] * (total + 1) for _ in range(m + 1)]
    volta = [[None] * (total + 1) for _ in range(m + 1)]
    melhor[0][0] = 0.0
    for j, (leituras, fim_de_frase) in enumerate(candidatos):
        for k in range(total + 1):
            atual = melhor[j][k]
            if atual == NEG:
                continue
            # continuação
            if atual > melhor[j + 1][k]:
                melhor[j + 1][k], volta[j + 1][k] = atual, (k, None)
            # abre a estrofe k + 1 + pulo
            for pulo in range(0, 4):
                novo = k + 1 + pulo
                if novo > total:
                    break
                if novo in leituras:
                    ganho = 3.0
                elif not leituras:
                    ganho = 1.0 if fim_de_frase else -1.0
                else:
                    ganho = -1.0 if fim_de_frase else -3.0
                ganho -= 2.5 * pulo
                if atual + ganho > melhor[j + 1][novo]:
                    melhor[j + 1][novo], volta[j + 1][novo] = atual + ganho, (k, novo)
    # estrofes que faltam no fim também custam
    k = max(range(total + 1), key=lambda k: melhor[m][k] - 2.5 * (total - k))
    numeros = [None] * m
    for j in range(m, 0, -1):
        k_anterior, numero = volta[j][k]
        numeros[j - 1] = numero
        k = k_anterior
    return numeros


# ---------------------------------------------------------------------------
# Perfis de edição
# ---------------------------------------------------------------------------

ORDINAIS_FR = ["PREMIER", "SECOND", "TROISI", "QUATRI", "CINQUI",
               "SIXI", "SEPTI", "HUITI", "NEUVI", "DIXI"]


def frances1841():
    """Les Lusiades, trad. Ortaire Fournier e Desaules (Paris, Gosselin, 1841).
    Prosa, com as estrofes numeradas em romanos ("I.", "II."...)."""
    cfg = {
        "ia": "bub_gb_IbykLJCYNT0C",
        "djvu": "bub_gb_IbykLJCYNT0C_djvu.xml",
        "folhas": (75, 324),
        "lingua": ("fr", "francês"),
        "forma": "prosa",
        "titulo": "Les Lusiades",
        "tradutores": ["Ortaire Fournier", "Desaules"],
        "local": "Paris", "editora": "Charles Gosselin", "data": "1841",
    }
    cabecalho = re.compile(
        r"^(\S{1,4}\s+)?(LES\s+\S{0,2}[UJ]\S*|CHANT\s+\S{1,5}[.,]?)\s*\S{0,4}\s*\S{0,4}\s*$")
    numero_pagina = re.compile(r"\b(\d{1,3})\b")
    nota = re.compile(r"^[(\[]\s*[\dIl]{1,2}\s*[)\]]|^\*")

    # 1ª passada: para cada canto, a sequência de quebras de página e
    # parágrafos, marcando os que podem abrir uma estrofe
    itens_por_canto = {}   # n -> {"head", "argumento", "itens": [...]}
    canto = None
    for folha, paragrafos in paginas(baixar(cfg["ia"], cfg["djvu"]), *cfg["folhas"]):
        pagina_impressa = ""
        corpo = []
        for i, linhas in enumerate(paragrafos):
            texto = juntar_linhas(l["texto"] for l in linhas)
            if "Digitized by" in texto or re.fullmatch(r"[\W\d\s]{0,6}", texto):
                continue
            if ((i <= 1 or i == len(paragrafos) - 1) and cabecalho.match(texto)
                    and not any(o in texto for o in ORDINAIS_FR)):
                m = numero_pagina.search(texto)
                pagina_impressa = m.group(1) if m else pagina_impressa
                continue
            # o OCR às vezes junta duas estrofes num parágrafo: separa-as
            bloco = []
            for linha in linhas:
                t = linha["texto"]
                if bloco and re.search(r"[.!?»;]\s*$", bloco[-1]) and romanos_ou_ilegivel(t):
                    corpo.append(juntar_linhas(bloco))
                    bloco = []
                bloco.append(t)
            corpo.append(juntar_linhas(bloco))

        if canto is not None:
            canto["itens"].append(("pb", {"n": pagina_impressa, "facs": f"n{folha}"}))
        pb_da_folha = ("pb", {"n": pagina_impressa, "facs": f"n{folha}"})
        for texto in corpo:
            titulo = re.match(r"^(\d+\s+)?CHANT\s+(\S+)", texto.upper())
            if titulo and any(titulo.group(2).startswith(o) for o in ORDINAIS_FR):
                n = next(k + 1 for k, o in enumerate(ORDINAIS_FR) if titulo.group(2).startswith(o))
                if canto is not None and canto["itens"] and canto["itens"][-1][0] == "pb":
                    canto["itens"].pop()        # a página é do canto novo
                canto = itens_por_canto.setdefault(n, {
                    "head": f"CHANT {titulo.group(2).rstrip('.,')}", "pb": pb_da_folha,
                    "argumento": [], "itens": [], "no_argumento": False})
                continue
            if canto is None or nota.match(texto):
                continue
            if texto.upper().startswith("ARGUMENT"):
                canto["no_argumento"] = True
                continue
            texto = colar_algarismo(texto)
            m = INICIO_ESTROFE.match(texto)
            if m and parece_algarismo(m.group(1)):
                canto["no_argumento"] = False
                canto["itens"].append(("cand", romanos(m.group(1)), m.group(2), texto))
            elif canto["no_argumento"]:
                canto["argumento"].append(texto)
            else:
                canto["itens"].append(("txt", texto))

    # 2ª passada: numera os candidatos e monta as estrofes
    cantos, avisos = {}, []
    for n, c in itens_por_canto.items():
        total = ESTROFES_PT[n - 1]
        candidatos, ultimo_texto = [], ""
        for item in c["itens"]:
            if item[0] == "cand":
                candidatos.append((item[1], not ultimo_texto
                                   or bool(re.search(r"[.!?»;:]\s*$", ultimo_texto))))
                ultimo_texto = item[3]
            elif item[0] == "txt":
                ultimo_texto = item[1]
        numeros = iter(numerar(candidatos, total))
        estrofes, atual, pendente = {}, None, None
        for item in c["itens"]:
            if item[0] == "pb":
                if atual is None:
                    pendente = item
                else:
                    atual.append(item)
                continue
            numero = next(numeros) if item[0] == "cand" else None
            if numero is not None:
                if item[1] and numero not in item[1]:
                    avisos.append(f"canto {n}: estrofe {numero} lida como {sorted(item[1])[:3]}")
                elif not item[1]:
                    avisos.append(f"canto {n}: estrofe {numero} reconhecida pela posição")
                quebra = puxar_pb(atual) or pendente
                pendente = None
                atual = [quebra, item[2]] if quebra else [item[2]]
                estrofes[numero] = atual
            elif atual is not None:
                atual.append(item[3] if item[0] == "cand" else item[1])
        # chamadas de nota "(1)" no meio do texto
        for k, partes in estrofes.items():
            estrofes[k] = [re.sub(r"\s*\(\s*[\dIl]{1,2}\s*\)", "", p) if isinstance(p, str) else p
                           for p in partes]
        cantos[n] = {"head": c["head"], "pb": c["pb"], "argumento": c["argumento"],
                     "estrofes": estrofes}
    return cfg, cantos, avisos


def puxar_pb(partes):
    """Se a estrofe anterior terminou numa quebra de página, a quebra é do
    começo da próxima: tira-a do fim e a devolve."""
    if partes and isinstance(partes[-1], tuple):
        return partes.pop()
    return None


PERFIS = {"frances1841": frances1841}


# ---------------------------------------------------------------------------
# Saída TEI
# ---------------------------------------------------------------------------

def el(pai, nome, texto=None, **atributos):
    e = etree.SubElement(pai, f"{{{TEI_NS}}}{nome}", {k: v for k, v in atributos.items() if v})
    if texto:
        e.text = texto
    return e


def gravar_tei(slug, cfg, cantos):
    raiz = etree.Element(f"{{{TEI_NS}}}TEI", nsmap={None: TEI_NS})
    cab = el(raiz, "teiHeader")
    fd = el(cab, "fileDesc")
    ts = el(fd, "titleStmt")
    el(ts, "title", f"{cfg['titulo']} ({cfg['lingua'][1]}, {cfg['data']})")
    el(ts, "author", "Luís de Camões")
    for t in cfg["tradutores"]:
        r = el(ts, "respStmt")
        el(r, "resp", "tradução")
        el(r, "persName", t)
    ps = el(fd, "publicationStmt")
    el(ps, "p", "Lusíadas Digital. Transcrição automática a partir do OCR do Internet Archive, "
                "gerada por LusiadasTextos/traducoes/ocr_para_tei.py. Não revisada.")
    sd = el(fd, "sourceDesc")
    bibl = el(sd, "bibl")
    el(bibl, "title", cfg["titulo"])
    el(bibl, "pubPlace", cfg["local"])
    el(bibl, "publisher", cfg["editora"])
    el(bibl, "date", cfg["data"])
    el(bibl, "idno", cfg["ia"], type="archive.org")
    enc = el(cab, "encodingDesc")
    el(enc, "p", "Cada estrofe (lg ou p) traz em @n o número da estrofe do original "
                 "português a que corresponde (\"5\" ou um intervalo, \"5-7\"). Cada pb traz em "
                 "@n a página impressa e em @facs a folha do item do Internet Archive (\"n80\").")
    prof = el(cab, "profileDesc")
    lu = el(prof, "langUsage")
    el(lu, "language", cfg["lingua"][1], ident=cfg["lingua"][0])
    tc = el(prof, "textClass")
    el(el(tc, "keywords", scheme="#forma"), "term", cfg["forma"])
    rd = el(cab, "revisionDesc", status="ocr")
    el(rd, "change", "Conversão automática do OCR; aguarda revisão.")

    texto = el(raiz, "text")
    texto.set(f"{{{XML_NS}}}lang", cfg["lingua"][0])
    corpo = el(texto, "body")
    for n in sorted(cantos):
        c = cantos[n]
        div = el(corpo, "div", type="canto", n=str(n))
        if c.get("pb"):
            el(div, "pb", **c["pb"][1])
        el(div, "head", c["head"])
        if c["argumento"]:
            arg = el(div, "argument")
            el(arg, "p", " ".join(c["argumento"]))
        for numero in sorted(c["estrofes"]):
            bloco = el(div, "p" if cfg["forma"] == "prosa" else "lg", n=str(numero))
            anterior = None
            partes = c["estrofes"][numero]
            for i, parte in enumerate(partes):
                # palavra partida na virada da página: "uni-" <pb/> "vers"
                if (isinstance(parte, tuple) and 0 < i < len(partes) - 1
                        and isinstance(partes[i - 1], str) and partes[i - 1].endswith("-")
                        and isinstance(partes[i + 1], str) and partes[i + 1][:1].islower()):
                    parte = ("pb", dict(parte[1], **{"break": "no"}))
                    if anterior is None:
                        bloco.text = bloco.text.rstrip()[:-1]
                    else:
                        anterior.tail = anterior.tail.rstrip()[:-1]
                if isinstance(parte, tuple):
                    anterior = el(bloco, "pb", **parte[1])
                    anterior.tail = "" if parte[1].get("break") == "no" else " "
                elif anterior is None:
                    bloco.text = ((bloco.text or "") + " " + parte).strip() + " "
                else:
                    anterior.tail = (anterior.tail or "") + parte + " "
            # tira o espaço sobrando no fim
            ultimo = bloco[-1] if len(bloco) else None
            if ultimo is not None and ultimo.tail:
                ultimo.tail = ultimo.tail.rstrip()
            elif bloco.text:
                bloco.text = bloco.text.rstrip()
    etree.indent(raiz, space="  ")
    destino = PASTA / f"{slug}.xml"
    destino.write_bytes(etree.tostring(raiz, xml_declaration=True, encoding="UTF-8", pretty_print=True))
    return destino


def relatorio(cantos, avisos):
    for n in range(1, 11):
        c = cantos.get(n)
        if not c:
            print(f"canto {n}: AUSENTE")
            continue
        faltam = [k for k in range(1, ESTROFES_PT[n - 1] + 1) if k not in c["estrofes"]]
        extras = [k for k in c["estrofes"] if k > ESTROFES_PT[n - 1]]
        print(f"canto {n}: {len(c['estrofes'])}/{ESTROFES_PT[n - 1]} estrofes"
              + (f"; faltam {faltam}" if faltam else "")
              + (f"; além do original: {extras}" if extras else ""))
    for a in avisos:
        print("aviso:", a)


def main():
    sys.stdout.reconfigure(encoding="utf-8")   # python -I ignora PYTHONIOENCODING
    if len(sys.argv) != 2 or sys.argv[1] not in PERFIS:
        sys.exit(f"uso: ocr_para_tei.py {{{'|'.join(PERFIS)}}}")
    slug = sys.argv[1]
    cfg, cantos, avisos = PERFIS[slug]()
    destino = gravar_tei(slug, cfg, cantos)
    print("gravado:", destino)
    relatorio(cantos, avisos)


if __name__ == "__main__":
    main()
