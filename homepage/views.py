from django.shortcuts import redirect, render
from django.db.models import Max
from django.http import Http404, JsonResponse
from django.conf import settings
from lxml import etree
import os
from .models import Canto, PaginaImagem, PaginaTexto
from .utils.tei import tei_para_html, tei_para_html_comparado, pretextual_para_html
from .utils.indice_estrofes import construir_indice_estrofes
from .utils.interativo import canto_interativo
from .utils import traducoes as trad

def homepage(request):
    return render(request, "homepage.html")

def sobre(request):
    return render(request, "sobre.html")

def autor(request):
    return render(request, "autor.html")

def texto_interativo(request, canto=1):
    """Canto da edição modernizada com as entidades destacadas: ao passar o
    mouse, um painel mostra a ficha de autoridades.xml; os lugares aparecem
    no mapa."""
    if not 1 <= canto <= 10:
        raise Http404("Canto inexistente.")
    try:
        dados, fichas, indice = canto_interativo(canto)
    except (OSError, etree.XMLSyntaxError) as erro:
        raise Http404("Texto interativo indisponível.") from erro
    if dados is None:
        raise Http404("Canto inexistente.")
    return render(request, "poema/interativo.html", {
        "canto": canto,
        "titulo": dados["titulo"],
        "html_canto": dados["html"],
        "fichas": fichas,
        "indice_cantos": indice,
        "cantos": range(1, 11),
        "canto_anterior": canto - 1 if canto > 1 else None,
        "canto_seguinte": canto + 1 if canto < 10 else None,
    })

def traducoes(request):
    """Lista das traduções disponíveis, agrupadas por língua. Com ?t=<slug>
    (a caixa de escolha, sem JavaScript), abre aquela tradução."""
    escolhida = request.GET.get("t", "")
    if escolhida and trad.ler_traducao(escolhida)[0] is not None:
        return redirect("traducao_inicio", slug=escolhida)
    lista = trad.listar_traducoes()
    linguas = {}
    for t in lista:
        linguas.setdefault(t["lingua"] or "outra língua", []).append(t)
    return render(request, "traducoes/index.html", {
        "linguas": sorted(linguas.items()),
        "total": len(lista),
    })


def traducao(request, slug, canto=None):
    """Um canto de uma tradução: o texto traduzido, o fac-símile da edição e,
    ao lado de cada estrofe, o original português (edição modernizada)."""
    meta, cantos = trad.ler_traducao(slug)
    if meta is None:
        raise Http404("Tradução inexistente.")
    if canto is None:
        canto = min(cantos) if cantos else 1
    if not 1 <= canto <= 10:
        raise Http404("Canto inexistente.")
    dados = cantos.get(canto) or {"titulo": "", "argumento": "", "blocos": []}
    pares = trad.pares_do_canto(cantos, canto)
    # folha inicial do fac-símile: a do primeiro bloco do canto
    primeira = next((p["bloco"]["facs"] for p in pares if p["bloco"]["facs"]), "")
    total_pt = len(trad.estrofes_portuguesas(canto))
    return render(request, "traducoes/traducao.html", {
        "traducao": meta,
        "traducoes": trad.listar_traducoes(),
        "canto": canto,
        # (número, estrofes traduzidas) de cada canto, para o menu lateral
        "lista_cantos": [(n, meta["cantos"].get(n, 0)) for n in range(1, 11)],
        "titulo_canto": dados["titulo"],
        "argumento": dados["argumento"],
        "pares": pares,
        # há versos ligados aos do original (@corresp): mostra a dica do clique
        "alinhado": any(p["bloco"]["alinhado"] for p in pares),
        "estrofes_traduzidas": meta["cantos"].get(canto, 0),
        "estrofes_original": total_pt,
        "folha_inicial": primeira,
        "imagem_inicial": trad.url_imagem(meta["ia"], primeira, meta["slug"]),
        "fonte_inicial": trad.url_fonte(meta["ia"], primeira, meta["url_fonte"]),
        # todas as páginas do fac-símile, para as setas ‹ › (traducoes.js)
        "paginas_facsimile": meta["paginas"],
        "canto_anterior": canto - 1 if canto > 1 else None,
        "canto_seguinte": canto + 1 if canto < 10 else None,
    })


def traducao_pretextuais(request, slug):
    """Elementos pré-textuais de uma tradução (folha de rosto, licenças,
    dedicatórias), com o fac-símile ao lado."""
    meta, _ = trad.ler_traducao(slug)
    if meta is None or not meta["pretextuais"]:
        raise Http404("Elementos pré-textuais indisponíveis.")
    primeira = next((s["facs"] for s in meta["pretextuais"] if s["facs"]), "")
    return render(request, "traducoes/traducao.html", {
        "traducao": meta,
        "traducoes": trad.listar_traducoes(),
        "pretextuais": meta["pretextuais"],
        "canto": None,
        "lista_cantos": [(n, meta["cantos"].get(n, 0)) for n in range(1, 11)],
        "folha_inicial": primeira,
        "imagem_inicial": trad.url_imagem(meta["ia"], primeira, meta["slug"]),
        "fonte_inicial": trad.url_fonte(meta["ia"], primeira, meta["url_fonte"]),
        "paginas_facsimile": meta["paginas"],
        "canto_seguinte": 1,
    })


def pretextuais(request):
    """
    Mostra os elementos pré-textuais da edição de 1572 (folha de rosto,
    alvará régio e licença do Santo Ofício), lidos direto do arquivo
    fonte LusiadasDireita.xml -- não depende do banco, então não requer
    nenhuma importação prévia. Falha graciosamente (mostra um aviso em
    vez de derrubar a página) se o arquivo não existir ou estiver
    malformado.
    """
    caminho = os.path.join(settings.BASE_DIR, "LusiadasTextos", "LusiadasDireita.xml")
    html_pretextual = ""
    erro = None

    try:
        parser_xml = etree.XMLParser(remove_blank_text=True)
        with open(caminho, "rb") as f:
            root = etree.parse(f, parser=parser_xml).getroot()

        for elem in root.iter():
            if isinstance(elem.tag, str):
                elem.tag = etree.QName(elem).localname
        etree.cleanup_namespaces(root)

        front = root.find(".//front")
        if front is not None:
            tei_xml_front = etree.tostring(front, encoding="unicode")
            html_pretextual = pretextual_para_html(tei_xml_front)
        else:
            erro = "Não encontrei a seção de elementos pré-textuais no arquivo fonte."
    except FileNotFoundError:
        erro = "Arquivo fonte dos elementos pré-textuais não encontrado."
    except etree.XMLSyntaxError:
        erro = "O arquivo fonte dos elementos pré-textuais está com XML inválido."

    return render(request, "pretextual.html", {
        "titulo": "Elementos pré-textuais",
        "css_extra": "css/pretextual.css",
        "html_pretextual": html_pretextual,
        "erro": erro,
    })

# Opções de leitura disponíveis nas abas de cada coluna (slug, rótulo).
# O slug é o que vai na URL; o rótulo é o que aparece para o leitor.
ABAS_LEITURA = [
    ("modernizado", "Versão modernizada"),
    ("original_a", "Versão original A"),
    ("original_b", "Versão original B"),
    ("imagem_a", "Imagem A"),
    ("imagem_b", "Imagem B"),
]
OPCOES_VALIDAS = [slug for slug, _ in ABAS_LEITURA]

# URLs antigas (/leitura/original/..., /imagem/...) continuam funcionando
ALIASES_LEGADOS = {"original": "original_a", "imagem": "imagem_a"}
PADRAO_ESQ = "modernizado"
PADRAO_DIR = "original_a"


def _normalizar(valor, padrao):
    valor = ALIASES_LEGADOS.get(valor, valor)
    if valor in OPCOES_VALIDAS:
        return valor
    return padrao


def _montar_coluna(canto, pagina_num, opcao):
    """Devolve (tei_xml, pagina_imagem) de uma coluna, conforme a opção escolhida."""
    if opcao.startswith("imagem_"):
        edicao = opcao.split("_")[1].upper()
        imagem = PaginaImagem.objects.filter(
            canto__numero=canto, numero=pagina_num, edicao=edicao
        ).first()
        return "", imagem
    texto = PaginaTexto.objects.filter(
        canto__numero=canto, numero=pagina_num, versao=opcao
    ).first()
    return (texto.tei_xml if texto else ""), None


def _total_paginas(canto):
    """Maior número de página cadastrado para o canto (texto ou imagem)."""
    maior_imagem = PaginaImagem.objects.filter(canto__numero=canto).aggregate(m=Max("numero"))["m"] or 0
    maior_texto = PaginaTexto.objects.filter(canto__numero=canto).aggregate(m=Max("numero"))["m"] or 0
    return max(maior_imagem, maior_texto)


def _renderizar_leitura(request, canto, esq, dir, pagina=None):
    # a página vem da URL (/leitura/.../<pagina>/) ou, se não houver, de ?p=
    try:
        pagina_num = int(pagina if pagina is not None else request.GET.get("p", 1))
    except (TypeError, ValueError):
        pagina_num = 1

    total = _total_paginas(canto)
    pagina_num = max(1, min(pagina_num, total)) if total else 1
    estrofe_alvo = request.GET.get("estrofe")

    tei_esq, imagem_esq = _montar_coluna(canto, pagina_num, esq)
    tei_dir, imagem_dir = _montar_coluna(canto, pagina_num, dir)

    # Duas versões de texto diferentes lado a lado: dá para comparar palavra
    # a palavra (o leitor liga o realce com o botão "Realçar diferenças").
    pode_comparar = not esq.startswith("imagem_") and not dir.startswith("imagem_") and esq != dir
    if pode_comparar:
        html_esq, html_dir, total_diferencas = tei_para_html_comparado(tei_esq, tei_dir)
    else:
        html_esq = tei_para_html(tei_esq) if tei_esq else ""
        html_dir = tei_para_html(tei_dir) if tei_dir else ""
        total_diferencas = 0

    contexto = {
        "canto": canto,
        "pagina_num": pagina_num,
        "total_paginas": total,
        "pagina_anterior": pagina_num - 1 if pagina_num > 1 else None,
        "pagina_seguinte": pagina_num + 1 if pagina_num < total else None,
        "abas": ABAS_LEITURA,
        "esq": esq,
        "dir": dir,
        "html_esq": html_esq,
        "html_dir": html_dir,
        "pode_comparar": pode_comparar,
        "tem_texto": not (esq.startswith("imagem_") and dir.startswith("imagem_")),
        "total_diferencas": total_diferencas,
        "imagem_esq": imagem_esq,
        "imagem_dir": imagem_dir,
        "estrofe_alvo": estrofe_alvo,
    }
    return render(request, "poema/canto.html", contexto)


def canto_index(request, canto):
    paginas = PaginaImagem.objects.filter(canto__numero=canto, edicao="A").order_by("numero")
    return render(request, "poema/canto_index.html", {
        "canto": canto,
        "paginas": paginas
    })


def canto(request, canto):
    return _renderizar_leitura(request, canto, PADRAO_ESQ, PADRAO_DIR)


def leitura(request, canto, conteudo, coluna, pagina=None):
    conteudo = ALIASES_LEGADOS.get(conteudo, conteudo)
    if coluna not in ["esq", "dir"] or conteudo not in OPCOES_VALIDAS:
        raise Http404("Parâmetros de leitura inválidos ou página não encontrada.")

    # ponto de partida: o que a OUTRA coluna já estava mostrando (vem na
    # querystring, preservado pelos links das abas em base.html)
    esq = _normalizar(request.GET.get("esq"), PADRAO_ESQ)
    dir = _normalizar(request.GET.get("dir"), PADRAO_DIR)

    if coluna == "esq":
        esq = conteudo
    else:
        dir = conteudo

    return _renderizar_leitura(request, canto, esq, dir, pagina)


def indice_estrofes_view(request, canto):
    """
    Rota de teste/depuração -- NAO usada por nenhuma pagina ainda.
    Devolve em JSON o mapa {estrofe: pagina} para o canto pedido, para
    conferirmos que o indice bate certo antes de construir a interface
    (a aba lateral de navegacao) em cima dele.

    Exemplo: /canto/1/estrofes/?versao=modernizado
    """
    versao = request.GET.get("versao", "modernizado")
    indice = construir_indice_estrofes(canto_numero=canto, versao=versao)
    return JsonResponse({
        "canto": canto,
        "versao": versao,
        "total_estrofes_encontradas": len(indice),
        "indice": indice,
    })


def listar_cantos_view(request):
    """
    Lista os cantos já cadastrados (numero + titulo), em JSON.
    Usada pela barra de navegação por estrofe (barra-estrofes.js) para montar o
    primeiro passo do menu ("escolha o canto"). Não altera nem depende
    de nenhuma view existente.
    """
    cantos = list(Canto.objects.order_by("numero").values("numero", "titulo"))
    return JsonResponse({"cantos": cantos})
