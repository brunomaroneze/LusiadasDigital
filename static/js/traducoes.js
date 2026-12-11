/**
 * traducoes.js: página de uma tradução (/traducoes/<slug>/<canto>/).
 *
 *  1. A caixa "Tradução" troca de tradução mantendo o canto, se a outra
 *     tradução o tiver; senão, abre o primeiro canto que ela tiver.
 *  2. O fac-símile acompanha a leitura: mostra a página em que está a
 *     estrofe no alto da tela (ou a última quebra de página já passada
 *     dentro dela).
 *  3. Clicar numa quebra de página ("p. 12") ou numa estrofe mostra a
 *     página dela; as setas ‹ › folheiam as páginas da tradução. Depois de
 *     folhear à mão, a rolagem só volta a mudar a página quando a leitura
 *     passar para outra página.
 *  4. Em telas estreitas, o fac-símile começa recolhido.
 *  5. Clicar num verso alinhado (@corresp) destaca o correspondente na
 *     outra coluna e rola a página até ele, se estiver fora da tela.
 */
(function () {
  "use strict";

  // ---------- 1. escolha da tradução ----------
  var form = document.querySelector(".barra-traducao");
  var select = document.getElementById("escolha-traducao");
  if (form && select) {
    select.addEventListener("change", function () {
      var opcao = select.options[select.selectedIndex];
      var cantos = (opcao.getAttribute("data-cantos") || "").split(",").filter(Boolean);
      var canto = form.getAttribute("data-canto");
      // nos elementos pré-textuais, abre os da outra tradução, se houver
      var temPretextuais = opcao.getAttribute("data-pretextuais") === "1";
      if (canto === "pretextuais" && !temPretextuais) canto = cantos[0] || "1";
      if (canto !== "pretextuais" && cantos.length && cantos.indexOf(canto) === -1) canto = cantos[0];
      window.location.href = form.getAttribute("data-base") + encodeURIComponent(select.value) + "/" + canto + "/";
    });
    // sem JS, o formulário envia ?t=<slug> para /traducoes/, que redireciona
  }

  // ---------- 5. alinhamento verso a verso ----------
  // Os versos e trechos da tradução com @corresp trazem data-corresp com os
  // identificadores dos versos portugueses ("l1.1.2 l1.1.3"); os versos
  // portugueses trazem data-verso. Clicar num lado destaca o grupo ligado
  // (inclusive vários versos da tradução para um do original, e vice-versa)
  // e rola a página até o correspondente, se ele estiver fora da tela.
  var texto = document.querySelector(".texto-traducao");
  var ligados = texto ? texto.querySelectorAll("[data-corresp]") : [];
  if (ligados.length) {
    var daTraducao = {};   // verso português -> elementos da tradução
    var doOriginal = {};   // verso português -> elemento do original
    Array.prototype.forEach.call(texto.querySelectorAll("[data-verso]"), function (el) {
      doOriginal[el.getAttribute("data-verso")] = el;
    });
    Array.prototype.forEach.call(ligados, function (el) {
      el.classList.add("alinhavel");
      el.getAttribute("data-corresp").split(/\s+/).forEach(function (id) {
        (daTraducao[id] = daTraducao[id] || []).push(el);
        if (doOriginal[id]) doOriginal[id].classList.add("alinhavel");
      });
    });

    var destacados = [];
    var origemAtual = null;
    var suave = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function limpar() {
      destacados.forEach(function (el) { el.classList.remove("alinhado-destaque", "alinhado-origem"); });
      destacados = [];
      origemAtual = null;
    }

    // grupo ligado ao elemento clicado: os versos portugueses para que a
    // tradução aponta e todos os trechos da tradução que apontam para eles
    function grupo(origem) {
      var portugueses = [], traducao = [];
      var filaPt = [], filaTr = [];
      if (origem.hasAttribute("data-corresp")) filaTr.push(origem);
      else filaPt.push(origem.getAttribute("data-verso"));
      while (filaPt.length || filaTr.length) {
        if (filaPt.length) {
          var id = filaPt.shift();
          if (portugueses.indexOf(id) !== -1) continue;
          portugueses.push(id);
          (daTraducao[id] || []).forEach(function (el) { filaTr.push(el); });
        } else {
          var el = filaTr.shift();
          if (traducao.indexOf(el) !== -1) continue;
          traducao.push(el);
          el.getAttribute("data-corresp").split(/\s+/).forEach(function (i) { filaPt.push(i); });
        }
      }
      var original = portugueses.map(function (i) { return doOriginal[i]; }).filter(Boolean);
      return { traducao: traducao, original: original };
    }

    function visivel(el) {
      var r = el.getBoundingClientRect();
      return r.top >= 0 && r.bottom <= window.innerHeight;
    }

    function destacar(origem) {
      limpar();
      var g = grupo(origem);
      destacados = g.traducao.concat(g.original);
      destacados.forEach(function (el) { el.classList.add("alinhado-destaque"); });
      origem.classList.add("alinhado-origem");
      origemAtual = origem;
      // leva à tela o primeiro correspondente do outro lado
      var outroLado = origem.hasAttribute("data-corresp") ? g.original : g.traducao;
      if (outroLado[0] && !visivel(outroLado[0])) {
        outroLado[0].scrollIntoView({ block: "center", behavior: suave ? "smooth" : "auto" });
      }
    }

    texto.addEventListener("click", function (evento) {
      if (window.getSelection().toString()) return;   // estava selecionando texto
      if (evento.target.closest(".quebra-pagina")) return;
      var el = evento.target.closest(".alinhavel");
      if (!el) return;
      if (el === origemAtual) limpar(); else destacar(el);
    });
    document.addEventListener("keydown", function (evento) {
      if (evento.key === "Escape") limpar();
    });
  }

  // ---------- 2-3. fac-símile ----------
  var painel = document.querySelector(".facsimile");
  var img = document.querySelector(".facsimile__img");
  var dadosPaginas = document.getElementById("paginas-facsimile");
  if (!painel || !img || !dadosPaginas) return;

  var paginas = JSON.parse(dadosPaginas.textContent);
  var indice = {};
  paginas.forEach(function (p, i) { indice[p.facs] = i; });

  var legenda = document.querySelector(".facsimile__pagina");
  var link = document.querySelector(".facsimile__link");
  var setas = document.querySelectorAll(".facsimile__virar");
  var fonteGeral = painel.getAttribute("data-fonte") || "";
  var atual = img.getAttribute("data-facs");
  var ultimaDaLeitura = atual;

  function mostrar(facs) {
    var i = indice[facs];
    if (i === undefined) return;
    var p = paginas[i];
    atual = facs;
    if (img.getAttribute("src") !== p.url) {
      img.classList.add("carregando");
      img.src = p.url;
    }
    img.alt = "Fac-símile" + (p.n ? ", página " + p.n : "");
    if (legenda) legenda.textContent = p.n ? "p. " + p.n : "";
    if (link) {
      var destino = p.fonte || fonteGeral;
      if (destino) link.href = destino;
      link.hidden = !destino;
    }
    setas[0].disabled = i === 0;
    setas[1].disabled = i === paginas.length - 1;
    // pré-carrega a seguinte
    if (paginas[i + 1]) new Image().src = paginas[i + 1].url;
  }

  img.addEventListener("load", function () { img.classList.remove("carregando"); });
  img.addEventListener("error", function () {
    img.classList.remove("carregando");
    if (legenda) legenda.textContent = "imagem indisponível";
  });

  Array.prototype.forEach.call(setas, function (seta) {
    seta.addEventListener("click", function () {
      var i = indice[atual] + Number(seta.getAttribute("data-passo"));
      if (paginas[i]) mostrar(paginas[i].facs);
    });
  });

  // página que está sendo lida: a da última quebra de página (ou começo
  // de estrofe) acima da linha de leitura, um terço abaixo do topo da tela
  var marcos = Array.prototype.slice.call(
    document.querySelectorAll(".par[data-facs], .quebra-pagina[data-facs]"));

  function paginaDaLeitura() {
    var linha = window.innerHeight / 3;
    var facs = null;
    for (var i = 0; i < marcos.length; i++) {
      if (marcos[i].getBoundingClientRect().top > linha) break;
      facs = marcos[i].getAttribute("data-facs") || facs;
    }
    return facs || (marcos[0] && marcos[0].getAttribute("data-facs"));
  }

  var pedido = false;
  window.addEventListener("scroll", function () {
    if (pedido) return;
    pedido = true;
    window.requestAnimationFrame(function () {
      pedido = false;
      var facs = paginaDaLeitura();
      if (facs && facs !== ultimaDaLeitura) {
        ultimaDaLeitura = facs;
        mostrar(facs);
      }
    });
  }, { passive: true });

  document.addEventListener("click", function (evento) {
    var quebra = evento.target.closest(".quebra-pagina");
    if (quebra) {
      mostrar(quebra.getAttribute("data-facs"));
      painel.open = true;
      return;
    }
    var par = evento.target.closest(".par[data-facs]");
    if (par && !window.getSelection().toString()) mostrar(par.getAttribute("data-facs"));
  });

  // ---------- 4. telas estreitas ----------
  if (window.matchMedia("(max-width: 900px)").matches) painel.open = false;

  // chegou por um link para uma estrofe (#estrofe-12): mostra a página dela
  if (location.hash) {
    var alvo = document.getElementById(location.hash.slice(1));
    if (alvo && alvo.getAttribute("data-facs")) ultimaDaLeitura = alvo.getAttribute("data-facs");
  }
  mostrar(ultimaDaLeitura);
})();
