# Construit et tient à jour historique.json : une ligne par séance de la BVMAC
# (indice BVMAC All Share, capitalisation, cours et volumes des titres échangés).
# Usage : python3 historique.py            -> ajoute les séances manquantes depuis la dernière connue
#         python3 historique.py --jours 730 -> rattrapage sur 730 jours
import datetime, json, os, re, sys
from maj_cote import analyse, telecharge, texte_pdf, sans_accents, nombre, CODES

ICI = os.path.dirname(os.path.abspath(__file__))
FICHIER = os.path.join(ICI, 'historique.json')


def volumes(texte):
    t = texte.replace('\u00a0', ' ').replace('\u202f', ' ')
    q = {}
    for n, nom in re.findall(r'(\d[\d ]*)\s+actions?\s+\**\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ\- ]{1,40}?)\s*\**\s+ont été échangées', t):
        cle = sans_accents(nom).upper().strip()
        code = CODES.get(cle) or next((v for k, v in CODES.items() if k in cle), None)
        if code: q[code] = q.get(code, 0) + int(nombre(n))
    return q


def bulletin(d):
    for an, mois in {(d.year, d.month), ((d + datetime.timedelta(days=7)).year, (d + datetime.timedelta(days=7)).month)}:
        url = 'https://www.bvm-ac.org/wp-content/uploads/%d/%02d/BOC-%s.pdf' % (an, mois, d.strftime('%Y%m%d'))
        try:
            return texte_pdf(telecharge(url))
        except Exception:
            continue
    return None


def main():
    jours = int(sys.argv[sys.argv.index('--jours') + 1]) if '--jours' in sys.argv else 0
    h = json.load(open(FICHIER, encoding='utf-8')) if os.path.exists(FICHIER) else {'seances': []}
    connues = {s['d'] for s in h['seances']}
    auj = datetime.date.today()
    debut = auj - datetime.timedelta(days=jours) if jours else (datetime.date.fromisoformat(max(connues)) if connues else auj - datetime.timedelta(days=10))
    d, ajout, exemple = auj, 0, None
    while d >= debut:
        if d.weekday() < 5 and d.isoformat() not in connues:
            txt = bulletin(d)
            if txt:
                r = analyse(txt)
                if r.get('indice') or r['cours']:
                    s = {'d': d.isoformat()}
                    if r.get('indice'): s['i'] = r['indice']
                    if r.get('cap'): s['cap'] = r['cap']
                    if r['cours']: s['c'] = r['cours']
                    q = volumes(txt)
                    if q: s['q'] = q
                    h['seances'].append(s); ajout += 1
                    if exemple is None: exemple = txt
                    print('séance', d, s)
        d -= datetime.timedelta(days=1)
    h['seances'].sort(key=lambda s: s['d'])
    h['maj'] = auj.isoformat()
    json.dump(h, open(FICHIER, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    if exemple and jours:
        open(os.path.join(ICI, 'boc_exemple.txt'), 'w', encoding='utf-8').write(exemple[:40000])
    print('séances ajoutées :', ajout, '· total :', len(h['seances']))


if __name__ == '__main__':
    main()
