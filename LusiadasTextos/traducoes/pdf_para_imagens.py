"""Extrai as páginas de um fac-símile em PDF para JPEG, para o site servir.

Para traduções cujo fac-símile não está no Internet Archive (como a de
Garcés, 1591, que só existe em PDF). As imagens vão para
media/traducoes/<slug>/p001.jpg, p002.jpg..., e o TEI aponta para elas com
<pb facs="p017.jpg"/>. A pasta media/ não vai para o Git: no servidor, rode
o script de novo (ou copie a pasta).

Opcionalmente, grava também o texto do OCR embutido no PDF, página a página,
em fonte/<slug>_ocr.json, para localizar estrofes ou servir de ponto de
partida para a transcrição.

Requer PyMuPDF, que não está em requirements.txt por ser usado só aqui:
    python -m pip install pymupdf

Uso (na raiz do repositório):
    python -I LusiadasTextos/traducoes/pdf_para_imagens.py espanhol1591 LusiadasTextos/traducoes/loslusiadasespanol1591.pdf
"""
import json
import sys
from pathlib import Path

import pymupdf

RAIZ = Path(__file__).resolve().parents[2]
LARGURA = 1000        # px; o bastante para ler no painel e na ampliação
QUALIDADE = 82


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    slug, pdf = sys.argv[1], Path(sys.argv[2])
    destino = RAIZ / "media" / "traducoes" / slug
    destino.mkdir(parents=True, exist_ok=True)
    textos = []
    with pymupdf.open(pdf) as doc:
        for i, pagina in enumerate(doc, start=1):
            escala = LARGURA / pagina.rect.width
            imagem = pagina.get_pixmap(matrix=pymupdf.Matrix(escala, escala))
            (destino / f"p{i:03d}.jpg").write_bytes(imagem.tobytes("jpg", jpg_quality=QUALIDADE))
            textos.append({"facs": f"p{i:03d}.jpg", "texto": pagina.get_text()})
        print(f"{doc.page_count} páginas em {destino}")
    fonte = Path(__file__).parent / "fonte"
    fonte.mkdir(exist_ok=True)
    (fonte / f"{slug}_ocr.json").write_text(json.dumps(textos, ensure_ascii=False, indent=0),
                                            encoding="utf-8")


if __name__ == "__main__":
    main()
