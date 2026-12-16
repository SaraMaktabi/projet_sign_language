"""Contrôle le PPTX, le PDF et les rendus natifs des diapositives."""

from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import argparse
import re

from PIL import Image, ImageDraw
from pypdf import PdfReader


STEM = 'Sign_Letter_Presentation_Computer_Vision_Accueil'
NS = {
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
}


def main(folder):
    with ZipFile(folder / f'{STEM}.pptx') as book:
        assert book.testzip() is None
        xml = lambda path: ET.fromstring(book.read(path))
        manifest = xml('ppt/presentation.xml')
        slides = manifest.findall('p:sldIdLst/p:sldId', NS)
        assert len(slides) == 16
        size = manifest.find('p:sldSz', NS)
        assert abs(int(size.get('cx')) / int(size.get('cy')) - 16 / 9) < 1e-5
        assert len([n for n in book.namelist() if re.fullmatch(r'ppt/charts/chart\d+\.xml', n)]) == 2
        assert len([n for n in book.namelist() if n.startswith('ppt/embeddings/')]) == 2
        tables = 0
        for number in range(1, 17):
            slide = xml(f'ppt/slides/slide{number}.xml')
            assert len(slide.findall('.//p:sp', NS)) >= 5
            tables += len(slide.findall('.//a:tbl', NS))
            speaker = xml(f'ppt/notesSlides/notesSlide{number}.xml')
            notes = ' '.join(node.text or '' for node in speaker.findall('.//a:t', NS))
            assert len(notes.split()) >= 36 and 'Transition' in notes
            path = folder / 'slides' / f'slide-{number:02d}.png'
            with Image.open(path) as frame:
                assert frame.size == (1920, 1080)
        assert tables == 2

    pdf = PdfReader(folder / f'{STEM}.pdf')
    assert len(pdf.pages) == 16
    pdf_pages = [page.extract_text() for page in pdf.pages]
    for value in ('Malak Zahid', 'Sara Maktabi', 'Badreddine Iksi'):
        assert value in pdf_pages[0]
    for number, terms in {
        4: ['277', '455', '172', '28'],
        6: ['274', '277', '98,9'],
        9: ['2,01', '0,16', '91,23', '90,71', '99,44', '99,47', '99,90', '99,89'],
        10: ['99,44', '33,94'],
        11: ['33,94', '35,38'],
        12: ['42', '210', '15', '267'],
        14: ['33,94', '32,78', '35,38', '33,36', '40,07', '37,15',
             '81,95', '81,99', '227', '277', '48,01'],
    }.items():
        assert all(value in pdf_pages[number-1] for value in terms), (number, terms)

    for start in (1, 5, 9, 13):
        overview = Image.new('RGB', (1450, 860), '#d6e4d9')
        for i in range(4):
            n = start + i
            with Image.open(folder / 'slides' / f'slide-{n:02d}.png') as frame:
                small = frame.resize((704,396), Image.Resampling.LANCZOS)
                x, y = 12 + i % 2 * 722, 10 + i // 2 * 428
                overview.paste(small, (x,y))
                ImageDraw.Draw(overview).text((x+9,y+400), f'{n:02d}', fill='#192720')
        overview.save(folder / f'verification-{start:02d}.png')
    print('16 slides natives, 16 notes avec transition, 2 graphiques éditables et 16 pages PDF.')


if __name__ == '__main__':
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument('folder', type=Path)
    main(arguments.parse_args().folder)
