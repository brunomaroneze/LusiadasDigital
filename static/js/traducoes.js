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
