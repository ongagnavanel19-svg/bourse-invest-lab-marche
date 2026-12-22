# Met à jour marche.json à partir du bulletin officiel de la cote (BOC) publié par la BVMAC.
# Lancé automatiquement par GitHub Actions chaque jour ouvré (voir .github/workflows/cote.yml).
import datetime, json, os, re, subprocess, sys, unicodedata, urllib.request

MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
CODES = {'SOCAPALM': 'SOCAPALM', 'SAFACAM': 'SAFACAM', 'SEMC': 'SEMC', 'BANGE': 'BANGE', 'SCG-RE': 'SCGRE', 'SCGRE': 'SCGRE',
         'BGFI HC': 'BGFI', 'BGFI HOLDING CORPORATION': 'BGFI', 'LA REGIONALE': 'LRB', 'REGIONALE': 'LRB', 'RENAPROV': 'RENAP', 'RENAP': 'RENAP'}
UA = {'User-Agent': 'Mozilla/5.0 (BourseInvestLAB cote; +https://bourse-invest-lab.netlify.app)'}


def sans_accents(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def nombre(s):
    s = re.sub(r'[\s\u00a0\u202f.]', '', s).replace(',', '.')
    return float(s)


def analyse(texte):
    """Extrait du texte d'un bulletin : numéro, indice, capitalisation et cours des titres échangés."""
    t = texte.replace('\u00a0', ' ').replace('\u202f', ' ')
    out = {'cours': {}}
    m = re.search(r'BULLETIN OFFICIEL DE LA COTE N°\s*(\d+)', t)
    if m: out['num'] = m.group(1)
    m = re.search(r'BVMAC-AS\s*\**\s*(\d{1,2} ?\d{3},\d{2})', t)
    if not m: m = re.search(r'All Share Index[^.]{0,120}?(\d{1,2} ?\d{3},\d{2}) ?points', t)
    if m: out['indice'] = nombre(m.group(1))
    m = re.search(r'capitalisation boursi[eè]re[^.]{0,160}?(\d{1,3}(?: \d{3}){3,4})\s*\**\s*\(', t, re.I)
    if m: out['cap'] = round(nombre(m.group(1)) / 1e9, 2)
    for q, nom, px in re.findall(r'(\d[\d ]*)\s+actions?\s+\**\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ\- ]{1,40}?)\s*\**\s+ont été échangées au prix unitaire de\s*\**\s*FCFA\s*([\d ]+\d)', t):
        cle = sans_accents(nom).upper().strip()
        code = CODES.get(cle) or next((v for k, v in CODES.items() if k in cle), None)
        if code: out['cours'][code] = int(nombre(px))
    return out


def telecharge(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def texte_pdf(data):
    open('/tmp/boc.pdf', 'wb').write(data)
    return subprocess.run(['pdftotext', '-layout', '/tmp/boc.pdf', '-'], capture_output=True, text=True).stdout + \
        subprocess.run(['pdftotext', '/tmp/boc.pdf', '-'], capture_output=True, text=True).stdout


def avis_recents():
    try:
        html = telecharge('https://www.bvm-ac.org/avis-de-la-bvmac/').decode('utf-8', 'ignore')
    except Exception as e:
        print('avis indisponibles :', e); return []
    out = []
    for titre in re.findall(r'<h3[^>]*>\s*(?:<a[^>]*>)?\s*(AVIS N°[^<]{10,220})', html)[:6]:
        titre = re.sub(r'\s+', ' ', titre).strip()
        sujet = re.sub(r'^AVIS N°\s*\S+\s*', '', titre)
        sujet = sujet[0].upper() + sujet[1:] if sujet else titre
        out.append({'d': '', 't': 'BVMAC : ' + sujet.replace('&#8211;', '–').replace('&#8217;', '’'), 's': titre.split(' ')[1] if ' ' in titre else '', 'm': 8})
    return out


def main():
    chemin = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'marche.json')
    m = json.load(open(chemin, encoding='utf-8'))
    jour = datetime.date.today()
    for k in range(0, 6):
        d = jour - datetime.timedelta(days=k)
        if d.isoformat() <= m['date']: break
        url = 'https://www.bvm-ac.org/wp-content/uploads/%d/%02d/BOC-%s.pdf' % (d.year, d.month, d.strftime('%Y%m%d'))
        try:
            data = telecharge(url)
        except Exception as e:
            print('pas de bulletin', d, e); continue
        r = analyse(texte_pdf(data))
        print('bulletin', d, r)
        if not r.get('indice') and not r['cours']: continue
        m['cours'].update(r['cours'])
        if r.get('indice'): m['indice'] = r['indice']
        if r.get('cap'): m['cap'] = r['cap']; m['capDate'] = d.isoformat()
        m['date'] = d.isoformat()
        m['ref'] = 'bulletin officiel BVMAC' + (' n° ' + r['num'] if r.get('num') else '') + ' du %d %s %d' % (d.day, MOIS[d.month - 1], d.year)
        av = avis_recents()
        if av:
            connus = {x['t'] for x in m.get('nouvelles', [])}
            for a in av:
                if a['t'] not in connus:
                    a['d'] = '%d %s %d' % (d.day, MOIS[d.month - 1][:4] + '.' if len(MOIS[d.month - 1]) > 4 else MOIS[d.month - 1], d.year)
                    m.setdefault('nouvelles', []).insert(0, a)
            m['nouvelles'] = m['nouvelles'][:12]
        json.dump(m, open(chemin, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('marche.json mis à jour au', m['date']); return
    print('rien de nouveau')


if __name__ == '__main__':
    main()
