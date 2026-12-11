import re

from django.test import TestCase
from django.urls import reverse

from .models import Canto, PaginaTexto
from .utils.tei import tei_para_html, tei_para_html_comparado


def tei(*estrofes):
    """Monta um TEI mínimo. Cada estrofe é (numero, [versos em XML])."""
    lgs = "".join(
        f'<lg n="{n}">' + "".join(f"<l>{v}</l>" for v in versos) + "</lg>"
        for n, versos in estrofes
    )
    return f'<div type="canto" n="1">{lgs}</div>'


class DiferencasTests(TestCase):
    def comparar(self, a, b):
        return tei_para_html_comparado(tei((1, [a])), tei((1, [b])))

    def test_palavra_diferente_e_marcada_nos_dois_lados(self):
        html_a, html_b, total = self.comparar("edificáram novo Reino", "edificarão novo Reino")
        self.assertEqual(total, 1)
        self.assertIn('<span class="dif">edificáram</span> novo Reino', html_a)
        self.assertIn('<span class="dif">edificarão</span> novo Reino', html_b)

    def test_versos_iguais_nao_recebem_marcacao(self):
        html_a, html_b, total = self.comparar("As armas e os barões", "As armas e os barões")
        self.assertEqual(total, 0)
        self.assertNotIn("dif", html_a + html_b)

    def test_so_pontuacao_e_nivel_leve(self):
        html_a, html_b, _ = self.comparar("força humana:", "força humana.")
        self.assertIn('<span class="dif dif--leve">:</span>', html_a)
        self.assertIn('<span class="dif dif--leve">.</span>', html_b)

    def test_hifenizacao_e_nivel_leve(self):
        html_a, html_b, _ = self.comparar("praya Lusi-tana,", "praya Lusitana,")
        self.assertIn("dif--leve", html_a)
        self.assertIn("dif--leve", html_b)
        self.assertNotIn('class="dif"', html_a + html_b)

    def test_palavra_a_mais_marca_so_o_lado_que_a_tem(self):
        html_a, html_b, total = self.comparar("E entre gente remota", "entre gente remota")
        self.assertEqual(total, 1)
        self.assertIn('<span class="dif">E</span>', html_a)
        self.assertNotIn("dif", html_b)

    def test_quebra_de_linha_lb_e_preservada(self):
        html_a, html_b, _ = self.comparar('os ba-<lb break="no"/>rões novos', "os barões velhos")
        self.assertIn("<br>", html_a)  # <lb/> continua virando <br>
        # "ba-" + <lb/> + "rões" x "barões": só hifenização, nível leve, nos dois pedaços
        self.assertIn('<span class="dif dif--leve">ba-</span><br><span class="dif dif--leve">rões</span>', html_a)
        self.assertIn('<span class="dif">novos</span>', html_a)
        self.assertIn('<span class="dif">velhos</span>', html_b)

    def test_estrofes_sao_pareadas_pelo_numero_e_versos_pela_posicao(self):
        a = tei((1, ["um", "dois"]), (2, ["tres", "quatro"]))
        b = tei((2, ["tres", "QUATRO"]), (1, ["um", "dois"]))  # ordem trocada
        html_a, html_b, total = tei_para_html_comparado(a, b)
        self.assertEqual(total, 1)
        self.assertIn('<span class="dif">quatro</span>', html_a)
        self.assertIn('<span class="dif">QUATRO</span>', html_b)

    def test_estrofe_sem_par_nao_quebra(self):
        a = tei((1, ["um"]), (2, ["dois"]))
        b = tei((1, ["um"]))
        _, _, total = tei_para_html_comparado(a, b)
        self.assertEqual(total, 0)

    def test_html_continua_com_estrutura_de_estrofe_e_verso(self):
        html_a, _, _ = self.comparar("um dois", "um tres")
        self.assertIn('class="estrofe"', html_a)
        self.assertIn('data-estrofe="1"', html_a)
        self.assertIn('class="verso"', html_a)

    def test_xml_invalido_nao_levanta_excecao(self):
        html_a, html_b, total = tei_para_html_comparado("<lg>", tei((1, ["ok"])))
        self.assertIn("aviso-erro", html_a)
        self.assertEqual(total, 0)

    def test_sem_comparacao_html_e_igual_ao_de_antes(self):
        xml = tei((1, ["um dois"]))
        self.assertEqual(tei_para_html(xml), tei_para_html_comparado(xml, xml)[0])


class EdicaoTokenizadaTests(TestCase):
    """Edição modernizada com <w>/<pc> e vínculos ao Dicionário de Peixoto e Pinto."""

    VERSO = (
        '<w lemma="o" lemmaRef="dicionarioPeixotoPinto.xml#o" cert="high">As</w> '
        '<w lemma="arma" lemmaRef="dicionarioPeixotoPinto.xml#arma">armas</w> '
        '<w lemmaRef="dicionarioPeixotoPinto.xml#e dicionarioPeixotoPinto.xml#e-2">e</w>'
        '<pc>,</pc> <persName ref="autoridades.xml#marte"><w>Marte</w></persName>'
    )

    def test_espacos_entre_palavras_sao_mantidos(self):
        html = tei_para_html(tei((1, [self.VERSO])))
        texto = re.sub(r"<[^>]+>", "", html)
        self.assertIn("As armas e, Marte", texto)

    def test_palavra_leva_os_verbetes(self):
        html = tei_para_html(tei((1, [self.VERSO])))
        self.assertIn('<span class="palavra" data-verbete="arma" data-lema="arma">armas</span>', html)
        self.assertIn('data-verbete="e e-2"', html)
        self.assertNotIn("lemmaRef", html)

    def test_indentacao_entre_estrofes_nao_vira_texto(self):
        xml = '<div type="canto" n="1">\n  <lg n="1">\n    <l><w>As</w> <w>armas</w></l>\n  </lg>\n</div>'
        html = tei_para_html(xml)
        self.assertNotIn("\n", html)


class LeituraViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        canto = Canto.objects.create(numero=1, titulo="Canto Primeiro")
        PaginaTexto.objects.create(canto=canto, numero=1, versao="original_a", tei_xml=tei((1, ["praya Lusi-tana"])))
        PaginaTexto.objects.create(canto=canto, numero=1, versao="original_b", tei_xml=tei((1, ["praia Lusitana"])))

    def url(self, esq, dir):
        return reverse("leitura", args=[1, esq, "esq"]) + f"?p=1&dir={dir}"

    def test_duas_versoes_mostram_botao_e_contagem(self):
        r = self.client.get(self.url("original_a", "original_b"))
        self.assertContains(r, "alternar-diferencas")
        self.assertContains(r, 'class="dif')
        self.assertTrue(r.context["pode_comparar"])

    def test_mesma_versao_nos_dois_lados_nao_compara(self):
        r = self.client.get(self.url("original_a", "original_a"))
        self.assertNotContains(r, "alternar-diferencas")
        self.assertFalse(r.context["pode_comparar"])

    def test_coluna_de_imagem_nao_compara(self):
        r = self.client.get(self.url("original_a", "imagem_a"))
        self.assertNotContains(r, "alternar-diferencas")


# ---------------------------------------------------------------------------
# Importação de todos os cantos + relatório de integridade
# ---------------------------------------------------------------------------
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from lxml import etree

from .utils.importacao import ESTROFES_ESPERADAS, carregar_xml, verificar_integridade


def estrofe_xml(n, versos=8, texto="verso"):
    ls = "".join(f"<l>{texto} {n}.{i}</l>" for i in range(1, versos + 1))
    return f'<lg type="estrofe" n="{n}">{ls}</lg>'


def arquivo_tei(pasta, nome, cantos):
    """cantos: lista de (n_do_atributo, [estrofes em XML])."""
    divs = "".join(
        f'<div type="canto" n="{n}"><head>Canto {n}</head>{"".join(estrofes)}</div>'
        for n, estrofes in cantos
    )
    caminho = Path(pasta) / nome
    caminho.write_text(f'<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body>{divs}</body></text></TEI>', encoding="utf-8")
    return caminho


class IntegridadeTests(TestCase):
    def verificar(self, cantos, esperados=None):
        with tempfile.TemporaryDirectory() as pasta:
            root = carregar_xml(arquivo_tei(pasta, "t.xml", cantos))
        return verificar_integridade(root, esperados or {1: 2, 2: 2})

    def mensagens(self, problemas):
        return " | ".join(str(p) for p in problemas)

    def test_arquivo_sem_problemas(self):
        problemas = self.verificar([("1", [estrofe_xml(1), estrofe_xml(2)]), ("2", [estrofe_xml(1), estrofe_xml(2)])])
        self.assertEqual(problemas, [])

    def test_canto_com_n_errado_e_apontado(self):
        problemas = self.verificar([("1", [estrofe_xml(1), estrofe_xml(2)]), ("8", [estrofe_xml(1), estrofe_xml(2)])])
        self.assertIn('posição 2 está marcado n="8"', self.mensagens(problemas))

    def test_estrofes_com_1_7_e_9_versos(self):
        problemas = self.verificar([
            ("1", [estrofe_xml(1, 1), estrofe_xml(2, 9)]),
            ("2", [estrofe_xml(1, 7), estrofe_xml(2)]),
        ])
        texto = self.mensagens(problemas)
        self.assertIn("estrofe 1 tem 1 verso(s)", texto)
        self.assertIn("fragmento", texto)  # dica para estrofe de 1 verso
        self.assertIn("estrofe 2 tem 9 verso(s)", texto)
        self.assertIn("estrofe 1 tem 7 verso(s)", texto)

    def test_numeracao_repetida_e_com_lacuna(self):
        problemas = self.verificar([("1", [estrofe_xml(1), estrofe_xml(3), estrofe_xml(3)]), ("2", [estrofe_xml(1), estrofe_xml(2)])])
        texto = self.mensagens(problemas)
        self.assertIn("repetido: 3 aparece 2 vezes", texto)
        self.assertIn("falta(m) 2", texto)
        self.assertIn("3 estrofes (esperado: 2)", texto)

    def test_arquivo_parcial_e_informativo(self):
        problemas = self.verificar([("1", [estrofe_xml(1), estrofe_xml(2)])])
        self.assertTrue(any(p.nivel == "INFO" and "arquivo parcial" in p.mensagem for p in problemas))
        self.assertFalse(any(p.nivel == "ERRO" for p in problemas))


class ImportarTudoTests(TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        dois = [estrofe_xml(1), estrofe_xml(2), estrofe_xml(3)]
        arquivo_tei(self.pasta.name, "LusiadasModernizado.xml", [("1", dois), ("2", dois)])
        arquivo_tei(self.pasta.name, "LusiadasEsquerda.xml", [("1", dois)])          # parcial
        arquivo_tei(self.pasta.name, "LusiadasDireita.xml", [("1", dois), ("8", dois)])  # 2º canto com n errado

    def rodar(self, *extra):
        saida = StringIO()
        call_command("importar_tudo", "--pasta", self.pasta.name, "--cantos", "1", "2", *extra, stdout=saida)
        return saida.getvalue()

    def rodar_todos(self, *extra):
        saida = StringIO()
        call_command("importar_tudo", "--pasta", self.pasta.name, *extra, stdout=saida)
        return saida.getvalue()

    def test_importa_as_tres_versoes_usando_a_posicao_do_canto(self):
        saida = self.rodar()
        self.assertEqual(Canto.objects.count(), 2)
        self.assertEqual(PaginaTexto.objects.filter(versao="modernizado").count(), 4)  # 2 cantos x 2 págs
        self.assertEqual(PaginaTexto.objects.filter(versao="original_a").count(), 2)   # só o canto 1
        # o <div n="8"> do arquivo B foi gravado como canto 2
        self.assertTrue(PaginaTexto.objects.filter(versao="original_b", canto__numero=2).exists())
        self.assertFalse(Canto.objects.filter(numero=8).exists())
        self.assertIn('marcado n="8"', saida)

    def test_so_relatorio_nao_grava_nada(self):
        saida = self.rodar("--so-relatorio")
        self.assertEqual(PaginaTexto.objects.count(), 0)
        self.assertIn("nada foi gravado", saida)

    def test_rodar_de_novo_atualiza_sem_duplicar(self):
        self.rodar()
        total = PaginaTexto.objects.count()
        self.rodar()
        self.assertEqual(PaginaTexto.objects.count(), total)

    def test_remove_paginas_que_deixaram_de_existir_no_xml(self):
        self.rodar()
        arquivo_tei(
            self.pasta.name,
            "LusiadasModernizado.xml",
            [("1", [estrofe_xml(1)]), ("2", [estrofe_xml(1), estrofe_xml(2)])],
        )

        self.rodar()

        self.assertEqual(
            PaginaTexto.objects.filter(canto__numero=1, versao="modernizado").count(),
            1,
        )
        self.assertEqual(
            PaginaTexto.objects.filter(canto__numero=2, versao="modernizado").count(),
            1,
        )

    def test_remove_canto_ausente_de_todos_os_xmls(self):
        self.rodar()
        for nome in (
            "LusiadasModernizado.xml",
            "LusiadasEsquerda.xml",
            "LusiadasDireita.xml",
        ):
            arquivo_tei(self.pasta.name, nome, [("1", [estrofe_xml(1)])])

        self.rodar_todos()

        self.assertFalse(Canto.objects.filter(numero=2).exists())
        self.assertFalse(PaginaTexto.objects.filter(canto__numero=2).exists())

    def test_filtro_de_cantos_preserva_registros_fora_do_escopo(self):
        self.rodar()
        canto = Canto.objects.create(numero=3, titulo="Canto fora do escopo")
        PaginaTexto.objects.create(
            canto=canto,
            numero=1,
            versao="modernizado",
            tei_xml=tei((1, ["texto preservado"])),
        )

        self.rodar()

        self.assertTrue(
            PaginaTexto.objects.filter(canto=canto, versao="modernizado").exists()
        )

    def test_relatorio_pode_ser_salvo_em_arquivo(self):
        destino = Path(self.pasta.name) / "relatorio.txt"
        self.rodar("--so-relatorio", "--relatorio", str(destino))
        self.assertIn("LusiadasDireita.xml", destino.read_text(encoding="utf-8"))

    def test_importar_canto_continua_funcionando(self):
        caminho = Path(self.pasta.name) / "LusiadasModernizado.xml"
        call_command("importar_canto", "1", str(caminho), "--versao", "modernizado", stdout=StringIO())
        self.assertEqual(PaginaTexto.objects.filter(canto__numero=1, versao="modernizado").count(), 2)


# ---------------------------------------------------------------------------
# Paginação real, pelas <pb facs="..."> dos originais
# ---------------------------------------------------------------------------
from django.test import override_settings

from .models import PaginaImagem
from .utils.indice_estrofes import construir_indice_estrofes


def arquivo_paginado(pasta, nome, prefixo):
    """2 cantos; a 2ª página tem o fim do canto 1 e o começo do canto 2.

    pág. 1: canto 1, estrofes 1-2 | pág. 2: c1 e3 + c2 e1 | pág. 3: c2 e2
    """
    pb = lambda i: f'<pb facs="../img/{prefixo}{i:03d}.jpg"/>'
    corpo = (
        pb(1)
        + f'<div type="canto" n="1"><head>Canto 1</head>{estrofe_xml(1)}{estrofe_xml(2)}'
        + f'<fw type="catch">x</fw>{pb(2)}{estrofe_xml(3)}</div>'
        + f'<div type="canto" n="2"><head>Canto 2</head>{estrofe_xml(1)}{pb(3)}{estrofe_xml(2)}</div>'
    )
    caminho = Path(pasta) / nome
    caminho.write_text(f'<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body>{corpo}</body></text></TEI>', encoding="utf-8")


class PaginacaoRealTests(TestCase):
    def setUp(self):
        self.raiz = tempfile.TemporaryDirectory()
        self.addCleanup(self.raiz.cleanup)
        raiz = Path(self.raiz.name)
        self.pasta = raiz / "textos"
        self.pasta.mkdir()
        (raiz / "img").mkdir()
        self.media = raiz / "media"
        tres = [estrofe_xml(1), estrofe_xml(2), estrofe_xml(3)]
        arquivo_tei(self.pasta, "LusiadasModernizado.xml", [("1", tres), ("2", tres[:2])])
        arquivo_paginado(self.pasta, "LusiadasEsquerda.xml", "E")
        arquivo_paginado(self.pasta, "LusiadasDireita.xml", "D")
        for i in (1, 2, 3):
            (raiz / "img" / f"E{i:03d}.jpg").write_bytes(b"jpg")
        for i in (1, 2):  # falta a D003
            (raiz / "img" / f"D{i:03d}.jpg").write_bytes(b"jpg")

    def rodar(self, *extra):
        saida = StringIO()
        with override_settings(MEDIA_ROOT=str(self.media)):
            call_command("importar_tudo", "--pasta", str(self.pasta), *extra, stdout=saida)
        return saida.getvalue()

    def estrofes(self, canto, numero, versao):
        tei = PaginaTexto.objects.get(canto__numero=canto, numero=numero, versao=versao).tei_xml
        raiz = etree.fromstring(tei)
        return [(int(lg.getparent().get("n")), int(lg.get("n"))) for lg in raiz.iter("lg")]

    def test_paginas_seguem_as_pb_e_a_pagina_compartilhada_vai_para_os_dois_cantos(self):
        self.rodar()
        for versao in ("original_a", "original_b", "modernizado"):
            self.assertEqual(PaginaTexto.objects.filter(canto__numero=1, versao=versao).count(), 2)
            self.assertEqual(PaginaTexto.objects.filter(canto__numero=2, versao=versao).count(), 2)
            self.assertEqual(self.estrofes(1, 1, versao), [(1, 1), (1, 2)])
            self.assertEqual(self.estrofes(1, 2, versao), [(1, 3), (2, 1)])
            self.assertEqual(self.estrofes(2, 1, versao), [(1, 3), (2, 1)])
            self.assertEqual(self.estrofes(2, 2, versao), [(2, 2)])

    def test_imagens_sao_copiadas_e_associadas(self):
        saida = self.rodar()
        img = PaginaImagem.objects.get(canto__numero=2, numero=1, edicao="A")
        self.assertEqual(img.imagem.name, "facsimile/img/E002.jpg")
        self.assertTrue((self.media / "facsimile" / "img" / "E002.jpg").exists())
        self.assertEqual(PaginaImagem.objects.filter(edicao="A").count(), 4)
        # D003 não existe: a página fica sem imagem B e o comando avisa
        self.assertFalse(PaginaImagem.objects.filter(canto__numero=2, numero=2, edicao="B").exists())
        self.assertIn("D003.jpg", saida)

    def test_sem_imagens(self):
        self.rodar("--sem-imagens")
        self.assertEqual(PaginaImagem.objects.count(), 0)

    def test_por_pagina_forca_paginacao_sintetica(self):
        self.rodar("--por-pagina", "1", "--sem-imagens")
        self.assertEqual(PaginaTexto.objects.filter(canto__numero=1, versao="original_a").count(), 3)

    def test_indice_de_estrofes_ignora_o_outro_canto_da_pagina(self):
        self.rodar("--sem-imagens")
        self.assertEqual(construir_indice_estrofes(1, "original_a"), {1: 1, 2: 1, 3: 2})
        self.assertEqual(construir_indice_estrofes(2, "original_a"), {1: 1, 2: 2})

    def test_leitura_mostra_texto_ao_lado_da_imagem(self):
        self.rodar()
        r = self.client.get(reverse("leitura", args=[2, "original_a", "esq"]) + "?p=1&dir=imagem_a")
        self.assertContains(r, "facsimile/img/E002.jpg")
        self.assertContains(r, 'data-estrofe="3"')


class TextoInterativoTests(TestCase):
    """Texto interativo, gerado de LusiadasModernizado.xml e autoridades.xml."""

    FICHAS = {"jesus_cristo": {}, "david": {}}

    def verso(self, conteudo):
        from lxml import etree
        from .utils.interativo import _verso_html
        el = etree.fromstring(f'<l xmlns="http://www.tei-c.org/ns/1.0">{conteudo}</l>')
        usadas = set()
        return _verso_html(el, self.FICHAS, usadas), usadas

    def test_entidade_vira_destaque_com_a_ficha(self):
        html, usadas = self.verso(
            '<w>O</w> <rs type="person" ref="autoridades.xml#jesus_cristo"><w>Filho</w> <w>de</w> '
            '<persName type="hist" ref="autoridades.xml#david"><w>David</w></persName></rs><pc>,</pc>')
        self.assertEqual(
            html,
            'O <span class="entidade person" data-id="jesus_cristo" tabindex="0">Filho de '
            '<span class="entidade hist" data-id="david" tabindex="0">David</span></span>,')
        self.assertEqual(usadas, {"jesus_cristo", "david"})

    def test_entidade_sem_ficha_nao_abre_painel(self):
        html, usadas = self.verso('<persName type="hist"><w>Afonsos</w></persName>')
        self.assertEqual(html, '<span class="entidade hist sem-ficha">Afonsos</span>')
        self.assertEqual(usadas, set())

    def test_texto_e_escapado(self):
        html, _ = self.verso('<w>A&amp;B</w> <w>&lt;i&gt;</w>')
        self.assertEqual(html, "A&amp;B &lt;i&gt;")

    def test_coordenadas_aceitam_virgula(self):
        from .utils.interativo import _coordenadas
        self.assertEqual(_coordenadas("-20.0, 47.0 "), (-20.0, 47.0))
        self.assertEqual(_coordenadas("39.0 -9.0"), (39.0, -9.0))
        self.assertEqual(_coordenadas(""), (None, None))

    def test_todos_os_cantos_abrem_com_destaques(self):
        for canto in range(1, 11):
            r = self.client.get(reverse("texto_interativo", args=[canto]))
            self.assertEqual(r.status_code, 200, canto)
            self.assertContains(r, 'class="entidade', msg_prefix=f"canto {canto}")
            self.assertContains(r, 'id="autoridades"')

    def test_canto_i_tem_as_marcacoes_do_prototipo(self):
        r = self.client.get(reverse("texto_interativo", args=[1]))
        self.assertContains(r, "Canto Primeiro")
        self.assertContains(r, 'data-id="jupiter" tabindex="0">Padre</span>')
        self.assertIn("jupiter", r.context["fichas"])

    def test_inicio_leva_ao_canto_i(self):
        r = self.client.get(reverse("texto_interativo_inicio"))
        self.assertEqual(r.context["canto"], 1)

    def test_canto_inexistente(self):
        self.assertEqual(self.client.get("/interativo/11/").status_code, 404)

    def test_pagina_inicial_tem_o_link(self):
        r = self.client.get(reverse("homepage"))
        self.assertContains(r, f'href="{reverse("texto_interativo", args=[1])}" class="nav-item">Texto interativo</a>')

    def test_pagina_usa_o_layout_do_site(self):
        r = self.client.get(reverse("texto_interativo", args=[2]))
        self.assertContains(r, 'class="nav-fixa"')
        self.assertContains(r, 'class="menu-cantos"')
        self.assertContains(r, f'href="{reverse("texto_interativo", args=[2])}" aria-current="page">II</a>')
        self.assertContains(r, '<div class="estrofe" id="estrofe-1" data-estrofe="1"><div class="verso">')

    def test_barra_do_site_tem_o_link(self):
        link = f'<a href="{reverse("texto_interativo", args=[1])}" class="nav-interativo">texto interativo</a>'
        for url in (reverse("canto_index", args=[1]), reverse("texto_interativo", args=[3])):
            self.assertContains(self.client.get(url), link, msg_prefix=url)

    def test_menu_lateral_sem_elementos_pretextuais(self):
        r = self.client.get(reverse("texto_interativo", args=[1]))
        self.assertNotContains(r, "Elementos pré-textuais")
        self.assertContains(self.client.get(reverse("canto_index", args=[1])), "Elementos pré-textuais")

    def test_indice_para_a_barra_de_estrofes(self):
        r = self.client.get(reverse("texto_interativo", args=[4]))
        indice = r.context["indice_cantos"]
        self.assertEqual([c["numero"] for c in indice], list(range(1, 11)))
        self.assertEqual(indice[0]["titulo"], "Canto Primeiro")
        self.assertEqual(indice[0]["estrofes"], 106)
        self.assertContains(r, 'id="indice-interativo"')
        canto_iv = r.content.decode().count('<div class="estrofe" id="estrofe-')
        self.assertEqual(indice[3]["estrofes"], canto_iv)


# ---------------------------------------------------------------------------
# Traduções (/traducoes/)
# ---------------------------------------------------------------------------
from pathlib import Path
import sys
from contextlib import redirect_stdout
from unittest import mock

from .utils import traducoes as trad

TEI_TRADUCAO = """<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0">
  <teiHeader><fileDesc>
    <titleStmt><title>Teste</title>
      <respStmt><resp>tradução</resp><persName>Fulano</persName></respStmt></titleStmt>
    <publicationStmt><p/></publicationStmt>
    <sourceDesc><bibl><title>Les Lusiades</title><pubPlace>Paris</pubPlace><date>1841</date>
      <idno type="archive.org">item</idno></bibl></sourceDesc>
  </fileDesc>
  <profileDesc><langUsage><language ident="fr">francês</language></langUsage></profileDesc>
  <revisionDesc status="ocr"/></teiHeader>
  <text xml:lang="fr">
  <front>
    <pb n="" facs="n8"/>
    <titlePage><docTitle>LES LUSIADES</docTitle><docImprint>Paris,<lb/><name>Gosselin</name></docImprint></titlePage>
    <pb n="" facs="n9"/>
    <div type="dedication"><head>Au roi</head><p>Ma-<lb break="no"/>jesté <pb facs="n9b"/>fin.</p>
      <lg><l>Vers de dédicace</l></lg><fw type="catch">CHANT</fw></div>
  </front>
  <body>
    <div type="canto" n="1">
      <pb n="1" facs="n10"/>
      <head>CHANT PRE<lb break="no"/>MIER DES<lb/>LUSIADES</head>
      <argument><p>Argu-<lb break="no"/>ment<lb/>du chant.</p></argument>
      <p n="1"><seg corresp="../LusiadasModernizado.xml#l1.1.1">Je chante</seg> <pb n="2" facs="n11"/> les combats.</p>
      <p n="2">Je chante la mémoire, l'uni<pb n="3" facs="n12" break="no"/>vers.</p>
      <lg n="3-4"><l corresp="../LusiadasModernizado.xml#l1.3.1 ../LusiadasModernizado.xml#l1.3.2">Vers un</l><pb n="4" facs="n13"/><l corresp="outro.xml#l1.4.1">Vers deux</l></lg>
      <p n="x">sem número: ignorado</p>
    </div>
  </body></text>
</TEI>"""


class TraducoesTests(TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        Path(self.pasta.name, "teste1841.xml").write_text(TEI_TRADUCAO, encoding="utf-8")
        Path(self.pasta.name, "quebrado.xml").write_text("<TEI>", encoding="utf-8")
        patch = mock.patch.object(trad, "pasta", return_value=Path(self.pasta.name))
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(self.pasta.cleanup)

    def test_intervalo_de_estrofes(self):
        self.assertEqual(trad.estrofes_do_bloco("5"), [5])
        self.assertEqual(trad.estrofes_do_bloco("5-7"), [5, 6, 7])
        self.assertEqual(trad.estrofes_do_bloco("7-5"), [])
        self.assertEqual(trad.estrofes_do_bloco("x"), [])

    def test_urls_do_facsimile(self):
        self.assertEqual(trad.url_imagem("item", "n80"),
                         "https://archive.org/download/item/page/n80_w1000.jpg")
        self.assertTrue(trad.url_imagem("", "p017.jpg", "espanhol1591")
                        .endswith("traducoes/espanhol1591/p017.jpg"))
        self.assertEqual(trad.url_imagem("", "../segredo.jpg", "x"), "")
        self.assertEqual(trad.url_imagem("", "n80"), "")

    def test_lista_ignora_xml_quebrado(self):
        lista = trad.listar_traducoes()
        self.assertEqual([t["slug"] for t in lista], ["teste1841"])
        self.assertEqual(lista[0]["lingua"], "francês")
        self.assertEqual(lista[0]["tradutores"], ["Fulano"])
        self.assertEqual(lista[0]["cantos"], {1: 4})

    def test_blocos_paginas_e_pareamento(self):
        meta, cantos = trad.ler_traducao("teste1841")
        blocos = cantos[1]["blocos"]
        self.assertEqual([b["estrofes"] for b in blocos], [[1], [2], [3, 4]])
        # cada bloco começa na página corrente: a 1ª antes do head, depois as do meio
        self.assertEqual([b["facs"] for b in blocos], ["n10", "n11", "n12"])
        self.assertEqual(blocos[2]["rotulo"], "3–4")
        self.assertIn('class="quebra-pagina" data-facs="n11"', blocos[0]["html"])
        self.assertIn('uni<button', blocos[1]["html"])       # break="no": sem espaço
        # as páginas do front vêm antes das do canto ("n9b" não é folha válida: fica fora)
        self.assertEqual([p["facs"] for p in meta["paginas"]],
                         ["n8", "n9", "n10", "n11", "n12", "n13"])
        self.assertEqual(cantos[1]["titulo"], "CHANT PREMIER DES LUSIADES")
        self.assertEqual(cantos[1]["argumento"], "Argument du chant.")
        pares = trad.pares_do_canto(cantos, 1)
        self.assertEqual(pares[2]["portugues"][0][0], 3)
        self.assertTrue(pares[0]["portugues"][0][1][0]["texto"].startswith("As armas"))
        self.assertEqual(pares[0]["portugues"][0][1][0]["id"], "l1.1.1")

    def test_pagina_da_traducao(self):
        r = self.client.get(reverse("traducao", args=["teste1841", 1]))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'class="par"', count=3)
        self.assertContains(r, "Transcrição automática")
        self.assertContains(r, 'id="paginas-facsimile"')
        self.assertContains(r, 'lang="fr"')

    def test_alinhamento_verso_a_verso(self):
        _, cantos = trad.ler_traducao("teste1841")
        blocos = cantos[1]["blocos"]
        self.assertIn('<span class="trecho-alinhado" data-corresp="l1.1.1">Je chante</span>',
                      blocos[0]["html"])
        self.assertIn('<div class="verso" data-corresp="l1.3.1 l1.3.2">Vers un</div>', blocos[2]["html"])
        # ponteiro para outro arquivo: ignorado
        self.assertIn('<div class="verso">Vers deux</div>', blocos[2]["html"])
        self.assertEqual([b["alinhado"] for b in blocos], [True, False, True])
        r = self.client.get(reverse("traducao", args=["teste1841", 1]))
        self.assertContains(r, 'class="dica-alinhamento"')
        self.assertContains(r, 'data-verso="l1.3.2"')

    def test_sem_alinhamento_nao_mostra_dica(self):
        Path(self.pasta.name, "teste1841.xml").write_text(
            re.sub(r' corresp="[^"]*"', "", TEI_TRADUCAO), encoding="utf-8")
        r = self.client.get(reverse("traducao", args=["teste1841", 1]))
        self.assertNotContains(r, 'class="dica-alinhamento"')
        self.assertNotContains(r, "data-corresp")

    def test_canto_sem_texto_e_inexistentes(self):
        r = self.client.get(reverse("traducao", args=["teste1841", 2]))
        self.assertContains(r, "ainda não foi transcrito")
        self.assertEqual(self.client.get("/traducoes/teste1841/11/").status_code, 404)
        self.assertEqual(self.client.get("/traducoes/nada/").status_code, 404)

    def test_indice_e_escolha_sem_javascript(self):
        r = self.client.get(reverse("traducoes"))
        self.assertContains(r, reverse("traducao_inicio", args=["teste1841"]))
        r = self.client.get(reverse("traducoes") + "?t=teste1841")
        self.assertRedirects(r, reverse("traducao_inicio", args=["teste1841"]))

    def test_links_no_menu_e_na_pagina_inicial(self):
        self.assertContains(self.client.get(reverse("homepage")), reverse("traducoes"))
        self.assertContains(self.client.get(reverse("sobre")), reverse("traducoes"))

    def test_elementos_pretextuais(self):
        meta, _ = trad.ler_traducao("teste1841")
        secoes = meta["pretextuais"]
        self.assertEqual([s["facs"] for s in secoes], ["n8", "n9"])
        self.assertIn('class="folha-rosto"', secoes[0]["html"])
        self.assertIn("Paris,<br>", secoes[0]["html"])            # na folha de rosto, lb quebra a linha
        self.assertIn("Majesté", secoes[1]["html"])               # lb break="no" junta e tira o hífen
        self.assertIn('class="estrofe-pretextual"', secoes[1]["html"])
        self.assertNotIn("CHANT", secoes[1]["html"])              # fw (reclamo) não aparece

    def test_pagina_dos_pretextuais_e_link_no_menu(self):
        url = reverse("traducao_pretextuais", args=["teste1841"])
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "par--pretextual", count=2)
        self.assertContains(r, 'data-canto="pretextuais"')
        r = self.client.get(reverse("traducao", args=["teste1841", 1]))
        self.assertContains(r, f'href="{url}" class="item-pretextuais"')
        self.assertContains(r, "← Elementos pré-textuais")

    def test_traducao_sem_front_nao_tem_pretextuais(self):
        Path(self.pasta.name, "semfront.xml").write_text(
            TEI_TRADUCAO.replace(TEI_TRADUCAO[TEI_TRADUCAO.index("<front>"):TEI_TRADUCAO.index("</front>") + 8], ""),
            encoding="utf-8")
        self.assertEqual(self.client.get("/traducoes/semfront/pretextuais/").status_code, 404)
        self.assertNotContains(self.client.get("/traducoes/semfront/1/"), "item-pretextuais")


class TranskribusTests(TestCase):
    """LusiadasTextos/traducoes/transkribus_para_tei.py"""

    def setUp(self):
        import importlib.util
        caminho = Path(__file__).resolve().parents[1] / "LusiadasTextos" / "traducoes" / "transkribus_para_tei.py"
        spec = importlib.util.spec_from_file_location("transkribus_para_tei", caminho)
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)

    def test_pagina_comum(self):
        pagina = ["CANTO PRIMERO."] + [f"verso de prueba {i}" for i in range(24)] + ["B 2"]
        dados = self.mod.analisar(pagina, False, 2)
        self.assertEqual(dados["cabecalho"], "CANTO PRIMERO.")
        self.assertEqual(len(dados["versos"]), 24)
        self.assertEqual(dados["fw"], ["B 2"])
        self.assertEqual(dados["aviso"], "")

    def test_pagina_de_abertura(self):
        pagina = (["CANTO PRI", "MERO DE LOS LVSIADAS", "ARGVMENTO.", "¶ Enel primero canto",
                   "se trata el consejo."] + [f"verso de prueba {i}" for i in range(16)] + ["B", "Cessen"])
        dados = self.mod.analisar(pagina, True, 2)
        self.assertEqual(dados["titulo"], ["CANTO PRI", "MERO DE LOS LVSIADAS"])
        self.assertEqual(len(dados["argumento"]), 2)
        self.assertEqual(len(dados["versos"]), 16)
        self.assertEqual(dados["fw"], ["B", "Cessen"])

    def test_verso_a_mais_gera_aviso(self):
        pagina = ["CANTO PRIMERO."] + [f"verso de prueba {i}" for i in range(25)]
        self.assertIn("25 versos", self.mod.analisar(pagina, False, 2)["aviso"])

    def test_verso_curto_no_fim_nao_vira_reclamo(self):
        pagina = ["CANTO PRIMERO."] + [f"verso de prueba {i}" for i in range(23)] + ["y Odando."]
        dados = self.mod.analisar(pagina, False, 2)
        self.assertEqual(len(dados["versos"]), 24)
        self.assertEqual(dados["fw"], [])


class AlinharTests(TestCase):
    """LusiadasTextos/traducoes/alinhar.py"""

    ORIGINAL = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader/><text><body>
<div type="canto" n="1">
  <lg type="estrofe" n="1"><l>a</l>
    <l>b</l></lg>
  <lg type="estrofe" n="2"><l>c</l><l>d</l></lg>
</div></body></text></TEI>
"""
    TRADUCAO = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader/><text>
<front><lg><l>dedicatoria</l></lg></front><body>
<div type="canto" n="1">
  <lg n="1"><l>A</l><lb/><l rend="x">B</l></lg>
  <lg n="2"><l>C</l></lg>
  <lg n="3-4"><l>E</l></lg>
</div></body></text></TEI>
"""

    def setUp(self):
        import importlib.util
        caminho = Path(__file__).resolve().parents[1] / "LusiadasTextos" / "traducoes" / "alinhar.py"
        spec = importlib.util.spec_from_file_location("alinhar", caminho)
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        base = Path(self.pasta.name)
        (base / "traducoes").mkdir()
        self.original = base / "LusiadasModernizado.xml"
        self.original.write_bytes(self.ORIGINAL.replace("\n", "\r\n").encode("utf-8"))
        self.traducao = base / "traducoes" / "teste.xml"
        self.traducao.write_bytes(self.TRADUCAO.encode("utf-8"))
        for nome, valor in (("ORIGINAL", self.original), ("AQUI", base / "traducoes")):
            p = mock.patch.object(self.mod, nome, valor)
            p.start()
            self.addCleanup(p.stop)

    def rodar(self, *argumentos):
        saida = StringIO()
        with mock.patch.object(sys, "argv", ["alinhar.py", *argumentos]), redirect_stdout(saida):
            self.mod.main()
        return saida.getvalue()

    def test_ids_no_original_sem_mudar_o_resto(self):
        self.assertIn("4 xml:id novos", self.rodar("ids"))
        texto = self.original.read_bytes().decode("utf-8")
        self.assertIn('<l xml:id="l1.1.1">a</l>\r\n    <l xml:id="l1.1.2">b</l>', texto)
        self.assertIn('<l xml:id="l1.2.2">d</l>', texto)
        self.assertIn("já têm xml:id", self.rodar("ids"))

    def test_alinha_oitavas_e_respeita_o_que_ja_existe(self):
        saida = self.rodar("versos", "teste")
        texto = self.traducao.read_text(encoding="utf-8")
        self.assertIn('<l corresp="../LusiadasModernizado.xml#l1.1.1">A</l><lb/>'
                      '<l rend="x" corresp="../LusiadasModernizado.xml#l1.1.2">B</l>', texto)
        self.assertIn("<l>dedicatoria</l>", texto)       # o front fica de fora
        self.assertIn("1 estrofes alinhadas", saida)
        self.assertIn("1.2: 1 versos na tradução, 2 no original", saida)
        self.assertIn("1.3-4: estrofes agrupadas", saida)
        # alinhamento revisado à mão não é sobrescrito
        self.traducao.write_text(texto.replace("#l1.1.2", "#l1.1.1"), encoding="utf-8")
        self.assertIn("1 já estavam alinhadas", self.rodar("versos", "teste"))
        self.assertEqual(self.traducao.read_text(encoding="utf-8").count("#l1.1.1"), 2)
