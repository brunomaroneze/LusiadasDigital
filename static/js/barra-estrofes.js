/**
 * barra-estrofes.js

 * Autocontido: cria seu próprio HTML via JS e não exige nenhuma
 * alteração em nav.html, footer.html ou nas páginas de canto.
 
 * Como funciona:
 *  1. Só ativa na tela de leitura (/canto/<n>/ ou /canto/<n>/leitura/...)
 *     e no texto interativo (/interativo/<n>/). Fora delas, os links do
 *     menu ficam normais.
 *  2. Ao clicar em "selecionar estrofes" no menu (o link "cantos" na
 *     leitura, o link "texto interativo" no texto interativo), a barra
 *     desliza logo abaixo do nav, com um <select> de canto e um campo de
 *     estrofe.
 *  3. Escolher um canto habilita o campo de número. Na leitura, o texto é
 *     paginado: busca o índice estrofe->página (/canto/<n>/estrofes/). No
 *     texto interativo, o canto inteiro está numa página só, e a lista de
 *     cantos e o número de estrofes de cada um vêm na própria página
 *     (<script id="indice-interativo">).
 *  4. Confirmar navega para /canto/<n>/?p=<pagina>&estrofe=<n> (leitura)
 *     ou para /interativo/<n>/#estrofe-<n> (texto interativo; no mesmo
 *     canto, só rola até a estrofe e a destaca).
 *  5. O estado (barra aberta / canto escolhido) fica em sessionStorage,
 *     então continua aberta ao trocar de página.
 */
(function () {
  "use strict";

  var TEMPO_DESTAQUE = 4000; // mesmo tempo do destaque da leitura (base.html)

  function destacarEstrofe(numero) {
    var alvo = document.getElementById("estrofe-" + numero);
    if (!alvo) return;
    alvo.scrollIntoView({ behavior: "smooth", block: "center" });
    alvo.classList.add("estrofe--destacada");
    window.setTimeout(function () {
      alvo.classList.remove("estrofe--destacada");
    }, TEMPO_DESTAQUE);
  }

  // O que muda entre as duas telas: de onde vêm os cantos e as estrofes e
  // para onde "Ir" leva. Cada fonte devolve Promises, para a barra tratar
  // as duas do mesmo jeito.
  function fonteLeitura() {
    function json(url) {
      return fetch(url).then(function (resposta) {
        if (!resposta.ok) throw new Error("resposta não OK");
        return resposta.json();
      });
    }
    return {
      link: document.querySelector(".links-nav .nav-item"),
      cantoAtual: null,
      cantos: function () {
        return json("/cantos/").then(function (dados) {
          return (dados && dados.cantos) || [];
        });
      },
      // devolve {numero da estrofe: página}
      estrofes: function (numeroCanto) {
        return json("/canto/" + encodeURIComponent(numeroCanto) + "/estrofes/?versao=modernizado")
          .then(function (dados) { return (dados && dados.indice) || {}; });
      },
      ir: function (numeroCanto, n, indice) {
        window.location.href =
          "/canto/" + encodeURIComponent(numeroCanto) + "/?p=" + encodeURIComponent(indice[String(n)]) +
          "&estrofe=" + encodeURIComponent(n);
      }
    };
  }

  function fonteInterativo(numeroCanto) {
    var dados = [];
    try {
      dados = JSON.parse(document.getElementById("indice-interativo").textContent) || [];
    } catch (e) { /* sem índice: a barra avisa que não há cantos */ }
    return {
      link: document.querySelector(".links-nav .nav-interativo"),
      cantoAtual: numeroCanto,
      cantos: function () {
        return Promise.resolve(dados);
      },
      estrofes: function (numero) {
        var indice = {};
        dados.forEach(function (c) {
          if (String(c.numero) !== String(numero)) return;
          for (var i = 1; i <= c.estrofes; i++) indice[String(i)] = true;
        });
        return Promise.resolve(indice);
      },
      ir: function (numero, n) {
        if (String(numero) === String(numeroCanto)) {
          history.replaceState(null, "", "#estrofe-" + n);
          destacarEstrofe(n);
        } else {
          window.location.href = "/interativo/" + encodeURIComponent(numero) + "/#estrofe-" + n;
        }
      }
    };
  }

  function iniciar() {
    var caminho = window.location.pathname;
    var interativo = caminho.match(/^\/interativo\/(?:(\d+)\/)?$/);
    var ehTelaDeLeitura = /^\/canto\/\d+\/(leitura\/|$)/.test(caminho);

    var linkCantos = document.querySelector(".links-nav .nav-item");
    if (!linkCantos) {
      return; // página sem a barra de navegação padrão — não faz nada
    }

    if (!ehTelaDeLeitura && !interativo) {
      linkCantos.textContent = "cantos";
      return; // não cria a barra fora da leitura e do texto interativo
    }

    var fonte = interativo ? fonteInterativo(interativo[1] || "1") : fonteLeitura();
    if (!fonte.link) {
      return;
    }

    // Chegou ao texto interativo por "Ir" a partir de outro canto. Espera a
    // página terminar de carregar: antes disso, a rolagem nativa até a
    // âncora e o carregamento do mapa e das fontes desfazem a rolagem.
    var alvoInicial = interativo && window.location.hash.match(/^#estrofe-(\d+)$/);
    if (alvoInicial) {
      var destacarAoCarregar = function () {
        window.setTimeout(function () { destacarEstrofe(alvoInicial[1]); }, 100);
      };
      if (document.readyState === "complete") destacarAoCarregar();
      else window.addEventListener("load", destacarAoCarregar);
    }

    var linkBarra = fonte.link;
    linkBarra.textContent = "selecionar estrofes";

    var nav = document.querySelector(".nav-fixa");
    if (!nav) {
      return; // sem o nav padrão não tem onde ancorar a barra logo abaixo
    }

    var CHAVE_ABERTA = "abaEstrofesAberta";
    var CHAVE_CANTO = "abaEstrofesCanto";

    function escaparHtml(texto) {
      var div = document.createElement("div");
      div.textContent = texto == null ? "" : String(texto);
      return div.innerHTML;
    }

    var barra = document.createElement("div");
    barra.className = "barra-estrofes";
    barra.setAttribute("role", "complementary");
    barra.setAttribute("aria-label", "Selecionar estrofe");
    barra.innerHTML =
      '<div class="barra-estrofes__container">' +
        '<span class="barra-estrofes__rotulo">Selecionar estrofe</span>' +
        '<div class="barra-estrofes__controles">' +
          '<select class="barra-estrofes__canto" aria-label="Canto" disabled></select>' +
          '<input type="number" class="barra-estrofes__input" min="1" ' +
            'placeholder="nº da estrofe" aria-label="Número da estrofe" disabled>' +
          '<button type="button" class="barra-estrofes__ir" disabled>Ir</button>' +
          '<span class="barra-estrofes__status"></span>' +
        "</div>" +
      "</div>";

    // insere logo depois do nav, no fluxo normal do documento — não é
    // posicionamento fixo/flutuante, então empurra o conteúdo abaixo
    // dela ao abrir, sem sobrepor nada.
    nav.insertAdjacentElement("afterend", barra);

    var selectCanto = barra.querySelector(".barra-estrofes__canto");
    var inputEstrofe = barra.querySelector(".barra-estrofes__input");
    var botaoIr = barra.querySelector(".barra-estrofes__ir");
    var status = barra.querySelector(".barra-estrofes__status");

    var indiceAtual = {};
    var cantosCarregados = false;

    function definirStatus(mensagem, ehErro) {
      status.textContent = mensagem || "";
      status.classList.toggle("barra-estrofes__status--erro", !!ehErro);
    }

    function abrirBarra() {
      barra.classList.add("barra-estrofes--aberta");
      try { sessionStorage.setItem(CHAVE_ABERTA, "1"); } catch (e) { /* sem storage disponível */ }
    }

    function fecharBarra() {
      barra.classList.remove("barra-estrofes--aberta");
      try { sessionStorage.setItem(CHAVE_ABERTA, "0"); } catch (e) { /* idem */ }
    }

    function carregarEstrofes(numeroCanto) {
      inputEstrofe.disabled = true;
      botaoIr.disabled = true;
      definirStatus("Carregando estrofes…");
      fonte.estrofes(numeroCanto)
        .then(function (indice) {
          indiceAtual = indice;
          var numeros = Object.keys(indiceAtual)
            .map(Number)
            .filter(function (n) { return !isNaN(n); });
          var maxEstrofe = numeros.length ? Math.max.apply(null, numeros) : null;

          if (maxEstrofe) {
            inputEstrofe.max = String(maxEstrofe);
            inputEstrofe.placeholder = "1–" + maxEstrofe;
            inputEstrofe.disabled = false;
            botaoIr.disabled = false;
            definirStatus("");
          } else {
            definirStatus("Este canto ainda não tem estrofes indexadas.", true);
          }
        })
        .catch(function () {
          definirStatus("Não foi possível carregar as estrofes deste canto.", true);
        });
    }

    function carregarCantos(numeroCantoPreferido) {
      selectCanto.disabled = true;
      definirStatus("Carregando cantos…");
      fonte.cantos()
        .then(function (cantos) {
          selectCanto.innerHTML = "";

          if (cantos.length === 0) {
            definirStatus("Nenhum canto cadastrado ainda.", true);
            return;
          }

          cantos.forEach(function (c) {
            var opcao = document.createElement("option");
            opcao.value = c.numero;
            opcao.textContent =
              c.titulo && String(c.titulo).trim() ? c.titulo : "Canto " + c.numero;
            selectCanto.appendChild(opcao);
          });
          selectCanto.disabled = false;
          cantosCarregados = true;

          var existeCantoPreferido = cantos.some(function (c) {
            return String(c.numero) === String(numeroCantoPreferido);
          });
          var cantoInicial = existeCantoPreferido ? numeroCantoPreferido : cantos[0].numero;
          selectCanto.value = cantoInicial;
          carregarEstrofes(cantoInicial);
        })
        .catch(function () {
          definirStatus("Não foi possível carregar a lista de cantos.", true);
        });
    }

    function irParaEstrofe() {
      var n = parseInt(inputEstrofe.value, 10);
      if (!n || !Object.prototype.hasOwnProperty.call(indiceAtual, String(n))) {
        definirStatus("Não encontrei essa estrofe. Confira o número.", true);
        return;
      }
      var numeroCanto = selectCanto.value;
      try { sessionStorage.setItem(CHAVE_CANTO, numeroCanto); } catch (e) { /* ok sem persistir */ }
      definirStatus("");
      fonte.ir(numeroCanto, n, indiceAtual);
    }

    // No texto interativo, a barra começa no canto que está aberto; na
    // leitura, no último canto escolhido.
    function cantoPreferido() {
      if (fonte.cantoAtual) return fonte.cantoAtual;
      try { return sessionStorage.getItem(CHAVE_CANTO); } catch (e) { return null; }
    }

    selectCanto.addEventListener("change", function () {
      carregarEstrofes(selectCanto.value);
    });

    botaoIr.addEventListener("click", irParaEstrofe);
    inputEstrofe.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") irParaEstrofe();
    });

    linkBarra.addEventListener("click", function (ev) {
      ev.preventDefault();
      if (barra.classList.contains("barra-estrofes--aberta")) {
        fecharBarra();
        return;
      }
      abrirBarra();
      if (!cantosCarregados) {
        carregarCantos(cantoPreferido());
      }
    });

    // Mantém a barra aberta ao navegar entre páginas.
    var estadoAberto = null;
    try { estadoAberto = sessionStorage.getItem(CHAVE_ABERTA); } catch (e) { /* sem storage */ }

    if (estadoAberto === "1") {
      abrirBarra();
      carregarCantos(cantoPreferido());
    }
  }

  // Executa assim que o DOM estiver pronto, não importa se o <script>
  // foi carregado no <head> (com "defer") ou no fim do <body>.
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
