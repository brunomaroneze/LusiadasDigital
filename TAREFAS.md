# Tarefas de revisão humana

Este arquivo lista as revisões humanas pendentes do projeto. Os números são os
da extração de 5/12/2026 (branch `feat-dicPeixoto`). Eles diminuem à medida
que as decisões são registradas e os scripts rodam de novo.

A coluna **Site** indica se a tarefa tem, ou pode ter, uma fila no site de
revisão (testes.lusiadasdigital.org/revisao). As filas do dicionário ficam em
`/revisao/dicionario/`.

| Situação | Tarefa | Tamanho | Onde | Site |
|---|---|---|---|---|
| em andamento | 0. Transcrições das edições A e B de 1572 | — | site de revisão | já está |
| pronta para começar | 1. Citações do dicionário | 944 citações (381 já aceitas em bloco) | site ou `revisao_citacoes.xlsx` | **fila pronta** |
| pronta para começar | 2. Texto dos verbetes (OCR) | 586 verbetes ruins em 335 páginas, além dos sinalizados | `revisao_verbetes.csv` | sim |
| pronta para começar | 3. Escolha entre homógrafos | 5.834 palavras (sem o/os/a/as/em/que) | site | **fila pronta** |
| depois da 1 | 4. Palavras sem verbete | 1.705 formas (3.932 ocorrências) | `revisao_vinculos.csv` | sim |
| por amostragem | 5. Conferência dos vínculos automáticos | 41.333 palavras (`medium` e `low`) | `LusiadasModernizado.xml` | em parte |
| por amostragem | 6. Lemas do spaCy | 55.248 palavras, 111 sem lema | `revisao_lemas.csv` | em parte |
| com a coordenação | 7. Decisões de critério | — | este arquivo | não |

Os arquivos de revisão ficam em `LusiadasTextos/dicionario/`, salvo indicação
em contrário.

---

## 1. Citações do dicionário

O dicionário remete cada palavra às estrofes em que ela ocorre, como em
"(7.62)". Em 1.328 citações, a palavra não foi achada na estrofe citada da
edição modernizada.

**Situação em 5/12/2026:** as 381 citações com estrofe sugerida (grupo 1)
foram conferidas por amostragem pela coordenação e aceitas em bloco, com
`planilha_citacoes.py aceitar-sugestoes`. Em 5 delas, a palavra continua
ausente mesmo na estrofe corrigida. São verbetes fundidos pelo OCR (por
exemplo, "Apartar" dentro de "Aparelhar") e passam para o item 2. As **944
restantes** (grupos 2 e 3) estão na fila do site. Não use a planilha e o site
ao mesmo tempo para as mesmas linhas: a equipe trabalha no site e a planilha
fica como alternativa local.

- **Planilha:** `revisao_citacoes.xlsx`. Cada linha traz um link para a página
  do dicionário (Internet Archive e imagem local), a abonação, o texto da
  estrofe citada e, se houver, a estrofe onde o verso foi achado.
- **Grupo 1 (381):** há sugestão de estrofe, quase sempre um dígito mal lido
  pelo OCR (8.62 → 7.62). Basta escolher "aceitar sugestão".
- **Grupo 2 (491):** há abonação, mas sem sugestão. Pode ser:
  - variante de leitura ("abundancias" × "abastanças");
  - grafia diferente ("Dea" × "Deia"): escolher "referência certa";
  - uso gramatical em que a palavra falta de propósito: escolher "palavra
    omitida";
  - erro de OCR na referência: escolher "corrigir estrofe" e preencher a
    estrofe correta.
- **Grupo 3 (456):** referências das listas "V. cantos", sem abonação. É
  preciso conferir na imagem da página. Tem prioridade menor.
- **Decisões possíveis:**
  - aceitar sugestão;
  - corrigir estrofe (preencher "estrofe correta" no formato `7.62`);
  - referência certa;
  - variante textual;
  - palavra omitida;
  - remover (erro de OCR);
  - dúvida (explicar no comentário).
- **Verbetes fundidos** (só no site de revisão): às vezes o OCR juntou dois
  verbetes num só. Por exemplo, "Acusar" ficou dentro de "Acumular", e a
  abonação de "acusar" parece ser de "acumular". Na tela da citação, escolha
  "Dois ou mais verbetes lidos como um só" e escreva a entrada que ficou
  junto ("Acusar"), como aparece na definição. A decisão vai para
  `correcoes_verbetes.csv`. Ao enviar as correções, `correcoes.py` separa o
  verbete a partir dessa palavra: ela e o que vem depois viram um verbete
  novo. Com três verbetes fundidos, registre as duas entradas que ficaram
  juntas.
- **Registrar:** `python -I LusiadasTextos/dicionario/planilha_citacoes.py registrar`.
  As decisões vão para `correcoes_citacoes.csv` (versionado). O comando refaz
  o dicionário, os vínculos e a planilha, que passa a mostrar só o que falta.
  A planilha pode ser dividida entre pessoas por grupo ou por faixa de
  páginas.

## 2. Texto dos verbetes (OCR)

O texto do dicionário saiu do OCR e tem erros. Alguns exemplos: palavras
coladas ("oImperioeas"), letras trocadas ("Hiscudos") e números ilegíveis nas
listas "V. cantos". Cada `entry` tem `@cert`: `high` (2.929), `medium`
(1.563) e `low` (586).

- **`revisao_verbetes.csv`:** 1.831 verbetes com problemas detectados, cada
  um com link para a página:
  - 900 abonações sem referência;
  - 385 verbetes sem nenhuma referência ao poema;
  - 328 entradas com caracteres estranhos;
  - 236 entradas fora da ordem alfabética (podem ser entradas falsas);
  - 175 linhas que o script devolveu ao verbete anterior;
  - 140 entradas sem vírgula.
- **Primeiro, uma amostra.** Antes da revisão linha a linha, convém examinar
  umas 20 páginas para separar dois tipos de erro: **erros de estrutura**
  (entrada falsa, verbetes fundidos, abonação tratada como nota), que se
  corrigem melhor ajustando `extrair_verbetes.py`, e **erros de letra**,
  que são revisão humana.
- **Atenção:** `dicionarioPeixotoPinto.xml` é regenerado a cada execução do
  extrator. Correções feitas direto no XML se perdem. Enquanto não houver um
  registro próprio para o texto dos verbetes, como o de citações, anote-as
  numa planilha.

## 3. Escolha entre homógrafos

Quando a palavra pode ser de mais de um verbete homógrafo e o script não
decidiu, o `@lemmaRef` aponta para o grupo (`superEntry`). São exemplos os 6
verbetes "Que", "Mar (1)" e "Mar (2)", e os 7 "Peito". Isso afeta 10.815
palavras.

- **Formas ignoradas:** por decisão da coordenação, "o", "os", "a", "as",
  "em" e "que" não vão para revisão (4.981 palavras) e continuam ligadas ao
  grupo. A lista fica em `IGNORAR_HOMOGRAFOS`, em
  `LusiadasTextos/dicionario/correcoes.py`.
- **Caso do "da":** não entra na fila. Na edição modernizada, o verbo vem
  sempre acentuado ("dá", 32 ocorrências, ligadas a "Dar"). As 487
  ocorrências de "da" estão ligadas ao verbete "Da" (contração).
- **Fila do site:** 5.834 palavras. As ocorrências da mesma palavra vêm em
  sequência, e "e" (2.195) e "se" (831) ficam no fim. Se a coordenação
  decidir ignorá-las também, a fila cai para cerca de 2.800. Na tela, as
  teclas 1–9 escolhem a acepção, e a acepção que o próprio dicionário cita
  para aquela estrofe vem marcada.
- **Registro:** as decisões vão para `correcoes_homografos.csv`, e o
  `vincular.py` as reaplica a cada execução.

## 4. Palavras sem verbete

O arquivo `revisao_vinculos.csv` lista 1.705 formas (3.932 ocorrências) sem
vínculo, como "assim", "água", "ilha" e "mouros". Pode ser:

- grafia de 1924 diferente ("Assi");
- entrada perdida no OCR;
- palavra realmente ausente do dicionário.

Para cada forma, indicar o verbete certo ou "não há verbete". Os casos de OCR
voltam para o item 2.

## 5. Conferência dos vínculos automáticos

| `@cert` | Palavras | Origem do vínculo |
|---|---|---|
| `high` | 9.983 | achado pela citação do próprio dicionário |
| `medium` | 12.460 | forma vinculada de modo unânime nas citações |
| `low` | 28.873 | homógrafos (item 3) ou apenas o lema do spaCy |

Não é preciso revisar tudo. Uma **amostra** de cerca de 200 palavras por
nível basta para medir a taxa de erro. Se `high` e `medium` estiverem acima
de 95% de acerto, podem ser aceitos em bloco.

## 6. Lemas do spaCy

Os `@lemma` e `@pos` vêm do spaCy, treinado em português moderno. Ele erra em
formas antigas e em contrações ("da" vira "de o"). Hoje o lema serve só de
apoio ao vínculo, e o verbete é o que vale para o leitor.

- **111 palavras sem lema:** `revisao_lemas.csv`, quase todas em versos
  revisados depois da lematização.
- **Decidir se vale revisar os lemas** ou adotar a entrada do dicionário
  como lema.

## 7. Decisões de critério (coordenação)

- **Palavras gramaticais**: já foi decidido ignorar "o", "os", "a", "as",
  "em" e "que" (item 3). Falta decidir sobre "e" e "se" (3.026 palavras na
  fila).
- **Locuções** ("Onde (por —)", "A custa de", "Em cima"): hoje não são
  vinculadas. É preciso decidir se ligam a todas as palavras da locução ou
  só à primeira.
- **Introdução do dicionário** (pp. 1–60, notas gramaticais e estilísticas):
  decidir se será transcrita.
- **Direitos autorais:** confirmar o domínio público antes de publicar.
  Afrânio Peixoto morreu em 1947; falta confirmar a data de Pedro A. Pinto.
- **Exibição:** definir como o verbete aparece ao clicar na palavra (coluna
  lateral, janela, outro formato).

## Pendências técnicas (não são revisão)

- Adaptar `marcar_os_lusiadas10.py` ao texto tokenizado. Hoje ele espera
  texto corrido em `<l>`, sem `<w>`.
- Criar a interface do verbete no site. As palavras já saem como
  `<span class="palavra" data-verbete="…">`.
- No servidor, depois do merge e da publicação: `python manage.py migrate` e
  `python manage.py carregar_dicionario`.
- Próximas filas possíveis no site: palavras sem verbete (item 4) e texto
  dos verbetes (item 2).

## Traduções

A página `/traducoes/` está na versão 0.3.0. A situação de cada tradução e o
formato TEI estão em `LusiadasTextos/traducoes/README.md`.

### Textos

- **Incluir outras traduções:** a italiana (1772), a francesa (1844) e outras
  ainda a encontrar. A latina (1622) já foi avaliada e precisa de nova
  transcrição. A francesa de 1844 está em domínio público, mas falta
  confirmar o tradutor.
- **Caldera (1580):** os dez cantos já estão no TEI (Transkribus, PAGE XML,
  1.102 estrofes, numeração conferida pela contagem de cada canto). Falta
  revisar o texto, em especial:
  - **lixo grudado nos versos:** anotações da margem que o Transkribus pôs na
    mesma linha do verso ("mal tratada no Isio", "aquien temen tambleh los
    elomentosti-"); não há como separá-las automaticamente;
  - **verso juntado automaticamente** na p212 (n213, Canto V): "En sin, ya
    capit" + "nsuérteno haauido". Conferir na imagem. (Na p083, n84, a junção
    pegou lixo e já foi limpa à mão: conferir também.)
  - **capitulares soltas:** a letra capitular inicial às vezes ficou de fora
    ("Stas sentencias", V.1; "a Osabia", VI.1). Conferir o primeiro verso de
    cada canto;
  - **títulos correntes e reclamos:** os `fw` saíram como o Transkribus leu
    ("CANRO TERCEPO."); alguns reclamos podem ter sido descartados como ruído;
  - **elementos pré-textuais** (p007-p022: aprovação, privilégio, dedicatória,
    prólogo de Laynez, sonetos): ainda fora do TEI, porque o reconhecimento é
    bem pior. Montar o `<front>`, como em `espanhol1591.xml`.
- **Garcés (1591):** transcrever os cantos I.42 em diante (cerca de 380
  páginas).
- **Francesa (1841):** recuperar as 46 estrofes que o OCR não numerou e
  revisar o texto.

### Revisão e treino do Transkribus

- **Criar um app de revisão das traduções**, acoplado às outras revisões do
  site (`revisao/`).
- **Amostra para treino:** revisar cerca de 30 páginas de cada obra,
  treinar um modelo do Transkribus com elas e refazer a transcrição das
  demais páginas.
- **Atenção ao formato do treino:** o Transkribus treina com o texto ligado
  às linhas da imagem (PAGE XML), não com o TEI. A revisão das páginas de
  treino precisa ser feita no próprio Transkribus, ou o app precisa guardar
  as coordenadas das linhas e exportar em PAGE XML. Antes de treinar, vale
  testar os modelos públicos do Transkribus para impressos espanhóis do
  século XVI.

### Alinhamento entre original e tradução

- **Interface de alinhamento:** o sistema de revisão deve permitir associar
  cada verso original ao trecho correspondente da tradução.
- **Feito:** os versos de `LusiadasModernizado.xml` têm `xml:id`
  (`l1.1.2`); as traduções apontam para eles com `@corresp` em `<l>` ou
  `<seg>`; na página, clicar num verso destaca o correspondente na outra
  coluna e rola até ele. O formato está no README das traduções.
- **Revisar o alinhamento automático** de Caldera (todos os cantos) e Garcés
  (I.1-41), gerado por `alinhar.py`: verso n = verso n. Onde o tradutor
  mudou a ordem ou juntou versos, corrigir o `@corresp`.
- **Detectar versos desalinhados por similaridade** (depois de concluída a
  transcrição das duas traduções espanholas, para testar na obra inteira):
  um script compara cada verso espanhol com os versos portugueses de uma
  janela de ±2 estrofes e propõe outro alinhamento quando um deles é
  claramente mais parecido que o da mesma posição.
  - **Teste feito em 12/2026 (Garcés, I.1-41):** comparando só palavras
    aparentadas, depois de normalizar a grafia (u/v, ç/z, acentos, "q̃"),
    32 dos 328 versos tinham um candidato melhor. Cerca de metade eram
    deslocamentos reais ("conosciendo" → "conhecendo", 30.5 → 30.6;
    "fuerte escudo" → "forte escudo", 36.6 → 36.7). O resto eram falsos
    alarmes causados por palavras comuns ("gente", "quando").
  - **Pesos por raridade:** palavras raras ("Taprobana", "escudo") devem
    contar muito, e palavras comuns quase nada.
  - **Decisão por estrofe, não por verso:** escolher o melhor arranjo da
    estrofe, com cada verso português usado uma vez e com trocas,
    deslocamentos e "um verso para dois". Isso evita que dois versos
    espanhóis apontem para o mesmo português, como aconteceu no teste
    (30.1 e 30.3 → 30.2). Só propor mudança quando o ganho for claro.
  - **Se ainda houver muitos falsos alarmes:** somar uma medida de sentido.
    Pode ser um modelo multilíngue (LaBSE, via sentence-transformers), que
    compara espanhol e português sem traduzir, ou tradução automática
    offline (Argos Translate) seguida de comparação. Os dois são gratuitos e
    rodam localmente, mas exigem baixar cerca de 1–2 GB e precisam da grafia
    normalizada.
  - **Saída para revisão humana:** uma planilha com o verso espanhol, o
    alinhamento atual, o proposto e as notas. As propostas só vão para o XML
    depois de conferidas.
  - **Calibração:** alinhar à mão umas 5 estrofes de cada tradução para
    medir quantas propostas acertam e ajustar o limiar.
- **Alinhar as traduções em prosa e a latina** com `<seg>`. Não há
  alinhamento automático para elas.
- **Acessibilidade:** hoje o destaque é só pelo mouse ou toque. Falta uma
  forma de usar pelo teclado.

### Publicação

- **Imagens do Garcés no servidor:** as 392 páginas
  (`media/traducoes/espanhol1591/`, 92 MB) não estão no git e precisam ser
  copiadas para o servidor. Basta rodar de novo `pdf_para_imagens.py` com o
  PDF.
- **Direitos de reprodução das imagens:** os textos de 1580 e 1591 estão em
  domínio público, mas falta conferir os termos de uso das digitalizações
  (UFSC e Cervantes Virtual) antes de servir as imagens. As do Internet
  Archive são linkadas, não copiadas.
