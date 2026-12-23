"""Robot des rappels de Bourse Invest LAB.
Chaque soir, envoie une notification aux élèves qui ont activé les rappels
et qui n'ont pas encore appris dans la journée (heure de Libreville).
Secrets GitHub nécessaires : ROBOT_PASSWORD et VAPID_PRIVATE."""
import json, os, sys, datetime, requests
from pywebpush import webpush, WebPushException

API_KEY = 'AIzaSyD8t7YJIw7Hmf7GweJGnny0qLVQGMTnnmg'   # clé publique de l'application web (non secrète)
PROJET = 'bourse-invest-lab'
ROBOT = 'robot@bourse-invest-lab.firebaseapp.com'
CONTACT = 'mailto:ongagnavanel19@gmail.com'
BASE = 'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents' % PROJET

MSG = {
 'fr': {'serie': [('Ta flamme de {n} jours est en danger', 'Une leçon de 5 minutes suffit pour la garder. Delix t\'attend !'),
                  ('{n} jours d\'affilée : ne lâche rien', 'Fais ta leçon du jour avant minuit pour garder ta série.')],
        'base':  [('Ta leçon du jour t\'attend', '5 minutes pour mieux comprendre la bourse de la CEMAC. On y va ?'),
                  ('Le défi marché du jour est prêt', 'Un petit calcul sur les vrais cours de la BVMAC. À toi de jouer !'),
                  ('Delix a une question pour toi', 'Une leçon rapide aujourd\'hui, et ta flamme s\'allume.')]},
 'en': {'serie': [('Your {n}-day streak is at risk', 'A 5-minute lesson is enough to keep it. Delix is waiting!'),
                  ('{n} days in a row: keep going', 'Do today\'s lesson before midnight to keep your streak.')],
        'base':  [('Your lesson of the day is waiting', '5 minutes to better understand the CEMAC stock market. Ready?'),
                  ('Today\'s market challenge is ready', 'A quick calculation on real BVMAC prices. Your turn!'),
                  ('Delix has a question for you', 'One quick lesson today and your flame lights up.')]},
 'es': {'serie': [('Tu racha de {n} días está en peligro', 'Una lección de 5 minutos basta para mantenerla. ¡Delix te espera!'),
                  ('{n} días seguidos: no te rindas', 'Haz la lección de hoy antes de medianoche para mantener tu racha.')],
        'base':  [('Tu lección del día te espera', '5 minutos para entender mejor la bolsa de la CEMAC. ¿Vamos?'),
                  ('El reto de mercado del día está listo', 'Un cálculo rápido con cotizaciones reales de la BVMAC. ¡Te toca!'),
                  ('Delix tiene una pregunta para ti', 'Una lección rápida hoy y tu llama se enciende.')]},
}

def jeton():
    r = requests.post('https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=' + API_KEY,
                      json={'email': ROBOT, 'password': os.environ['ROBOT_PASSWORD'], 'returnSecureToken': True}, timeout=30)
    r.raise_for_status(); return r.json()['idToken']

def abonnes(tok):
    page = None
    while True:
        p = {'pageSize': 300}
        if page: p['pageToken'] = page
        r = requests.get(BASE + '/push', params=p, headers={'Authorization': 'Bearer ' + tok}, timeout=30)
        r.raise_for_status(); j = r.json()
        for d in j.get('documents', []):
            yield d
        page = j.get('nextPageToken')
        if not page: break

def val(f, k, d=''):
    v = f.get(k, {})
    return v.get('stringValue', v.get('integerValue', v.get('booleanValue', d)))

def message(lang, serie, jour):
    m = MSG.get(lang, MSG['fr'])
    if serie >= 2:
        t, b = m['serie'][jour % len(m['serie'])]
        return t.format(n=serie), b
    return m['base'][jour % len(m['base'])]

def main():
    aujourd_hui = (datetime.datetime.utcnow() + datetime.timedelta(hours=1)).date()
    hier = (aujourd_hui - datetime.timedelta(days=1)).isoformat()
    jour = aujourd_hui.toordinal()
    tok = jeton(); envoyes = ignores = supprimes = erreurs = 0
    for d in abonnes(tok):
        f = d.get('fields', {})
        if val(f, 'last') == aujourd_hui.isoformat():
            ignores += 1; continue
        serie = int(val(f, 'serie', 0) or 0) if val(f, 'last') == hier else 0
        t, b = message(val(f, 'lang', 'fr'), serie, jour)
        try:
            webpush(subscription_info=json.loads(val(f, 'sub')), data=json.dumps({'t': t, 'b': b, 'u': './#accueil', 'tag': 'rappel'}),
                    vapid_private_key=os.environ['VAPID_PRIVATE'], vapid_claims={'sub': CONTACT}, ttl=6 * 3600, timeout=20)
            envoyes += 1
        except WebPushException as e:
            code = e.response.status_code if e.response is not None else 0
            if code in (404, 410):
                requests.delete('https://firestore.googleapis.com/v1/' + d['name'], headers={'Authorization': 'Bearer ' + tok}, timeout=30)
                supprimes += 1
            else:
                erreurs += 1
        except Exception:
            erreurs += 1
    print('Rappels envoyés : %d · déjà actifs aujourd\'hui : %d · abonnements expirés retirés : %d · erreurs : %d' % (envoyes, ignores, supprimes, erreurs))

if __name__ == '__main__':
    main()
