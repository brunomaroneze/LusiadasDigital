# Traduções d'Os Lusíadas

Esta pasta reúne as traduções em domínio público que o site exibe em
`/traducoes/`. Cada tradução é um arquivo TEI, e o nome do arquivo, sem
`.xml`, é o identificador usado na URL. Por exemplo, `frances1841.xml` aparece
em `/traducoes/frances1841/1/`. Como no texto interativo, a página é gerada a
partir do arquivo, sem passar pelo banco: basta acrescentar ou corrigir um XML.

A página mostra três colunas: a tradução, o fac-símile da página em que está a
estrofe lida e, ao lado de cada estrofe, a estrofe correspondente da edição
modernizada (`LusiadasModernizado.xml`), em letra menor.

## Situação

| Arquivo | Tradução | Fac-símile | Texto |
|---|---|---|---|
| `espanhol1580.xml` | Benito Caldera, Alcalá de Henares, 1580 (verso) | Internet Archive `loslusiadasdeluy00came` | Transkribus, cantos I-X completos (títulos, argumentos, 1.102 estrofes), sem revisão; manual: I.54-56 |
| `espanhol1591.xml` | Henrique Garcés, Madri, 1591 (verso) | PDF da BNP, via [BLPL/UFSC](https://literaturabrasileira.ufsc.br/documentos?id=244863) | manual: elementos pré-textuais e I.1-41 |
| `frances1841.xml` | Ortaire Fournier e Desaules, Paris, 1841 (prosa) | Internet Archive `bub_gb_IbykLJCYNT0C` | OCR automático, não revisado: 1.056 de 1.102 estrofes |

Fontes avaliadas, ainda sem arquivo:

- **Italiano** (anônimo, "N. N. Piemontese", Turim, 1772, em oitava rima):
  Internet Archive `TO0E049985`. O OCR é razoável (o *s* longo sai como *f*),
  mas os parágrafos do OCR não coincidem com as estrofes. A separação terá de
  usar a posição das linhas na página.
- **Latim** (Tomé de Faria, Lisboa, 1622): `lusiadumlibridec00cam`. O item
  `camonivs-ludovicus-lusiadum-libri-decem` é uma cópia das mesmas imagens, do
  mesmo exemplar da John Carter Brown Library, e não traz nada a mais. São
  hexâmetros corridos, numerados de 10 em 10, sem divisão em estrofes. O
  pareamento será por trechos (`n="1-2"`) e precisa ser feito à mão.
- **Francês, 1844** (Paris, Charpentier; tradutor a confirmar na folha de rosto): `bub_gb_P5MUAAAAQAAJ`.
  É prosa, com um parágrafo por estrofe, sem numeração. O OCR é bom; a
  numeração pode seguir a ordem dos parágrafos, conferida pela contagem de
  cada canto.

## Formato do TEI

```xml
<TEI xmlns="http://www.tei-c.org/ns/1.0">
  <teiHeader>
    <fileDesc>
      <titleStmt>
        <title>…</title>
        <respStmt><resp>tradução</resp><persName>Nome do tradutor</persName></respStmt>
      </titleStmt>
      …
      <sourceDesc><bibl>
        <title>…</title><pubPlace>…</pubPlace><publisher>…</publisher><date>1841</date>
        <idno type="archive.org">identificador-do-item</idno>   <!-- ou: -->
        <ref target="https://…">página da fonte do PDF</ref>
      </bibl></sourceDesc>
    </fileDesc>
    <profileDesc>
      <langUsage><language ident="fr">francês</language></langUsage>
      <textClass><keywords scheme="#forma"><term>prosa</term></keywords></textClass>
    </profileDesc>
    <revisionDesc status="ocr"/>   <!-- ocr | draft | published -->
  </teiHeader>
  <text xml:lang="fr">
  <front>                          <!-- opcional: elementos pré-textuais -->
    <pb facs="n5"/>
    <titlePage>…</titlePage>
    <pb facs="n6"/>
    <div type="licencia"><head>…</head><p>…</p></div>
  </front>
  <body>
    <div type="canto" n="1">
      <pb n="1" facs="n75"/>
      <head>CHANT PREMIER</head>
      <argument><p>…</p></argument>
      <p n="1">Je chante… l'uni<pb n="2" facs="n76" break="no"/>vers…</p>
      <lg n="2"><l>…</l><l>…</l></lg>
      <lg n="3-4">…</lg>
    </div>
  </body></text>
</TEI>
```

- **Pareamento:** o `@n` de cada `lg` ou `p` é o número da estrofe do original
  português. Pode ser uma estrofe (`"5"`) ou um intervalo (`"5-7"`), para
  traduções que não seguem a divisão em estrofes. Blocos sem `@n` válido não
  aparecem.
- **Alinhamento verso a verso (opcional):** um `l` da tradução, ou um trecho
  marcado com `seg`, aponta por `@corresp` para os versos portugueses que
  traduz. Os versos de `LusiadasModernizado.xml` têm `xml:id` no padrão
  `l{canto}.{estrofe}.{verso}`, o mesmo das palavras (`w1.1.2.3`):

  ```xml
  <lg n="1">
    <l corresp="../LusiadasModernizado.xml#l1.1.1">LAS armas y varones señalados</l>
    <!-- um verso da tradução para dois do original -->
    <l corresp="../LusiadasModernizado.xml#l1.1.2 ../LusiadasModernizado.xml#l1.1.3">…</l>
  </lg>
  <!-- prosa: trechos dentro do parágrafo -->
  <p n="2"><seg corresp="../LusiadasModernizado.xml#l1.2.1">…</seg> …</p>
  ```

  Vários versos da tradução podem apontar para o mesmo verso português. Na
  página, clicar num verso destaca o grupo ligado nas duas colunas e rola até
  o correspondente, se estiver fora da tela. Ponteiros para outros arquivos são
  ignorados. O `@n` da estrofe continua valendo: o alinhamento fino é uma
  camada a mais, e as estrofes sem `@corresp` aparecem como antes.
- **Páginas:** `pb/@n` é a página impressa, e `pb/@facs` diz onde está a
  imagem. Pode ser uma folha do item do Internet Archive (`n75`, a folha 75,
  contada a partir de 0), uma URL completa ou um arquivo em
  `media/traducoes/<identificador>/` (`p017.jpg`). Uma palavra partida na
  virada da página leva `break="no"`.
- **Elementos pré-textuais:** se o `text` tem um `front`, o menu lateral
  ganha o item "Elementos pré-textuais", acima do canto I. Cada filho do
  `front` (`titlePage`, `div`) vira uma seção da página, e os `pb` entre eles
  e dentro deles mudam o fac-símile. Na folha de rosto, `lb` quebra a linha,
  como no impresso. `fw` (título corrente, assinatura, reclamo) e `note` não
  aparecem.
- **Linhas do impresso:** um `lb` vale um espaço; com `break="no"`, junta as
  duas partes da palavra e tira o hífen. Isso vale para títulos, argumentos,
  prosa e elementos pré-textuais.
- **Situação:** `revisionDesc/@status` controla o aviso ao leitor.
  `ocr` indica "transcrição automática, não revisada"; `draft`, "em revisão";
  `published` não mostra aviso.

## Scripts

### `ocr_para_tei.py`: OCR do Internet Archive para TEI

```sh
python -I LusiadasTextos/traducoes/ocr_para_tei.py frances1841
```

O script baixa o `djvu.xml` do item para `fonte/` (fora do Git) e remove
cabeçalhos, notas e "Digitized by Google". Depois separa cantos e estrofes e
grava o TEI. No fim, mostra por canto as estrofes que faltaram e as
reconhecidas só pela posição.

Na edição francesa, os algarismos romanos das estrofes saem do OCR muito
estropiados (`wii.` = XVII, `JOTS,` = XXIX). Por isso, o script recolhe todos
os candidatos a início de estrofe do canto. Em seguida, escolhe a numeração que
mais concorda com os algarismos legíveis (programação dinâmica), e um erro
isolado não desloca o resto do canto. As estrofes que faltam ficaram coladas à
anterior, com o número ilegível no meio do texto. Para corrigi-las, separe o
`p` no TEI.

Cada edição tem um perfil próprio no script (função com o nome do arquivo). O
perfil indica as folhas do poema, os padrões de cabeçalho e a forma de achar
as estrofes. Para uma edição nova, crie um perfil.

**Atenção:** rodar o script de novo sobrescreve o XML. Quando a revisão
começar, corrija o XML e deixe de rodar o perfil.

### `transkribus_para_tei.py`: páginas transcritas no Transkribus

Para as traduções em verso (Caldera, Garcés, italiano).

**Livro inteiro, em PAGE XML** (o caminho usado em Caldera): exporte o
documento do Transkribus em PAGE XML, descompacte-o nesta pasta (a exportação
de Caldera está em `lusiadas-espanhol-1580/`, fora do Git) e rode:

```sh
python -I LusiadasTextos/traducoes/transkribus_para_tei.py \
    espanhol1580 LusiadasTextos/traducoes/lusiadas-espanhol-1580
python -I LusiadasTextos/traducoes/alinhar.py versos espanhol1580
```

- A página n do Transkribus é a folha n + 1 do Internet Archive (`--desvio`
  muda isso). O poema começa na primeira página com "ARGVMENTO"; cada
  "CANTO …" seguido de "ARGVMENTO" abre um canto, mesmo no meio da página.
- Linhas curtas no meio da página (os números de estrofe escritos à mão na
  margem, borrões) são descartadas. No fim da página, viram assinatura ou
  reclamo. "LAVS DEO." e o colofão viram `trailer`.
- Numa página com um verso a mais, duas linhas curtas vizinhas que juntas
  cabem num verso são juntadas (verso partido pelo Transkribus). O relatório
  lista essas junções, as páginas cuja conta não fecha e os cantos com número
  de estrofes diferente do original (em Caldera, todos batem).
- Estrofes, títulos e argumentos que já estão no XML não são tocados. Assim,
  as correções feitas à mão sobrevivem a uma nova exportação; para trocar uma
  estrofe pelo texto novo do Transkribus, apague-a do XML antes de rodar.
- O *s* longo (`ſ`, ou `$` em alguns modelos) vira `s`.

**Trecho colado num .txt:** exporte o texto do
Transkribus e cole-o num `.txt`, uma página do impresso por bloco, com uma
linha em branco entre as páginas, como em `espanhol1580.txt`.

```sh
python -I LusiadasTextos/traducoes/transkribus_para_tei.py \
    espanhol1580 LusiadasTextos/traducoes/espanhol1580.txt \
    --canto 1 --estrofe 1 --folha 24 --estrofes-na-abertura 2
```

- `--estrofe` é o número da primeira estrofe do trecho, e `--folha` é a folha do
  Internet Archive da primeira página. As páginas seguintes recebem as folhas
  seguintes.
- Em cada página, o título corrente ("CANTO PRIMERO.") vira `fw type="header"`.
  As linhas curtas do fim viram `fw type="sig"` (assinatura: "B 2") ou
  `fw type="catch"` (reclamo: "Cessen"), e o resto são estrofes de 8 versos.
- Na página de abertura do canto, o que vem antes de "ARGVMENTO" é o título
  (`head`), e o que vem depois, até as estrofes, é o argumento. Informe quantas
  estrofes há nessa página: 2 em Caldera.
- O texto entra como está, linha a linha, com `lb` no título e no argumento.
  Marque à mão as palavras partidas (`<lb break="no"/>`).
- Rodar de novo com o mesmo trecho substitui essas estrofes e mantém as outras.
  O título e o argumento já existentes também são mantidos, com as correções
  feitas à mão. Assim, dá para colar mais páginas e rodar outra vez.
- O relatório aponta as páginas cujo número de versos não é múltiplo de 8.
  Isso costuma indicar uma linha partida ou juntada pelo Transkribus.

### `alinhar.py`: alinhamento verso a verso

```sh
python -I LusiadasTextos/traducoes/alinhar.py ids                  # xml:id nos versos do original
python -I LusiadasTextos/traducoes/alinhar.py versos espanhol1591  # primeiro alinhamento de uma tradução
```

- `ids` dá `xml:id` aos versos de `LusiadasModernizado.xml`. Pode rodar de
  novo: só acrescenta os que faltam e para se algum estiver fora de posição.
  Os scripts que regravam o arquivo (`vincular.py`, `enviar_correcoes.py`,
  `marcar_os_lusiadas10.py`) preservam os atributos de `l`; `lematizar.py` não
  roda num arquivo já tokenizado.
- `versos` serve para traduções em oitavas: o verso n de cada estrofe aponta
  para o verso n da mesma estrofe do original. É um ponto de partida para a
  revisão, não um alinhamento conferido: tradutores livres trocam a ordem
  dos versos. Versos que já têm `@corresp` não são tocados, e por isso o
  comando pode rodar de novo depois de novas estrofes transcritas. O
  relatório lista as estrofes que não puderam ser alinhadas assim (número de
  versos diferente do original, estrofes agrupadas).
- Os dois comandos só inserem os atributos no texto do arquivo. O resto
  (recuos, quebras de linha) não muda.

### `pdf_para_imagens.py`: fac-símile em PDF

```sh
python -m pip install pymupdf      # só para este script
python -I LusiadasTextos/traducoes/pdf_para_imagens.py espanhol1591 LusiadasTextos/traducoes/loslusiadasespanol1591.pdf
```

O script grava cada página em `media/traducoes/<identificador>/pNNN.jpg` (1000 px de
largura), e `pNNN` é a página NNN do PDF. Também grava o OCR embutido no PDF em
`fonte/<identificador>_ocr.json`. Os PDFs (`*.pdf` nesta pasta) e `media/` não vão
para o Git. **No servidor, é preciso rodar o script, ou copiar a pasta
`media/traducoes/`, para o fac-símile aparecer.**

## OCR: o que refazer

- **Francês 1841 e 1844:** o OCR do Internet Archive (ABBYY, tipografia do
  século XIX) é bom o bastante para gerar o TEI automaticamente. Falta
  revisar.
- **Italiano 1772:** o OCR é aproveitável. Basta trocar *f* por *s* longo onde
  couber; a revisão pode ser feita sobre o TEI gerado.
- **Espanhol 1580 (Caldera):** o OCR do Internet Archive (Tesseract) é ruim.
  Junta palavras ("losvaronesteñalados"), lê o *s* longo como *f* e mistura
  lixo da página. As imagens, porém, são excelentes (400 ppi, tipo romano
  limpo). Vale refazer o OCR no Transkribus com um modelo de impressos
  antigos, e treinar um modelo próprio a partir de umas 20 a 30 páginas
  corrigidas, se o resultado ainda não bastar. O mesmo modelo deve servir para
  Garcés, de tipografia semelhante.
- **Espanhol 1591 (Garcés):** o PDF já traz uma camada de OCR, de qualidade
  parecida com a de Caldera. As imagens têm resolução menor (cerca de 950 ×
  1270 px), o que também favorece o Transkribus.
- **Latim 1622:** o OCR do Internet Archive é fraco (abreviaturas, ligaduras,
  *s* longo). As imagens são boas. Vale usar o Transkribus.

As traduções em verso de Caldera e Garcés têm três estrofes por página a
partir do Canto I. Assim, depois do OCR, a numeração das estrofes e as
quebras de página podem ser automáticas. Para pôr a revisão no site de
revisões, o caminho mais simples é uma fila por página: a imagem e o texto
lado a lado, como a fila das transcrições de 1572.
