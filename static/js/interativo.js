// Texto interativo: painel com a ficha da entidade ao passar o mouse (ou ao
// focar pelo teclado) e mapa com os lugares do canto. Adaptado do protótipo
// de Adriane Queiroz (prototipos/edicao-modernizada/index.html).
(function () {
    'use strict';

    const autoridades = JSON.parse(document.getElementById('autoridades').textContent);
    const texto = document.getElementById('texto-poema');
    const painel = document.getElementById('painel');
    const img = document.getElementById('modal-img');
    const link = document.getElementById('modal-link');

    // ---- Mapa ---------------------------------------------------------
    const map = L.map('mapa').setView([15, 20], 2);
    // O OpenStreetMap recusa tiles sem o cabeçalho Referer ("Access blocked",
    // 403), e a política do site (SECURE_REFERRER_POLICY = "same-origin") não
    // o envia a outros domínios. Aqui os tiles mandam só a origem do site.
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        referrerPolicy: 'strict-origin-when-cross-origin',
        maxZoom: 19,
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    const markers = {};
    Object.entries(autoridades).forEach(([id, d]) => {
        if (d.lat !== null && d.lon !== null) {
            const popup = document.createElement('b');
            popup.textContent = d.nome;
            markers[id] = L.marker([d.lat, d.lon]).addTo(map).bindPopup(popup);
        }
    });

    function localizarNoMapa(id) {
        const d = autoridades[id];
        if (!d || d.tipo !== 'lugar' || !markers[id]) return;
        map.flyTo([d.lat, d.lon], 5, { animate: true, duration: 1.5 });
        map.once('moveend', () => markers[id].openPopup());
        // Na tela larga o mapa acompanha o texto; só rola quando ele está
        // fora da vista (tela estreita, em que fica acima do texto).
        const container = document.getElementById('mapa-container');
        const r = container.getBoundingClientRect();
        if (r.bottom < 80 || r.top > window.innerHeight) {
            container.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }

    const btnMapa = document.getElementById('btn-mapa');
    btnMapa.addEventListener('click', () => {
        const m = document.getElementById('mapa');
        m.classList.toggle('expandido');
        btnMapa.textContent = m.classList.contains('expandido') ? '⤡ Minimizar' : '⤢ Expandir mapa';
        setTimeout(() => map.invalidateSize(), 500);
    });

    // ---- Painel da ficha ----------------------------------------------
    let entidadeAtiva = null;
    let temporizador = null;

    function posicionarPainel(elemento) {
        if (!elemento || painel.style.display !== 'block') return;
        const rect = elemento.getBoundingClientRect();
        const largura = painel.offsetWidth;
        const altura = painel.offsetHeight;
        const esquerda = Math.max(12, Math.min(rect.left, window.innerWidth - largura - 12));
        let topo = rect.bottom + 9;
        if (topo + altura > window.innerHeight - 12) topo = rect.top - altura - 9;
        topo = Math.max(12, Math.min(topo, window.innerHeight - altura - 12));
        painel.style.left = esquerda + 'px';
        painel.style.top = topo + 'px';
    }

    function mostrarEntidade(elemento) {
        clearTimeout(temporizador);
        if (elemento === entidadeAtiva) return;
        const d = autoridades[elemento.dataset.id];
        if (!d) return;
        entidadeAtiva = elemento;

        document.getElementById('modal-titulo').textContent = d.nome;
        document.getElementById('modal-desc').textContent = d.desc || '';
        link.href = d.wiki || '#';
        link.style.display = d.wiki ? 'inline' : 'none';

        img.style.display = d.img ? 'block' : 'none';
        img.alt = d.nome;
        img.onload = () => { if (entidadeAtiva === elemento) posicionarPainel(elemento); };
        img.onerror = () => { img.style.display = 'none'; };
        img.src = d.img || '';

        painel.style.display = 'block';
        posicionarPainel(elemento);
    }

    function fecharPainel() {
        clearTimeout(temporizador);
        painel.style.display = 'none';
        entidadeAtiva = null;
    }

    function agendarFechamento() {
        clearTimeout(temporizador);
        temporizador = setTimeout(fecharPainel, 180);
    }

    // Eventos delegados ao texto, para que nomes aninhados ("David" dentro
    // de "Filho de David") mostrem a própria ficha.
    function entidadeDe(alvo) {
        return alvo instanceof Element ? alvo.closest('.entidade[data-id]') : null;
    }

    texto.querySelectorAll('.entidade[data-id]').forEach(el => el.setAttribute('role', 'button'));

    texto.addEventListener('mouseover', event => {
        const el = entidadeDe(event.target);
        if (el) mostrarEntidade(el);
        else if (entidadeAtiva) agendarFechamento();
    });
    texto.addEventListener('mouseleave', agendarFechamento);
    texto.addEventListener('focusin', event => {
        const el = entidadeDe(event.target);
        if (el) mostrarEntidade(el);
    });
    texto.addEventListener('focusout', agendarFechamento);

    // Clique (ou Enter/Espaço) num lugar: mostra-o no mapa.
    texto.addEventListener('click', event => {
        const el = entidadeDe(event.target);
        if (el) localizarNoMapa(el.dataset.id);
    });
    texto.addEventListener('keydown', event => {
        const el = entidadeDe(event.target);
        if (el && (event.key === 'Enter' || event.key === ' ')) {
            event.preventDefault();
            localizarNoMapa(el.dataset.id);
        }
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') fecharPainel();
    });

    painel.addEventListener('mouseenter', () => clearTimeout(temporizador));
    painel.addEventListener('mouseleave', agendarFechamento);

    window.addEventListener('scroll', () => posicionarPainel(entidadeAtiva), { passive: true });
    window.addEventListener('resize', () => posicionarPainel(entidadeAtiva));
})();
