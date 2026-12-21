"""Gravuras locais em uma prancheta de 100 unidades. Apenas constantes internas entram no SVG."""
from functools import lru_cache

# Fundo, borda, tinta, papel, detalhe, tom intermediário.
PALETTES = (
    ('#EADDEF', '#947B9D', '#654F70', '#FFF9EE', '#C28B47', '#BFA5CD'),
    ('#E3E8D6', '#849574', '#50694F', '#FFFBEF', '#B77F42', '#A5B88D'),
    ('#D4DFF1', '#7486AC', '#465780', '#FFFAF2', '#BC854C', '#9EAED2'),
    ('#E4D2E6', '#91688D', '#643F67', '#FFF4E7', '#B37A46', '#C18DAA'),
    ('#FAE8CE', '#C69861', '#805D73', '#FFFBF1', '#B47739', '#E6B978'),
    ('#424365', '#9286B6', '#F4E5FC', '#FFF2D7', '#FAD18B', '#BDB6EC'),
)
LOCKED = ('#E6E3E9', '#AAA4B4', '#81788E', '#F9F8FA', '#93899F', '#C2BBCA')

FRAMES = {
    'round': 'M50 4A46 46 0 1 1 49.99 4Z',
    'hex': 'M43 6Q50 2 57 6L85 22Q91 26 91 33V67Q91 74 85 78L57 94Q50 98 43 94L15 78Q9 74 9 67V33Q9 26 15 22Z',
    'shield': 'M43 6Q50 3 57 6L85 17Q91 19 91 26V58Q91 78 50 96Q9 78 9 58V26Q9 19 15 17Z',
    'arch': 'M9 46A41 41 0 0 1 91 46V82Q91 94 79 94H21Q9 94 9 82Z',
    'diamond': 'M40 9Q50 -1 60 9L91 40Q101 50 91 60L60 91Q50 101 40 91L9 60Q-1 50 9 40Z',
    'seal': 'M41 9Q50 0 59 9Q62 13 71 12Q83 12 84 25Q84 31 91 36Q99 42 93 51Q90 56 92 63Q95 74 83 77Q77 79 74 86Q70 96 59 92Q50 88 41 92Q30 96 26 86Q23 79 17 77Q5 74 8 63Q10 56 7 51Q1 42 9 36Q16 31 16 25Q17 12 29 12Q38 13 41 9Z',
    'ticket': 'M25 8H75Q78 16 90 20V41Q79 50 90 59V80Q78 84 75 92H25Q22 84 10 80V59Q21 50 10 41V20Q22 16 25 8Z',
    'ribbon': 'M15 17Q15 6 26 6H74Q85 6 85 17V89Q85 96 78 93L50 82L22 93Q15 96 15 89Z',
    'oval': 'M50 4A38 46 0 1 1 49.99 4Z',
    'tile': 'M30 8H70Q92 8 92 30V70Q92 92 70 92H30Q8 92 8 70V30Q8 8 30 8Z',
    'octagon': 'M34 6H66Q71 6 75 10L90 25Q94 29 94 34V66Q94 71 90 75L75 90Q71 94 66 94H34Q29 94 25 90L10 75Q6 71 6 66V34Q6 29 10 25L25 10Q29 6 34 6Z',
}


def path(d, fill='none', line='ink', width=3):
    return f'<path d="{d}" fill="{fill}" stroke="{line}" stroke-width="{width}"/>'


def dot(x, y, r, fill='ink'):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'


def glint(x, y, r=8, fill='accent'):
    return (f'<g transform="translate({x} {y}) scale({r/10})">'
            + path('M0 -10Q1 -1 9 0Q1 1 0 10Q-1 1 -9 0Q-1 -1 0 -10', fill, 'none') + '</g>')


def moon(x, y, r, fill='ink'):
    return (f'<g transform="translate({x} {y}) scale({r/20})">'
            + path('M3 -20A20 20 0 1 0 19 7A18 18 0 0 1 3 -20', fill, 'none') + '</g>')


def disc(x, y, r):
    return dot(x, y, r, 'ink') + dot(x, y, r-3, 'paper')


def paw(x, y):
    return (path(f'M{x-9} {y+5}q9 -19 18 0q2 6 -4 5q-5 -2 -10 0q-6 1 -4 -5', 'ink', 'none')
            + ''.join(dot(x+i, y+j, 3) for i, j in ((-10,-3),(-4,-9),(4,-9),(10,-3))))


BOOK = path('M24 48Q38 44 50 54Q62 44 76 48V70Q61 66 50 75Q39 66 24 70ZM50 54V74', 'paper')
RAYS = path('M50 31V23M39 34L34 27M61 34L66 27', line='accent')
ORBIT = '<ellipse cx="50" cy="50" rx="30" ry="12" transform="rotate(-32 50 50)" fill="none" stroke="ink" stroke-width="3"/>'

# ID estável → silhueta, nome do motivo e composição. Missões omitem a data da chave.
DESIGNS = {
    'paw': ('hex', 'Escada e bandeira',
            path('M25 72V63H37V53H49V43H74V72', 'paper', 'none')
            + path('M25 72V63H37V53H49V43H74M49 43V21')
            + path('M51 22Q62 20 73 29Q64 36 51 34Z','accent','none') + glint(32,36)),
    'start': ('round', 'Ampulheta',
              path('M34 26H66Q66 42 53 50Q66 58 66 74H34Q34 58 47 50Q34 42 34 26Z','paper')
              + path('M41 37H59L50 46ZM40 69L50 58L60 69Z','accent','none') + path('M30 26H70M30 74H70')),
    'first_focus': ('hex', 'Cronômetro',
                    disc(50,56,24) + path('M45 26H55M50 26V32M67 39L72 34M50 56L61 45',width=4)
                    + dot(50,56,3.5) + glint(50,68,6) + path('M35 25L32 20M65 25L68 20',line='accent')),
    'free': ('diamond', 'Avião de papel',
             path('M22 49L74 29L57 73L45 57Z','paper') + path('M45 57L74 29L40 54L39 66Z','tone')
             + glint(40,34,6)),
    'manual': ('tile', 'Caderno e lápis',
               path('M29 26H63V75H29ZM37 26V75M25 38H32M25 51H32M25 64H32','paper')
               + path('M48 62L51 51L72 30L80 38L59 59Z','tone') + path('M67 35L75 43')),
    'days3': ('arch', 'Três amanheceres',
              dot(50,60,17,'accent') + path('M20 61H80V78H20Z','bg','none') + path('M21 61H79M31 69H69M43 77H57')
              + glint(32,39,5) + glint(50,28,8) + glint(68,39,5)),
    'moon': ('arch', 'Leitura ao luar', BOOK + moon(48,32,14) + glint(64,25,6) + glint(29,37,4)),
    'book': ('tile', 'Biblioteca',
             path('M25 32H36V71H25ZM36 26H47V71H36ZM51 34L61 31L73 68L63 71Z','paper')
             + path('M26 41H34M38 60H45M56 43L62 41',line='accent') + path('M21 73H79')),
    'steps_10': ('ribbon', 'Trilha',
                 path('M33 72Q70 57 45 52Q20 45 50 36M49 70Q82 56 56 49',line='ink')
                 + glint(55,27,10) + dot(34,33,2,'accent')),
    'timer': ('seal', 'Chama de foco',
              path('M47 21C54 39 22 42 31 64Q36 74 48 76Q35 62 51 48Q50 57 60 59Q65 68 55 76C76 71 76 49 63 38Q62 47 57 46Q61 31 47 21','ink','none')
              + glint(51,66,7)),
    'calendar': ('ticket', 'Calendário marcado',
                 path('M27 32H73V71H27ZM27 43H73','paper') + path('M38 27V36M62 27V36',width=5)
                 + path('M50 56L56 62L66 50',line='accent',width=4) + dot(37,53,3,'tone') + dot(37,62,3,'tone')),
    'days7': ('round', 'Sete luzes',
              moon(48,48,20) + ''.join(dot(x,y,3,'accent') for x,y in
              [(28,37),(39,26),(55,24),(68,32),(75,47),(71,62),(59,74)])),
    'goal': ('shield', 'Alvo diário', disc(48,52,23) + dot(48,52,12,'tone') + dot(48,52,5)
             + path('M48 52L71 29M63 36V26M63 36H74',line='accent',width=4)),
    'outfit': ('oval', 'Pingente da Luna',
               path('M24 34Q50 48 76 34V44Q50 58 24 44Z','tone') + path('M50 51V57')
               + disc(50,65,12) + glint(50,65,7)),
    'hours5': ('round', 'Planeta em órbita', dot(50,50,18,'tone') + ORBIT + glint(34,28,8) + dot(72,66,3,'accent')),
    'star': ('seal', 'Estrela guia',
             path('M50 24L58 41L77 44L63 57L66 75L50 66L34 75L37 57L23 44L42 41Z','paper')
             + glint(50,51,10) + path('M28 35L24 30M72 35L76 30',line='accent')),
    'constellation': ('arch', 'Constelação',
                      path('M23 62L37 38L55 57L73 32M55 57L66 72')
                      + ''.join(dot(x,y,4,'ink') for x,y in [(23,62),(37,38),(55,57),(66,72)])
                      + glint(73,32,10) + glint(34,69,5)),
    'explorer_5': ('octagon', 'Bússola',
                   disc(50,50,27) + path('M66 31L56 56L34 69L44 44Z','tone')
                   + path('M66 31L56 56L44 44Z','accent','none') + dot(50,50,3)),
    'focus20': ('hex', 'Pulso de foco',
                path('M21 54H34L42 36L51 66L59 47L64 54H79',width=4) + glint(61,31,7)),
    'cycle': ('round', 'Ciclo completo',
              path('M27 44A24 24 0 0 1 70 36L70 25M70 36H59M73 56A24 24 0 0 1 30 64V75M30 64H41',width=4)
              + path('M41 50L48 57L60 43',line='accent',width=4)),
    'long': ('diamond', 'Camadas de concentração',
             path('M25 61L50 48L75 61L50 74Z','ink','none') + path('M25 51L50 38L75 51L50 64Z','tone','none')
             + path('M25 41L50 28L75 41L50 54Z','paper','ink',2) + glint(50,41,6)),
    'modes': ('ticket', 'Três caminhos',
              path('M50 74V30M50 62Q50 47 31 44M50 62Q50 47 69 44M31 52L29 43L38 38M69 52L71 43L62 38')
              + glint(50,29,9)),
    'bloom_25': ('shield', 'Broto',
                 path('M50 71V57Q49 36 23 37Q24 55 50 57Q50 34 76 32Q76 56 50 57','ink')
                 + path('M50 57L65 43',line='bg',width=2) + RAYS),
    'orbit_14': ('oval', 'Órbita dupla',
                 ORBIT + '<g transform="rotate(89 50 50)">'+ORBIT+'</g>' + dot(50,50,6,'accent') + glint(69,32,7)),
    'master_25': ('ribbon', 'Laureado do tempo',
                  disc(50,46,18) + path('M50 35V46L59 51M26 48Q26 67 45 71M74 48Q74 67 55 71')
                  + glint(50,21,6)),
    'stellar': ('arch', 'Farol estelar',
                path('M38 77L44 43H56L62 77ZM39 43H61L50 30Z','paper')
                + path('M44 54H56M42 64H58M29 77H71') + glint(50,23,7) + path('M34 38L23 34M66 38L77 34',line='accent')),
    'trophy': ('round', 'Troféu',
               path('M34 35H21Q22 54 40 55M66 35H79Q78 54 60 55M50 61V72M38 73H62')
               + path('M33 29H67Q67 60 50 61Q33 60 33 29Z','paper') + glint(50,43,10)),
    'universe_30': ('seal', 'Lua coroada',
                    moon(48,57,19) + path('M36 23L43 29L50 19L57 29L64 23L61 35H39Z','accent','none') + glint(62,53)),
    'shower_100': ('diamond', 'Chuva de estrelas',
                   path('M29 57L48 38M42 67L61 48M56 68L69 55') + glint(52,33,8) + glint(67,42,6) + glint(34,65,5)),
    'beyond_250': ('arch', 'Além do horizonte',
                   moon(46,37,16,'paper') + glint(65,29,7)
                   + path('M18 72L37 53L50 66L63 50L82 72L82 78H18Z','tone','none') + path('M31 78H69',line='paper')),
    'horizons_500': ('hex', 'Telescópio',
                     path('M26 46L65 25L74 43L33 58ZM51 51V73M51 54L36 73M51 54L66 73','tone')
                     + path('M56 30L64 47') + glint(33,31,7)),
    'journey_1000': ('round', 'Lua e patinha', moon(42,48,23,'paper') + paw(66,52) + glint(60,28,7)),
    'festival_demo': ('seal', 'Lanterna', path('M36 37H64V65H36ZM32 37L50 24L68 37ZM32 68H68','paper') + glint(50,51,10)),
    'week:seconds': ('hex', 'Pegadas', paw(41,59) + paw(61,37)),
    'week:days': ('arch', 'Aurora', RAYS + dot(50,61,19,'accent') + path('M20 61H80V81H20Z','bg','none') + path('M20 61H80M33 70H67')),
    'week:focus': ('diamond', 'Cristal', path('M25 44L37 32H63L75 44L50 73ZM25 44H75M39 44L50 73L61 44L50 32L39 44','paper')),
    'month:seconds': ('oval', 'Lua de ouro', moon(45,49,23,'accent') + glint(62,38,9,'ink')),
    'month:days': ('ticket', 'Mapa', path('M27 32L43 39L57 32L73 39V70L57 63L43 70L27 63ZM43 39V70M57 32V63','paper') + glint(50,50,6)),
    'month:weeks': ('round', 'Aurora lunar', moon(50,38,16) + path('M22 57Q45 48 75 72M25 72Q55 48 78 57') + glint(65,30,6)),
}


def design_key(key):
    if key.startswith(('week:', 'month:')):
        return key.split(':')[0] + ':' + key.split(':')[-1]
    return key


@lru_cache(maxsize=96)
def insignia_svg(key, rank, unlocked):
    frame, _, motif = DESIGNS[key]
    d = FRAMES[frame]
    bg, edge, ink, paper, accent, tone = PALETTES[rank] if unlocked else LOCKED
    for token, color in zip(('bg', 'ink', 'paper', 'accent', 'tone'), (bg, ink, paper, accent, tone)):
        motif = motif.replace(f'"{token}"', f'"{color}"')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" stroke-linecap="round" stroke-linejoin="round">
    <path d="{d}" fill="{edge}" opacity=".16" transform="translate(0 3)"/>
    <path d="{d}" fill="{bg}" stroke="{edge}" stroke-width="2.5"/>
    <path d="{d}" transform="translate(4 4) scale(.92)" fill="none" stroke="{paper}" stroke-width="1.6" opacity=".85"/>
    {motif}</svg>"""
