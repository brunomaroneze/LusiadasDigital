# Lusíadas Digital

**Versão 0.3.0**

O Lusíadas Digital é uma plataforma de leitura e estudo de *Os Lusíadas*, de Luís de Camões. O projeto desenvolve uma interface digital para a edição filológica da obra, aproximando textos, imagens e recursos de comparação.

## Funcionalidades

- Leitura dos cantos em duas colunas, com seleção independente do conteúdo de cada uma.
- Exibição das versões modernizada, original A e original B, além de espaços para imagens das duas edições.
- Comparação entre versões textuais, com opção de realçar diferenças.
- Navegação por canto, página e estrofe.
- Texto interativo: a edição modernizada com pessoas, figuras mitológicas e lugares destacados, fichas de autoridades e mapa dos lugares de cada canto.
- Traduções em domínio público, lidas ao lado do fac-símile da edição traduzida e do original português, estrofe a estrofe.
- Visualização dos elementos pré-textuais da edição de 1572.
- Administração de cantos, páginas de texto TEI-XML e imagens pelo Django Admin.
- Importação de textos TEI-XML para o banco de dados, com relatório de integridade.

As imagens dependem de arquivos e registros cadastrados. A paginação dos textos importados é sintética: ela agrupa estrofes e **não corresponde à paginação dos fac-símiles**.

## Tecnologias e estrutura

O site utiliza Python, Django, SQLite, lxml e Pillow. As dependências estão listadas em [requirements.txt](requirements.txt).

- `lusiadas/`: configurações e rotas principais do Django.
- `homepage/`: aplicação, modelos, páginas, testes e comandos de importação.
- `LusiadasTextos/`: arquivos XML e outros materiais textuais.
- `static/`: CSS, JavaScript e imagens estáticas.
- `media/`: arquivos de mídia, incluindo imagens cadastradas no Admin.

## Execução local

É necessário Python 3.12 ou superior. Na raiz do projeto:

1. Crie e ative um ambiente virtual:

   ```sh
   python -m venv .venv
   ```

   No Windows, use `.venv\Scripts\activate`; no Linux ou macOS, use `source .venv/bin/activate`.

2. Instale as dependências:

   ```sh
   python -m pip install -r requirements.txt
   ```

3. Crie um arquivo `.env` a partir de [`.env.example`](.env.example). Para desenvolvimento, defina `DEBUG=True`, inclua `localhost,127.0.0.1` em `ALLOWED_HOSTS` e gere uma chave própria para `SECRET_KEY`:

   ```sh
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

4. Prepare o banco e importe os textos:

   ```sh
   python manage.py migrate
   python manage.py importar_tudo
   ```

5. Inicie o servidor de desenvolvimento:

   ```sh
   python manage.py runserver
   ```

   Acesse `http://127.0.0.1:8000/`. Para usar o Admin em `/admin/`, crie um usuário com `python manage.py createsuperuser`.

## Importação dos textos

O comando `importar_tudo` utiliza os arquivos `LusiadasModernizado.xml`, `LusiadasEsquerda.xml` e `LusiadasDireita.xml`, na pasta `LusiadasTextos/`. Ele identifica os cantos pela posição no arquivo, não pelo atributo `n`.

Para verificar os XMLs sem alterar o banco:

```sh
python manage.py importar_tudo --so-relatorio
```

O relatório aponta erros e avisos de integridade; sua apresentação não impede automaticamente a importação. Na importação, o comando atualiza ou cria páginas e remove páginas das versões importadas que deixaram de existir nos XMLs, respeitando o filtro `--cantos` quando informado. Ele também remove cantos sem textos nem imagens. **Faça backup do banco antes de importar sobre dados existentes.** As opções estão documentadas em [importar_tudo.py](homepage/management/commands/importar_tudo.py).

## Texto interativo (`/interativo/`)

O texto interativo apresenta cada canto da edição modernizada com as entidades nomeadas destacadas: pessoas, figuras mitológicas e lugares, inclusive perífrases como "Padre" para Júpiter. Ao passar o mouse sobre um nome, ou ao focá-lo pelo teclado, um painel mostra a ficha com nome, descrição do *Dicionário* de Afrânio Peixoto e Pedro A. Pinto, imagem e link para o Wikidata. Os lugares com coordenadas aparecem num mapa ao lado do texto, e clicar num lugar o localiza no mapa. A barra "selecionar estrofes", aberta pelo menu superior, leva a qualquer estrofe de qualquer canto. O link "Texto interativo" fica na página inicial e no menu superior.

A página é gerada a cada acesso a partir de dois arquivos de `LusiadasTextos/`, sem passar pelo banco:

- `LusiadasModernizado.xml`: o texto e as marcações (`persName`, `placeName` e `rs`, com `ref="autoridades.xml#id"`);
- `autoridades.xml`: as fichas de pessoas e lugares.

Por isso, não é preciso rodar `importar_tudo` para que uma marcação ou ficha nova apareça: basta atualizar o XML. Um nome marcado sem ficha correspondente aparece com sublinhado pontilhado e não abre painel. Como marcar entidades e criar fichas está explicado em [LusiadasTextos/README.md](LusiadasTextos/README.md).

O texto interativo nasceu do protótipo do Canto I de Adriane Queiroz, mantido em `prototipos/edicao-modernizada/`. As marcações revisadas à mão no protótipo foram importadas para o XML por `LusiadasTextos/importar_marcacoes_prototipo.py`. Nos demais cantos, as marcações são as automáticas e ainda precisam de revisão.

## Traduções (`/traducoes/`)

*Novidade da versão 0.3.0.* A página de traduções exibe traduções d'*Os
Lusíadas* em domínio público: por enquanto, as espanholas de Benito Caldera
(1580) e Henrique Garcés (1591) e a francesa de Fournier e Desaules (1841).

- Cada canto aparece em três colunas: o texto traduzido, o fac-símile da página
  em que está a estrofe lida e, ao lado de cada estrofe, a estrofe
  correspondente da edição modernizada, em letra menor.
- O fac-símile acompanha a rolagem. As quebras de página no texto ("p. 12")
  mostram a página correspondente, e as setas ‹ › folheiam o livro.
- Nas traduções alinhadas verso a verso (por enquanto, as duas espanholas),
  clicar num verso destaca o verso correspondente na outra coluna e rola a
  página até ele, se estiver longe. O alinhamento usa `@corresp` nas
  traduções e os `xml:id` dos versos de `LusiadasModernizado.xml`, gerados
  por `alinhar.py`.
- A caixa "Tradução", no alto, troca de tradução e mantém o canto.
- O menu lateral lista os cantos (os ainda sem texto aparecem esmaecidos) e,
  quando a tradução os tem transcritos, os elementos pré-textuais da edição
  traduzida: folha de rosto, licenças e dedicatórias.
- A página `/traducoes/` lista as traduções por língua, com a situação da
  transcrição de cada uma (OCR não revisado ou em revisão).
- O link "Traduções" fica na página inicial e no menu superior.

Como o texto interativo, a página é gerada dos arquivos TEI de
`LusiadasTextos/traducoes/`, sem passar pelo banco. Os fac-símiles vêm do
Internet Archive ou, quando só existem em PDF, de imagens extraídas para
`media/traducoes/`, que precisam ser geradas também no servidor. O formato
dos arquivos, os scripts de conversão do OCR e a situação de cada tradução
estão em [LusiadasTextos/traducoes/README.md](LusiadasTextos/traducoes/README.md).
Lá também está como incorporar as páginas transcritas no Transkribus
(`transkribus_para_tei.py`).

## Área de revisão (`/revisao/`)

A área de revisão tem duas seções, ambas restritas a usuários com login:

- **Transcrições**: compara as edições A e B de 1572. Para pôr a fila em dia
  com os XMLs, use `python manage.py carregar_diferencas`.
- **Dicionário**: tem duas filas, homógrafos e citações. Elas vinculam a
  edição modernizada ao Dicionário de Peixoto e Pinto. Para carregá-las a
  partir de `LusiadasTextos/`, use `python manage.py carregar_dicionario`.
  Os dois comandos podem ser repetidos à vontade, porque as decisões já
  tomadas são preservadas.

`python manage.py enviar_correcoes` leva as decisões das duas seções para um
único pull request contra `develop`. As do dicionário vão para
`LusiadasTextos/dicionario/correcoes_*.csv` e são aplicadas aos XMLs no
clone. Depois que o pull request for incorporado e publicado no servidor,
rode `carregar_dicionario` de novo, para encerrar as tarefas já incorporadas.
Mais detalhes em [TAREFAS.md](TAREFAS.md) e em
[LusiadasTextos/README.md](LusiadasTextos/README.md).

## Dados e produção

O banco local `db.sqlite3` e os arquivos `.env` e `.env.prod` são ignorados pelo Git. Portanto, o banco e os segredos não acompanham o push. Na VPS, configure um `.env` próprio com `DEBUG=False`, uma chave secreta exclusiva, os hosts permitidos e as origens CSRF necessárias; não publique esse arquivo.

Em produção, use um servidor WSGI apropriado, configure HTTPS e a entrega dos arquivos estáticos e de mídia, execute as migrations e `collectstatic` e mantenha backups do banco e da mídia. O servidor de desenvolvimento `runserver` não deve ser usado em produção.

Na VPS, o site se atualiza sozinho, em até 10 minutos, quando a branch `main` muda e os testes do GitHub passam. O processo e a instalação estão descritos em [deploy/README.md](deploy/README.md).
