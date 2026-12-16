"""Génère le PowerPoint natif de la soutenance Sign Letter."""

from pathlib import Path
from collections import Counter
import argparse
import json

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE as Shape, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
STEM = 'Sign_Letter_Presentation_Computer_Vision_Accueil'
AUTHORS = 'Malak Zahid, Sara Maktabi et Badreddine Iksi'
FONT = 'Segoe UI'
W, H = 40 / 3, 7.5


def read(key):
    return json.loads((ASSETS / f'{key}.json').read_text(encoding='utf-8'))


colors = read('palette')
INK, MUTED, BORDER, WHITE = (colors[k] for k in ('ink', 'muted', 'border', 'surface'))
PAPER, SAGE, MINT = (colors[k] for k in ('background', 'mint', 'mint-deep'))
GREEN, DARK, ACCENT = (colors[k] for k in ('green', 'dark', 'accent'))
LAVENDER, PEACH = (colors[k] for k in ('lavender', 'peach'))
geometry = read('geometry')
mnist, real = read('results'), read('real_results')
masked, lopo, svm = read('vision_mask_results'), read('lopo_results'), read('landmarks_lopo_results')
mnist_scores = [(mnist[k]['accuracy'], mnist[k]['f1_macro'])
                for k in ('dummy', 'cnn_simple', 'cnn_ameliore', 'cnn_robuste')]
real_scores = [
    (real['accuracy'], real['f1_macro']),
    (masked['accuracy_masked'], masked['f1_macro_masked']),
    (lopo['overall_accuracy_after'], lopo['overall_f1_macro_after']),
    (svm['all_photos']['svm']['accuracy'], svm['all_photos']['svm']['f1_macro']),
]


def rgb(hex_value):
    return RGBColor.from_string(hex_value)


def pct(value, digits=2):
    return f'{value:.{digits}%}'.replace('.', ',').replace('%', '\u00a0%')


def group(value):
    return f'{value:,}'.replace(',', '\u00a0')


def box_bounds(x, y, w, h):
    if min(x, y, w, h) < -1e-5 or x + w > W + .002 or y + h > H + .002:
        raise ValueError(f'Objet hors de la diapositive {(x, y, w, h)}')
    return tuple(Inches(n) for n in (x, y, w, h))


def flat(shape):
    for effect in shape._element.xpath('.//a:effectRef'):
        effect.set('idx', '0')
    return shape


def figure(slide, type_, x, y, w, h, fill, border=None, weight=.8):
    shape = slide.shapes.add_shape(type_, *box_bounds(x, y, w, h))
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
    else:
        shape.fill.background()
    if border:
        shape.line.color.rgb = rgb(border)
        shape.line.width = Pt(weight)
    else:
        shape.line.fill.background()
    return flat(shape)


def panel(slide, x, y, w, h, fill=WHITE, border=BORDER):
    shape = figure(slide, Shape.ROUNDED_RECTANGLE, x, y, w, h, fill, border)
    shape.adjustments[0] = min(.15, .15 / min(w, h))
    return shape


def rect(slide, x, y, w, h, fill, border=None):
    return figure(slide, Shape.RECTANGLE, x, y, w, h, fill, border)


def circle(slide, x, y, size, fill, border=None, weight=1):
    return figure(slide, Shape.OVAL, x - size/2, y - size/2, size, size, fill, border, weight)


def line(slide, x1, y1, x2, y2, color=BORDER, width=1.2):
    shape = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                       Inches(x2), Inches(y2))
    shape.line.color.rgb = rgb(color)
    shape.line.width = Pt(width)
    return flat(shape)


def arrow(slide, x1, y, x2, color=GREEN):
    line(slide, x1, y, x2, y, color, 1.6)
    line(slide, x2 - .08, y - .055, x2, y, color, 1.6)
    line(slide, x2 - .08, y + .055, x2, y, color, 1.6)


def text(slide, value, x, y, w, h, size=18, color=INK, bold=False, align='left', *,
         wrap=True, anchor=MSO_ANCHOR.MIDDLE):
    box = slide.shapes.add_textbox(*box_bounds(x, y, w, h))
    box.name = value.replace('\n', ' ')[:110]
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = wrap
    frame.vertical_anchor = anchor
    frame.margin_top = frame.margin_bottom = frame.margin_left = frame.margin_right = Pt(0)
    for i, entry in enumerate(value.split('\n')):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.text = entry
        p.alignment = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}[align]
        p.space_after = p.space_before = Pt(0)
        p.line_spacing = 1.02
        p.font.name = FONT
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = rgb(color)
    return box


def label(slide, value, x, y, w=5, color=GREEN):
    text(slide, value.upper(), x, y, w, .28, 11, color, True, wrap=False)


def pill(slide, value, x, y, w, fill=SAGE, color=GREEN):
    panel(slide, x, y, w, .38, fill, None)
    text(slide, value, x+.04, y, w-.08, .38, 11.5, color, True, 'center')


def photo(slide, name, x, y, w, h, *, cover=False):
    file = ASSETS / f'{name}.png'
    with Image.open(file) as im:
        iw, ih = im.size
    if cover:
        obj = slide.shapes.add_picture(str(file), *box_bounds(x, y, w, h))
        ratio = w/h
        if iw/ih > ratio:
            obj.crop_left = obj.crop_right = (1 - ratio/(iw/ih))/2
        else:
            obj.crop_top = obj.crop_bottom = (1 - (iw/ih)/ratio)/2
        obj.name = name
        return x, y, w, h
    zoom = min(w/iw, h/ih)
    width, height = iw*zoom, ih*zoom
    bounds = (x + (w-width)/2, y + (h-height)/2, width, height)
    obj = slide.shapes.add_picture(str(file), *box_bounds(*bounds))
    obj.name = name
    return bounds


def hand(slide, key, bounds, color=ACCENT, *, compact=False, wrist=PEACH,
         points=None, weight=2.5, halo=False):
    x, y, w, h = bounds
    points = list(geometry[key] if points is None else points)
    if compact:
        lo_x, hi_x = min(p[0] for p in points), max(p[0] for p in points)
        lo_y, hi_y = min(p[1] for p in points), max(p[1] for p in points)
        scale = min(.8*w/max(hi_x-lo_x,.01), .82*h/max(hi_y-lo_y,.01))
        coords = [(x + w/2 + (u-(lo_x+hi_x)/2)*scale,
                   y + h/2 + (v-(lo_y+hi_y)/2)*scale) for u, v in points]
    else:
        coords = [(x+w*u, y+h*v) for u,v in points]
    segments = [(a,b) for chain in geometry['chains'] for a,b in zip(chain,chain[1:])]
    if halo:
        for a,b in segments:
            line(slide, *coords[a], *coords[b], DARK, weight+1.6)
    for a,b in segments:
        line(slide, *coords[a], *coords[b], color, weight)
    for i, (px, py) in enumerate(coords):
        circle(slide, px, py, .12 if i == 0 else .077, wrist if i == 0 else color,
               DARK if halo else None, .8)
    return coords


deck = Presentation()
deck.slide_width = Inches(W)
deck.slide_height = Inches(H)
deck.core_properties.title = 'Sign Letter · Reconnaissance de l’alphabet manuel ASL'
deck.core_properties.subject = 'Soutenance du module Computer Vision · EMSI'
deck.core_properties.author = AUTHORS
deck.core_properties.language = 'fr-FR'
deck.core_properties.keywords = 'ASL, Computer Vision, CNN, GrabCut, MediaPipe, SVM, LOPO'


def new(dark=False):
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(DARK if dark else PAPER)
    return slide


def brand(slide, x=.66, y=.5, dark=False):
    circle(slide, x+.19, y+.19, .38, ACCENT)
    text(slide, 'S', x, y-.018, .38, .39, 15, INK, True, 'center')
    text(slide, 'Sign Letter', x+.49, y, 1.47, .39, 13.5, WHITE if dark else INK, True)


def heading(slide, section, title, sub=None, dark=False, size=36):
    label(slide, section, .66, .45, 11.9, ACCENT if dark else GREEN)
    text(slide, title, .66, .83, 12.04, .7, size, WHITE if dark else INK, True)
    if sub:
        text(slide, sub, .7, 1.56, 11.95, .40, 15.5, MINT if dark else MUTED)


def footer(slide, page, source='', dark=False):
    border = GREEN if dark else BORDER
    ink = MINT if dark else MUTED
    line(slide, .67, 7.02, 12.66, 7.02, border, .7)
    text(slide, source or 'Sign Letter  ·  EMSI  ·  Computer Vision',
         .68, 7.10, 11.32, .22, 9, ink, wrap=False)
    text(slide, f'{page:02d} / 16', 11.88, 7.085, .78, .25, 10, ink, True, 'right')


def notes(slide, value, transition):
    slide.notes_slide.notes_text_frame.text = value + '\n\nTransition · ' + transition


def item(slide, title, detail, x, y, w, *, dark=False, hue=ACCENT):
    circle(slide, x+.065, y+.153, .10, hue)
    text(slide, title, x+.21, y, w-.21, .31, 16, WHITE if dark else INK, True)
    text(slide, detail, x+.21, y+.37, w-.21, .57, 13.3, MINT if dark else MUTED,
         anchor=MSO_ANCHOR.TOP)


def window(slide, key, x, y, w, h, caption=None):
    panel(slide, x, y, w, h, WHITE, BORDER)
    for i, fill in enumerate((ACCENT, MINT, BORDER)):
        circle(slide, x+.23 + .16*i, y+.18, .07, fill)
    if caption:
        text(slide, caption, x+.73, y+.05, w-.94, .27, 9.6, MUTED)
    line(slide, x+.12, y+.34, x+w-.12, y+.34, BORDER, .6)
    photo(slide, key, x+.12, y+.40, w-.24, h-.52)


def table(slide, data, x, y, widths, height, *, selected=(), cell_colors=None, font=13):
    shape = slide.shapes.add_table(len(data), len(widths),
                                  *box_bounds(x, y, sum(widths), height))
    result = shape.table
    result.first_row = result.horz_banding = False
    for col, width in zip(result.columns, widths):
        col.width = Inches(width)
    for row_ix, values in enumerate(data):
        for col_ix, value in enumerate(values):
            c = result.cell(row_ix, col_ix)
            fill = GREEN if row_ix == 0 else MINT if row_ix in selected else WHITE if row_ix%2 else SAGE
            if cell_colors and (row_ix, col_ix) in cell_colors:
                fill = cell_colors[row_ix, col_ix]
            c.fill.solid()
            c.fill.fore_color.rgb = rgb(fill)
            c.margin_left, c.margin_right = Inches(.12), Inches(.1)
            c.margin_top = c.margin_bottom = Inches(.035)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.text = value
            p = c.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if col_ix == 0 else PP_ALIGN.CENTER
            p.font.name = FONT
            p.font.size = Pt(font)
            p.font.bold = row_ix == 0 or row_ix in selected or fill == ACCENT
            p.font.color.rgb = rgb(WHITE if row_ix == 0 else INK)
    return result


def comparison(slide, labels, scores, x, y, w, h, show_values=False):
    # Le classeur embarqué permet de modifier les deux séries dans PowerPoint.
    data = CategoryChartData()
    data.categories = list(reversed(labels))
    data.add_series('Exactitude', [a for a, _ in reversed(scores)])
    data.add_series('F1 macro', [f for _, f in reversed(scores)])
    frame = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, *box_bounds(x,y,w,h), data)
    chart = frame.chart
    chart.has_legend = chart.has_title = False
    chart.chart_style = 3
    plot = chart.plots[0]
    plot.gap_width = 62
    for series, shade in zip(chart.series, (GREEN, ACCENT)):
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = rgb(shade)
        series.format.line.fill.background()
    val = chart.value_axis
    val.minimum_scale, val.maximum_scale, val.major_unit = 0, 1, .25
    val.tick_labels.number_format = '0%'
    val.tick_labels.font.name = FONT
    val.tick_labels.font.size = Pt(11)
    val.tick_labels.font.color.rgb = rgb(MUTED)
    val.major_tick_mark = XL_TICK_MARK.NONE
    val.has_major_gridlines = True
    val.major_gridlines.format.line.color.rgb = rgb(BORDER)
    val.format.line.color.rgb = rgb(BORDER)
    cat = chart.category_axis
    cat.tick_labels.font.name = FONT
    cat.tick_labels.font.size = Pt(12)
    cat.tick_labels.font.color.rgb = rgb(INK)
    cat.major_tick_mark = XL_TICK_MARK.NONE
    cat.format.line.color.rgb = rgb(BORDER)
    if show_values:
        plot.has_data_labels = True
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        plot.data_labels.number_format = '0.00%'
        plot.data_labels.font.name = FONT
        plot.data_labels.font.size = Pt(12)
        plot.data_labels.font.color.rgb = rgb(INK)


def chart_key(slide, x, y):
    rect(slide, x, y+.077, .14, .14, GREEN)
    text(slide, 'Exactitude', x+.23, y, 1.28, .29, 11.5, MUTED)
    rect(slide, x+1.61, y+.077, .14, .14, ACCENT)
    text(slide, 'F1 macro', x+1.84, y, 1.28, .29, 11.5, MUTED)


# 01 · Couverture
s = new()
photo(s, 'cover-landing', 0, 0, W, H)
brand(s, x=.72, y=.19)
text(s, 'EMSI   /   COMPUTER VISION', 8.48, .22, 4.09, .32, 11.5, GREEN, True, 'right')
line(s, 0, .76, W, .76, BORDER, .7)
circle(s, .81, 2.03, .108, ACCENT)
label(s, 'Alphabet ASL', .96, 1.89, 5.79, GREEN)
title = text(s, 'Sign ', .72, 2.35, 6.65, 1.20, 67, INK, True)
title.name = 'Sign Letter'
word = title.text_frame.paragraphs[0].add_run()
word.text = 'Letter'
word.font.color.rgb = rgb(GREEN)
text(s, 'Reconnaissance de l’alphabet manuel ASL\npar Computer Vision',
     .77, 3.72, 6.00, .89, 23, MUTED)
panel(s, .82, 5.09, 1.57, .45, INK, None)
panel(s, .77, 5.04, 1.57, .45, ACCENT, GREEN)
text(s, 'Réalisé par', .83, 5.04, 1.45, .45, 13.3, INK, True, 'center')
for i,name in enumerate(('Malak Zahid','Sara Maktabi','Badreddine Iksi')):
    text(s,name, .77+i*2.04, 5.74, 1.99, .35, 15.5, INK, True)
for x, y, w, h, angle, hue in (
    (7.56, 1.39, 4.52, 5.32, -25, '87DFB1'),
    (8.03, 1.76, 3.88, 4.94, 16, '94E6B9'),
):
    orbit = figure(s, Shape.OVAL, x, y, w, h, None, hue, .68)
    orbit.rotation = angle % 360
for x, y, hue in (
    (10.70, 1.84, '8BDDB5'), (8.29, 3.62, 'FFCBE0'),
    (11.46, 5.81, PEACH), (8.90, 6.38, 'C8B5F3'),
):
    circle(s, x, y, .105, hue)
footer(s, 1)
notes(s, 'Nous présentons Sign Letter, un projet de Computer Vision pour apprendre l’alphabet '
      'manuel ASL. L’illustration reprend celle de l’écran d’accueil de l’application. '
      'Notre travail a consisté à trouver quelle représentation permet de reconnaître une lettre '
      'lorsque les conditions de prise de vue changent.',
      'Commençons par le problème que rencontre un apprenant devant sa caméra.')

# 02 · Problème
s = new()
heading(s, 'Contexte et problématique', 'Vérifier un geste malgré des images variées',
        'Un apprenant doit savoir si la main qu’il vient de former correspond à la lettre demandée.')
panel(s, .67, 2.20, 5.55, 4.45, DARK, None)
label(s, 'Question de départ', .98, 2.58, 4.7, ACCENT)
text(s, 'Comment reconnaître automatiquement une lettre de l’alphabet ASL à partir d’une image de la main ?',
     .98, 3.06, 4.89, 2.14, 30.5, WHITE, True, anchor=MSO_ANCHOR.TOP)
text(s, 'Entrée  ·  Une image\nSortie  ·  Une lettre statique', 1.01, 5.69, 4.65, .62, 15, MINT)
panel(s, 6.47, 2.20, 6.18, 4.45, WHITE, BORDER)
for i, (key, short) in enumerate((('real-B','B'),('real-L','L'),('real-Y','Y'))):
    x = 6.69+i*1.93
    photo(s,key,x,2.45,1.72,2.12,cover=True)
    text(s,short,x,4.64,1.72,.23,11,GREEN,True,'center')
for i, title in enumerate(('Arrière-plan', 'Éclairage', 'Cadrage', 'Signataire')):
    pill(s, title, 6.71+(i%2)*2.83, 5.21+(i//2)*.52, 2.63)
footer(s, 2, 'Visuels · Photos étiquetées du jeu de données réel')
notes(s, 'Dans un exercice, la vidéo ou la photo sert à vérifier une lettre, par exemple un B. '
      'Le fond, la lumière et le cadrage changent d’une photo à l’autre. Les formes et les '
      'orientations varient aussi entre signataires. Ces images de notre jeu montrent plusieurs '
      'situations de prise de vue.',
      'Voici comment l’application transforme ce problème en un exercice interactif.')

# 03 · Produit
s = new()
heading(s, 'Notre solution', 'Former une lettre et vérifier son geste',
        'Sign Letter associe un parcours d’apprentissage à la reconnaissance visuelle.')
item(s, 'Apprendre', 'Consulter la forme d’une lettre dans le guide de l’alphabet.', .72, 2.33, 3.58)
item(s, 'Capturer', 'Utiliser la webcam ou importer une photo de la main.', .72, 3.55, 3.58)
item(s, 'Vérifier', 'Comparer la lettre reconnue à la cible et obtenir un retour.', .72, 4.77, 3.58)
window(s, 'ui-practice', 4.43, 2.15, 8.23, 4.55, 'Sign Letter  /  Learn & Practice')
footer(s, 3, 'Capture réelle · Analyse d’une photo dans le parcours Learn & Practice')
notes(s, 'Dans le guide, chaque lettre est associée à une description de la main. L’apprenant '
      'peut ensuite importer une photo ou la prendre avec la webcam. Le résultat est comparé '
      'à la lettre cible. Une réponse correcte donne un point et une erreur affiche la lettre '
      'reconnue avec une indication pour recommencer.',
      'Pour entraîner puis évaluer la reconnaissance, nous avons utilisé deux jeux d’images.')

# 04 · Jeux de données
s = new()
heading(s, 'Jeux de données et périmètre', 'Deux jeux d’images, vingt-quatre lettres',
        'Le jeu public sert à l’apprentissage des CNN. Les photos du projet permettent une évaluation par personne.')
for x, title, sub, stats, keys in (
    (.67,'Sign Language MNIST','Photos normalisées · niveaux de gris',
     [(group(geometry['dataset']['train']),'entraînement'),(group(geometry['dataset']['test']),'test'),
      ('28 × 28','pixels')], ('mnist-B','mnist-L','mnist-Y')),
    (6.77,'Photos du projet','Images couleur · fonds et cadrages variés',
     [(str(real['n_images']),'photos'),(str(real['n_persons']),'personnes'),
      (str(geometry['dataset']['classes']),'classes statiques')], ('real-B','real-L','real-Y'))
):
    panel(s,x,2.13,5.89,3.88,WHITE,BORDER)
    text(s,title,x+.25,2.32,5.38,.47,25,INK,True)
    text(s,sub,x+.25,2.84,5.38,.3,13,MUTED)
    for i,(num,unit) in enumerate(stats):
        sx=x+.25+i*1.82
        text(s,num,sx,3.28,1.67,.48,23.5,GREEN,True)
        text(s,unit,sx,3.77,1.66,.26,12,MUTED)
    for i,key in enumerate(keys):
        px=x+.25+i*1.82
        photo(s,key,px,4.27,1.63,1.22,cover=True)
        text(s,key[-1],px,5.55,1.63,.23,11.8,GREEN,True,'center')
panel(s,.67,6.17,11.99,.55,SAGE,None)
text(s,'J et Z nécessitent un mouvement et sont exclues de la reconnaissance statique.',
     .91,6.23,11.52,.40,14.5,GREEN,True)
footer(s,4,'Sources · sign_mnist_prepared.npz · data/real · real_results.json')
notes(s,'Sign Language MNIST fournit 27 455 images d’entraînement et 7 172 de test. Elles ont '
      'déjà une taille de 28 par 28 pixels. Nous avons aussi 277 photos annotées prises par '
      'quatre personnes. Les classes sont les 24 lettres statiques. J et Z s’expriment au '
      'moyen d’un mouvement et restent en dehors de cette tâche.',
      'Voyons comment une image circule dans les deux méthodes de reconnaissance.')

# 05 · Pipeline
s = new()
heading(s,'Pipeline de Computer Vision','De l’image à la lettre prédite',
        'Le détecteur de main alimente deux représentations expérimentées dans le projet.')
steps = [('Acquisition','Photo ou webcam'),('Décodage + EXIF','Orientation du lecteur partagé'),
         ('Détection MediaPipe','Une main · 21 points')]
for i,(title,detail) in enumerate(steps):
    x = .67+i*4.12
    panel(s,x,2.17,3.78,1.0,WHITE,BORDER)
    text(s,title,x+.17,2.30,3.44,.32,17.5,INK,True)
    text(s,detail,x+.17,2.69,3.44,.26,12.2,MUTED)
    if i < 2:
        arrow(s,x+3.81,2.66,x+4.08)
line(s,10.80,3.19,10.80,3.48,GREEN,1.3)
line(s,3.50,3.48,10.80,3.48,GREEN,1.3)
line(s,3.50,3.48,3.50,3.73,GREEN,1.3)
line(s,9.86,3.48,9.86,3.73,GREEN,1.3)
for (x,fill,badge,title,detail,model) in (
    (.67,WHITE,'APPROCHE PIXELS','Image 28 × 28','Recadrage, niveaux de gris, intensités [0, 1].','CNN'),
    (6.77,SAGE,'APPROCHE GÉOMÉTRIQUE','267 caractéristiques','Points, distances et angles standardisés.','SVM RBF')
):
    panel(s,x,3.74,5.89,2.74,fill,BORDER)
    label(s,badge,x+.22,4.02,5.38)
    text(s,title,x+.22,4.44,5.39,.46,22,INK,True)
    text(s,detail,x+.22,4.94,5.40,.30,13.3,MUTED)
    pill(s,model,x+.22,5.70,1.46,GREEN,WHITE)
    arrow(s,x+1.84,5.89,x+2.42)
    text(s,'Lettre prédite',x+2.57,5.68,2.9,.41,15,GREEN,True)
footer(s,5,'Sources · src/data_utils.py · src/preprocess.py · src/hand_geometry.py · api/main.py')
notes(s,'Pillow lit et remet dans le bon sens les photos portant une orientation EXIF dans '
      'le lecteur partagé. MediaPipe produit les points qui localisent la main. La branche '
      'pixels fabrique l’entrée du CNN. La branche géométrique décrit les articulations '
      'avant de les confier au SVM. L’interface utilise cette deuxième branche.',
      'Regardons la transformation des pixels sur une vraie photo.')

# 06 · Prétraitement
s = new()
heading(s,'Détection et traitement d’image','Préparer la photo pour le CNN',
        'Exemple d’une même photo du jeu réel, issue de la classe L.')
for i,(name,title) in enumerate(zip(
    ('prep-original','prep-original','prep-crop','prep-gray','prep-small'),
    ('Photo originale','Détection','Recadrage','Niveaux de gris','28 × 28 pixels')
)):
    x=.67+i*2.45
    panel(s,x,2.20,2.19,2.91,WHITE,BORDER)
    bounds=photo(s,name,x+.15,2.37,1.89,1.95)
    if i==1:
        px,py,pw,ph=bounds
        bx,by,bw,bh=geometry['detect']['box']
        figure(s,Shape.RECTANGLE,px+bx*pw,py+by*ph,bw*pw,bh*ph,None,ACCENT,1.35)
        hand(s,'detect',bounds,points=geometry['detect']['points'],halo=True,weight=1.25)
    text(s,title,x+.04,4.57,2.11,.36,13,INK,True,'center')
    if i<4:
        arrow(s,x+2.22,3.51,x+2.41)
panel(s,.67,5.33,4.14,1.34,DARK,None)
text(s,f"{svm['n_landmarks']} / {svm['n_images']}",.87,5.47,2.19,.58,30,WHITE,True)
text(s,pct(svm['n_landmarks']/svm['n_images'],1),3.04,5.58,1.53,.41,19.5,ACCENT,True,'right')
text(s,'Photos détectées et recadrées',.89,6.16,3.69,.25,12,MINT)
panel(s,5.03,5.33,7.63,1.34,SAGE,None)
text(s,'BGR → RGB pour MediaPipe. BGR → gris pour le CNN.',5.25,5.49,7.15,.36,15,INK,True)
text(s,'OpenCV réduit avec INTER_AREA. La division par 255 ramène les intensités dans [0, 1].',
     5.25,5.94,7.16,.51,12.8,MUTED)
footer(s,6,'Sources · src/preprocess.py · scripts/check_data.py · landmarks_lopo_results.json')
notes(s,'OpenCV représente d’abord la photo en BGR. MediaPipe reçoit une conversion RGB et '
      'donne les positions des articulations. Le recadrage est calculé à partir des extrêmes '
      'des points et d’une marge. Pour le CNN, nous prenons un carré central, passons en gris, '
      'réduisons par interpolation INTER_AREA, puis divisons par 255. Sur le jeu réel, 274 photos '
      'sur 277 fournissent une main recadrée. Ce taux mesure la détection. L’exactitude de '
      'classification mesure les lettres correctement reconnues.',
      'Que fait ensuite le CNN avec cette petite image ?')

# 07 · CNN
s = new()
heading(s,'Première approche','Le CNN apprend les motifs à partir des pixels',
        'Architecture du CNN amélioré utilisé comme référence sur les photos réelles.')
blocks = [
    ('Entrée','28 × 28 × 1','Image en gris'),
    ('Bloc 1','14 × 14 × 32','2 conv. 3 × 3 + ReLU\nMax pooling'),
    ('Bloc 2','7 × 7 × 64','2 conv. 3 × 3 + ReLU\nMax pooling'),
    ('Bloc 3','3 × 3 × 128','1 conv. 3 × 3 + ReLU\nMax pooling'),
    ('Sortie','24 classes','Flatten → Dense 256\nDense 24 + Softmax'),
]
for i,(title, dim, detail) in enumerate(blocks):
    x=.67+i*2.45
    panel(s,x,2.26,2.19,2.88,GREEN if i==4 else WHITE,None if i==4 else BORDER)
    color=WHITE if i==4 else INK
    label(s,title,x+.16,2.52,1.88,ACCENT if i==4 else GREEN)
    text(s,dim,x+.16,2.97,1.88,.55,21,color,True)
    text(s,detail,x+.16,3.70,1.89,.98,13.2,MINT if i==4 else MUTED,
         anchor=MSO_ANCHOR.TOP)
    if i<4:
        arrow(s,x+2.21,3.63,x+2.41)
for i,(title,body) in enumerate((
    ('Convolution','Les filtres réagissent aux contours et composent des formes.'),
    ('Pooling','Le maximum local réduit la taille des cartes de caractéristiques.'),
    ('Softmax','Le score maximal parmi les 24 lettres donne la prédiction.')
)):
    x=.67+i*4.07
    item(s,title,body,x,5.56,3.86)
footer(s,7,'Source · 03_cnn_ameliore.ipynb · 5 convolutions, normalisation par lots et dropout')
notes(s,'Les cinq convolutions utilisent des noyaux 3 par 3. La ReLU conserve les activations '
      'positives et les blocs agrègent progressivement les motifs. Le max pooling réduit '
      'la résolution après chaque bloc. La normalisation par lots et le dropout sont aussi '
      'utilisés. Après aplatissement, la couche dense à 256 unités transmet les caractéristiques '
      'à une sortie softmax de 24 classes.',
      'Pour exposer le CNN à davantage de variations, nous avons augmenté les images d’entraînement.')

# 08 · Augmentation
s = new()
heading(s,'Entraînement et augmentation','Varier les images pendant l’apprentissage',
        'Exemples des transformations appliquées séparément à une même image de la lettre B.')
tiles=(('source','Image source'),('rotation','Rotation'),('translation','Translation'),
       ('zoom','Zoom'),('contraste','Contraste'),('luminosite','Luminosité'),('bruit','Bruit gaussien'))
for i,(name,title) in enumerate(tiles):
    x=.67+i*1.738
    panel(s,x,2.33,1.57,2.22,WHITE,BORDER)
    photo(s,'aug-'+name,x+.12,2.54,1.33,1.33)
    text(s,title,x+.04,3.99,1.49,.33,11.7,INK,True,'center')
panel(s,.67,4.88,5.80,1.57,SAGE,None)
label(s,'CNN amélioré',.88,5.09,5.34)
text(s,'Rotation, translation, zoom et contraste',.88,5.52,5.36,.51,16,INK,True)
panel(s,6.68,4.88,5.98,1.57,LAVENDER,None)
label(s,'CNN robuste',6.91,5.09,5.48)
text(s,'Variations renforcées, luminosité et bruit gaussien',6.91,5.47,5.46,.68,16,INK,True)
footer(s,8,'Sources · 03_cnn_ameliore.ipynb · 03b_cnn_robuste.ipynb · illustrations sur pixels MNIST')
notes(s,'L’augmentation modifie les images d’apprentissage pendant l’entraînement. La rotation, '
      'les translations et le zoom font varier la position et l’échelle. Le contraste, la '
      'luminosité et le bruit changent l’apparence. La variante robuste élargit ces variations et '
      'ajoute du bruit gaussien d’écart type 0,05. Les deux variantes réservent 15 pour cent des '
      'données d’entraînement à la validation. Le test officiel reste séparé.',
      'Comparons les quatre résultats sur le même jeu de test Sign Language MNIST.')

# 09 · Résultats MNIST
s = new()
heading(s,'Évaluation sur Sign Language MNIST','Les CNN dépassent 90 % sur le test officiel',
        'Mêmes 7 172 images de test pour les quatre modèles.')
panel(s,.67,2.17,7.00,4.49,WHITE,BORDER)
chart_key(s,.89,2.36)
mnist_names = ['Classe majoritaire','CNN simple','CNN amélioré','CNN robuste']
comparison(s,mnist_names,mnist_scores,.83,2.76,6.63,3.63)
panel(s,7.84,2.17,4.82,4.49,SAGE,None)
table(s,[['Modèle','Exactitude','F1 macro']]+[
    [n,pct(a),pct(f)] for n,(a,f) in zip(mnist_names,mnist_scores)
],8.02,2.43,[2.04,1.12,1.28],2.75,selected=(3,),font=11.4)
text(s,'CNN amélioré · référence des essais réels',8.06,5.39,4.36,.42,14.2,GREEN,True)
text(s,'Exactitude = part correcte\nF1 macro = moyenne des F1 par lettre',
     8.06,5.94,4.36,.59,12.2,MUTED)
footer(s,9,'Sources · results.json · 02_baselines.ipynb · 03_cnn_ameliore.ipynb · 03b_cnn_robuste.ipynb')
notes(s,'Le CNN simple atteint déjà 91,23 pour cent d’exactitude et le CNN robuste obtient '
      'le meilleur score sur ce test. Le CNN amélioré atteint 99,44 pour cent et sert de '
      'référence pour les essais qui suivent. Le F1 combine la précision et le rappel. '
      'Le calcul macro donne le même poids à chaque lettre.',
      'Il reste à voir comment ce même CNN se comporte sur des photos prises avec des téléphones.')

# 10 · Écart de domaine
s = new(True)
heading(s,'Changement de domaine','Le résultat chute sur les photos réelles',
        'Même CNN amélioré. L’apparence des images et les conditions de capture changent.',True,38)
for x,key,tag,value,detail in (
    (.67,'mnist-B','SIGN LANGUAGE MNIST',mnist_scores[2][0],'28 × 28 pixels · test officiel'),
    (6.77,'real-B','PHOTOS DU PROJET',real_scores[0][0],'94 réponses correctes sur 277')
):
    panel(s,x,2.20,5.89,3.44,GREEN,None)
    label(s,tag,x+.25,2.54,3.26,MINT)
    text(s,pct(value),x+.21,3.13,3.22,.83,39.5,WHITE,True)
    text(s,detail,x+.25,4.33,3.04,.55,12.8,MINT)
    photo(s,key,x+3.50,2.51,2.10,2.78,cover=True)
text(s,'Fond, éclairage, signataire, orientation et cadrage varient. La réduction à 28 × 28 peut effacer des détails des doigts.',
     .76,5.91,11.86,.70,18,MINT,True)
footer(s,10,'Sources · results.json · real_results.json · 04_test_reel.ipynb',True)
notes(s,'Avec le même CNN amélioré, nous passons de 99,44 pour cent sur MNIST à 33,94 pour '
      'cent sur les photos du projet. C’est un changement de domaine. Les images du test '
      'ressemblent moins à celles vues à l’entraînement. Le fond, l’éclairage, la personne et '
      'l’orientation jouent un rôle plausible. À 28 pixels de côté, de petits écarts entre les '
      'doigts peuvent disparaître.',
      'Nous avons testé si le retrait du fond suffisait à améliorer ce modèle.')

# 11 · GrabCut
s = new()
heading(s,'Segmentation classique','GrabCut isole la main du fond',
        'Segmentation d’une photo réelle de la lettre Y avec le pipeline du notebook 07.')
for i,(name,title) in enumerate((
    ('gc-original','Photo recadrée'),('gc-seeds','Initialisation'),
    ('gc-raw','Masque GrabCut'),('gc-close','Fermeture'),('gc-result','Fond neutralisé')
)):
    x=.67+i*2.45
    panel(s,x,2.20,2.19,2.89,WHITE,BORDER)
    bounds=photo(s,name,x+.14,2.34,1.91,2.10)
    if i==1:
        hand(s,'grabcut',bounds,halo=True,weight=1.25)
    text(s,title,x+.04,4.60,2.11,.31,12.7,INK,True,'center')
    if i<4:
        arrow(s,x+2.21,3.51,x+2.41)
panel(s,.67,5.29,5.26,1.34,DARK,None)
text(s,pct(real_scores[0][0])+'  →  '+pct(real_scores[1][0]),.90,5.42,4.80,.61,25.5,WHITE,True)
text(s,'Sans masquage  →  avec masquage',.92,6.11,4.72,.22,11.8,MINT)
panel(s,6.13,5.29,6.53,1.34,SAGE,None)
text(s,'27 prédictions corrigées, 23 dégradées',6.34,5.47,6.06,.42,16,INK,True)
text(s,'Les erreurs de masque, la pose et la résolution influencent encore les pixels.',
     6.35,5.98,6.03,.46,12.7,MUTED)
footer(s,11,'Sources · 07_vision_classique.ipynb · vision_mask_results.json · src/preprocess_mask.py')
notes(s,'Les points et leur enveloppe donnent à GrabCut des exemples de main et de fond. '
      'La dilatation étend la zone candidate. GrabCut utilise les couleurs et les relations entre '
      'pixels voisins. Une fermeture morphologique comble de petites coupures du masque, puis '
      'le fond est remplacé par un gris uniforme. Le CNN garde les mêmes poids et reçoit les '
      'mêmes 277 photos. Le bilan gagne quatre réponses correctes, avec des masques parfois '
      'imparfaits et une résolution toujours faible.',
      'Nous avons alors représenté les articulations directement.')

# 12 · Descripteur
s = new()
heading(s,'Approche géométrique','MediaPipe et SVM classent la pose de la main',
        'Les 21 points en deux dimensions décrivent la position relative des doigts.')
panel(s,.67,2.20,5.16,4.44,DARK,None)
label(s,'21 points détectés',.91,2.48,4.67,ACCENT)
coords=hand(s,'hero',(1.1,2.96,4.22,3.21),compact=True,weight=2.6)
text(s,'Poignet · origine',.92,6.14,2.14,.23,10.8,PEACH,True)
line(s,2.34,6.15,*coords[0],PEACH,1.0)
for i,(k,hue) in enumerate((('G',SAGE),('Q',SAGE))):
    x=6.03+i*1.34
    panel(s,x,5.47,1.23,1.17,hue,None)
    hand(s,k,(x+.04,5.61,1.14,.91),GREEN,compact=True,weight=1.1)
    text(s,k,x+.08,5.51,.29,.22,11,GREEN,True)
panel(s,6.03,2.20,6.63,3.06,WHITE,BORDER)
for i,(num,title) in enumerate((('42','Coordonnées'),('210','Distances'),('15','Cosinus d’angles'))):
    x=6.24+i*2.13
    text(s,num,x,2.53,1.93,.61,33,GREEN,True)
    text(s,title,x,3.16,1.93,.35,12.5,MUTED)
line(s,6.25,3.73,12.41,3.73,BORDER,1)
text(s,'267 variables → standardisation → SVM RBF',6.25,3.93,6.12,.48,17,INK,True)
text(s,'Centrage au poignet, échelle de la paume, orientation conservée.',
     6.25,4.49,6.10,.42,12.5,MUTED)
text(s,'L’orientation aide à différencier G et Q. Le fond n’est pas une variable du descripteur.',
     8.79,5.53,3.76,1.04,14.0,INK,True)
footer(s,12,'Sources · src/hand_geometry.py · src/landmark_model.py · 08_landmarks_lopo.ipynb')
notes(s,'Nous plaçons l’origine au poignet et divisons les coordonnées par une échelle calculée '
      'sur la paume. Le vecteur contient 42 coordonnées, 210 distances entre paires et 15 '
      'cosinus d’angles. Il conserve l’orientation, visible dans les exemples G et Q. Le '
      'StandardScaler ajuste les variables, puis le SVM à noyau RBF apprend des frontières '
      'non linéaires entre lettres. Le fond peut gêner la détection, mais ses pixels ne sont '
      'pas transmis au SVM.',
      'Nous avons évalué ce classificateur sur des personnes complètement réservées au test.')

# 13 · LOPO
s = new()
heading(s,'Protocole Leave-One-Person-Out','Réserver une personne entière au test',
        'Chaque signataire apparaît une fois en test et trois fois en entraînement.')
counts = [entry['n_test'] for entry in lopo['folds']]
cells = {(i+1, i+1):ACCENT for i in range(4)}
lopo_table = [['Itération', *(f'{chr(65+i)} · {n} photos' for i,n in enumerate(counts))]]
lopo_table += [[f'Essai {i+1}',*('Test' if i==j else 'Entraînement' for j in range(4))]
               for i in range(4)]
panel(s,.67,2.16,8.12,4.51,WHITE,BORDER)
table(s,lopo_table,.85,2.43,[1.33,1.57,1.57,1.57,1.57],3.33,cell_colors=cells,font=12.6)
pill(s,'Test réservé',.91,6.02,1.63,ACCENT,INK)
pill(s,'Photos d’entraînement',2.72,6.02,2.32,SAGE,GREEN)
panel(s,8.98,2.16,3.68,4.51,DARK,None)
text(s,'3 + 1',9.22,2.52,3.15,.76,39,WHITE,True)
text(s,'Trois personnes pour entraîner. Une personne entièrement réservée.',
     9.23,3.44,3.11,.95,16,MINT,True)
line(s,9.23,4.68,12.40,4.68,GREEN,.8)
text(s,'StandardScaler ajusté sur l’entraînement de chaque essai.',
     9.23,5.08,3.14,.92,14.1,WHITE)
footer(s,13,'Sources · 06_lopo.ipynb · 08_landmarks_lopo.ipynb · lopo_results.json · landmarks_lopo_results.json')
notes(s,'LOPO signifie Leave-One-Person-Out. Dans chaque ligne, une personne est mise de côté '
      'avec toutes ses images. Le SVM et la standardisation sont ajustés uniquement avec les '
      'trois autres. Le CNN adapté suit le même découpage local et conserve des images '
      'd’entraînement de MNIST. Cela évite une fuite entre photos d’une même personne et permet '
      'd’observer le comportement sur une personne absente de l’entraînement local.',
      'Voici le bilan de toutes les approches sur les 277 photos.')

# 14 · Comparaison réelle
s = new()
heading(s,'Résultats sur les photos du projet','81,95 % avec MediaPipe et SVM en LOPO',
        'Chaque score agrège les prédictions sur les mêmes 277 photographies.')
panel(s,.67,2.12,8.62,4.56,WHITE,BORDER)
chart_key(s,.96,2.30)
real_names = ['CNN amélioré','CNN + GrabCut','CNN adapté · LOPO','MediaPipe + SVM · LOPO']
comparison(s,real_names,real_scores,.76,2.69,8.38,3.73,True)
panel(s,9.47,2.12,3.19,4.56,DARK,None)
text(s,f"{svm['all_photos']['svm']['correct']} / {svm['n_images']}",9.69,2.47,2.72,.55,29,WHITE,True)
text(s,'prédictions correctes',9.69,3.06,2.69,.31,13,MINT)
gain = (real_scores[-1][0] - real_scores[0][0])*100
text(s,f'+{gain:.2f}'.replace('.',',')+' points',9.69,3.71,2.72,.54,25,ACCENT,True)
text(s,'par rapport au CNN amélioré',9.70,4.23,2.67,.42,11.7,MINT)
line(s,9.69,4.85,12.39,4.85,GREEN,.8)
text(s,'3 abstentions comptées comme erreurs. Les protocoles d’entraînement diffèrent.',
     9.69,5.11,2.68,1.06,12.6,WHITE,anchor=MSO_ANCHOR.TOP)
footer(s,14,'Sources · real_results.json · vision_mask_results.json · lopo_results.json · landmarks_lopo_results.json')
notes(s,'Le CNN amélioré produit 33,94 pour cent d’exactitude. Le fond masqué donne 35,38, '
      'puis l’adaptation LOPO du CNN donne 40,07. Avec MediaPipe et le SVM, 227 réponses sont '
      'correctes sur 277, pour une exactitude de 81,95 et un F1 macro de 81,99. Les trois '
      'abstentions sont comptées comme des erreurs. Le gain est de 48,01 points sur ce jeu. '
      'Les deux premiers essais utilisent les mêmes poids préentraînés et les deux derniers '
      'apprennent sur des photos locales en LOPO. Le résultat concerne ces données et ces '
      'protocoles.',
      'Regardons comment la méthode géométrique a été intégrée dans l’application.')

# 15 · Architecture et démonstration
s = new()
heading(s,'Architecture et démonstration','La reconnaissance au cœur de l’application',
        'L’interface transmet une image. Le service renvoie la lettre ou signale l’absence de points.')
for i,(small,title) in enumerate((
    ('ENTRÉE','Utilisateur'),('INTERFACE','React'),('REQUÊTE','FastAPI'),('VISION','MediaPipe'),
    ('VARIABLES','Descripteur'),('PRÉDICTION','SVM RBF'),('SORTIE','Résultat')
)):
    x=.67+i*1.738
    panel(s,x,2.13,1.57,.73,SAGE if i%2==0 else WHITE,BORDER)
    label(s,small,x+.10,2.21,1.37)
    text(s,title,x+.10,2.50,1.38,.26,13.2,INK,True)
    if i<6:
        arrow(s,x+1.585,2.49,x+1.72)
window(s,'ui-spell',.67,3.06,7.23,3.17,'Épellation lettre par lettre')
panel(s,8.07,3.06,4.59,3.17,WHITE,BORDER)
photo(s,'ui-assistant',8.19,3.21,2.12,2.85)
text(s,'Assistant pédagogique',10.43,3.58,2.04,.72,15.5,INK,True)
text(s,'Compare des gestes et cite les fiches utilisées.',10.44,4.54,1.98,.73,12.1,MUTED)
panel(s,.67,6.37,11.99,.40,DARK,None)
text(s,'Démo en direct  ·  Importer une photo, vérifier la lettre, puis ouvrir l’épellation.',
     .86,6.42,11.56,.28,11.9,WHITE,True)
footer(s,15,'Sources · App.jsx · SpellMessage.jsx · LearningAssistant.jsx · api/main.py')
notes(s,'React envoie une image à FastAPI. La route predict landmarks utilise MediaPipe, le '
      'descripteur et le SVM final. Une lettre reconnue est renvoyée au navigateur. En mode '
      'webcam, l’épellation demande trois résultats identiques et réarme après deux images '
      'sans main. L’assistant pédagogique récupère des fiches pertinentes et les cite. Pour la '
      'démo, ouvrons l’exercice avec une photo de A puis le mode d’épellation.',
      'Après la démonstration, retenons les enseignements et les prochaines validations.')

# 16 · Conclusion
s = new(True)
brand(s,dark=True)
label(s,'Conclusion et perspectives',.68,1.07,6.6,ACCENT)
text(s,'Merci pour\nvotre attention',.66,1.55,8.3,1.83,51,WHITE,True)
text(s,'Les points de la main améliorent la reconnaissance sur nos photos et alimentent l’exercice interactif.',
     .70,3.53,7.73,.72,17,MINT)
panel(s,9.00,.66,3.65,3.71,GREEN,None)
hero = photo(s,'hero',9.20,.85,3.25,3.30)
hand(s,'hero',hero,halo=True,weight=2.0)
for i,(heading_,detail) in enumerate((
    ('Enseignement','Le score sur MNIST s’écarte du résultat en conditions réelles.'),
    ('Limites','277 photos de quatre personnes. Gestes statiques et dépendance à la détection.'),
    ('Perspectives','Nouveaux signataires, mouvements J et Z, stabilité et latence en vidéo.')
)):
    x=.67+i*4.07
    panel(s,x,4.72,3.85,1.84,GREEN,None)
    text(s,heading_,x+.19,4.95,3.47,.35,17,WHITE,True)
    text(s,detail,x+.19,5.41,3.47,.88,13,MINT,anchor=MSO_ANCHOR.TOP)
footer(s,16,dark=True)
notes(s,'Le score élevé sur un jeu standard ne prédit pas à lui seul le comportement en usage '
      'réel. Sur nos quatre signataires, la description géométrique a amélioré la reconnaissance '
      'et permis le retour dans les exercices. Nous devons enrichir le jeu et valider sur de '
      'nouvelles personnes. Les lettres dynamiques J et Z demandent une analyse temporelle. Une '
      'évaluation vidéo mesurera aussi la stabilité et la latence de bout en bout.',
      'Merci pour votre attention. Nous pouvons revenir sur une méthode, un résultat ou la démonstration.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT.parent / f'{STEM}.pptx')
    args = parser.parse_args()
    assert len(deck.slides) == 16
    assert Counter(shape.has_chart for slide in deck.slides for shape in slide.shapes)[True] == 2
    deck.save(args.output)
    print(args.output)
