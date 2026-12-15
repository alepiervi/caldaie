"""Verifica dei permessi per ruolo. Esegui:  cd backend && python tests/test_permessi.py  (usa un database finto in memoria)."""
import os,sys
os.environ['USE_MOCK_DB']='1';os.environ['COOKIE_SECURE']='0';os.environ['UPLOAD_DIR']=os.path.join(os.path.dirname(__file__),'_upl')
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from fastapi.testclient import TestClient
import server
A=TestClient(server.app)
assert A.get('/api/auth/state').json()['setup_needed']
r=A.post('/api/auth/setup',json={'nome':'Boss','email':'boss@x.it','password':'password1'});assert r.status_code==200,r.text
me=A.get('/api/auth/me').json();print('me',me['ruolo'],me['owner'])
P=lambda c,path,d:c.put('/api/db/doc/'+path,json={'data':d})
P(A,'tecnici/t1',{'id':'t1','nome':'Luca','colore':'#2563eb','costoOra':25})
P(A,'tecnici/t2',{'id':'t2','nome':'Paolo','colore':'#059669'})
P(A,'clienti/c1',{'id':'c1','nome':'Mario'});P(A,'clienti/c2',{'id':'c2','nome':'Gina'})
P(A,'pratiche/p1',{'id':'p1','clienteId':'c1','tecnico':'t1','eco':{'ricavo':700}})
P(A,'pratiche/p2',{'id':'p2','clienteId':'c2','tecnico':'t2','eco':{'ricavo':500}})
P(A,'chat/c1',{'cid':'c1','tec':['t1']});P(A,'chat/c2',{'cid':'c2','tec':['t2']})
P(A,'msg/m1',{'id':'m1','cid':'c1','t':'ciao','tipo':'testo'});P(A,'msg/m2',{'id':'m2','cid':'c2','t':'riservato','tipo':'testo'})
P(A,'utenti/u_t',{'id':'u_t','nome':'Luca','email':'luca@x.it','ruolo':'tecnico','tecnico':'t1','attivo':True})
P(A,'utenti/u_e',{'id':'u_e','nome':'Resp','email':'resp@watt.it','ruolo':'esterno','azienda':'Watt','attivo':True})
P(A,'utenti/u_s',{'id':'u_s','nome':'Sup','email':'sup@x.it','ruolo':'supervisor','attivo':True})
def invite(uid,pw):
    path=A.post('/api/auth/invite/'+uid).json()['path'];tok=path.split('=')[1]
    c=TestClient(server.app);r=c.post('/api/auth/accept',json={'token':tok,'password':pw});assert r.status_code==200,r.text;return c
T=invite('u_t','tecnico12');E=invite('u_e','esterno12');Sv=invite('u_s','superv12')
ids=lambda c,col:sorted(d['id'] for d in c.get('/api/db/list/'+col).json()['docs'])
print('tec pratiche',ids(T,'pratiche'),'eco' in T.get('/api/db/list/pratiche').json()['docs'][0]['data'])
print('tec msg',ids(T,'msg'),'chat',ids(T,'chat'))
print('sup pratiche',ids(Sv,'pratiche'),'eco visibile?', 'eco' in Sv.get('/api/db/doc/pratiche/p1').json()['data'], 'tec costo?','costoOra' in Sv.get('/api/db/doc/tecnici/t1').json()['data'])
print('tec write p2 ->',P(T,'pratiche/p2',{'id':'p2','clienteId':'c2','tecnico':'t1'}).status_code)
d=T.get('/api/db/doc/pratiche/p1').json()['data'];d['done']=['prima'];print('tec write p1 ->',P(T,'pratiche/p1',d).status_code,'eco kept',A.get('/api/db/doc/pratiche/p1').json()['data'].get('eco'))
print('tec write utenti ->',P(T,'utenti/u_t',{'id':'u_t','ruolo':'admin'}).status_code)
print('tec msg in c2 ->',P(T,'msg/m3',{'id':'m3','cid':'c2','t':'x','tipo':'testo'}).status_code,'in c1 ->',P(T,'msg/m4',{'id':'m4','cid':'c1','a':'u_t','t':'ok','tipo':'testo'}).status_code)
# esterno
print('est clienti',ids(E,'clienti'))
print('est crea cliente',P(E,'clienti/c9',{'id':'c9','nome':'Franco','azienda':'Altro'}).status_code, A.get('/api/db/doc/clienti/c9').json()['data'].get('azienda'))
print('est clienti',ids(E,'clienti'))
print('est sopr',P(E,'sopralluoghi/s9',{'id':'s9','clienteId':'c9','compenso':700}).status_code)
print('est pratica',P(E,'pratiche/p9',{'id':'p9','clienteId':'c9','tecnico':'t1','data':'2026-12-20'}).status_code,A.get('/api/db/doc/pratiche/p9').json()['data']['tecnico'])
print('est pratiche',ids(E,'pratiche'),'est su c1',P(E,'pratiche/px',{'id':'px','clienteId':'c1'}).status_code)
print('est msg testo',P(E,'msg/mx',{'id':'mx','cid':'c9','tipo':'testo'}).status_code,'sys',P(E,'msg/my',{'id':'my','cid':'c9','tipo':'sys','t':'x'}).status_code)
print('est list msg',ids(E,'msg'),'utenti',ids(E,'utenti'))
# changes feed
s0=T.get('/api/db/list/pratiche').json()['seq']
P(A,'pratiche/p2',{'id':'p2','clienteId':'c2','tecnico':'t1'})
ch=T.get(f'/api/db/changes?since={s0}&cols=pratiche').json();print('tec changes',[(c['id'],c['deleted']) for c in ch['changes']])
P(A,'pratiche/p2',{'id':'p2','clienteId':'c2','tecnico':'t2'})
ch=T.get(f"/api/db/changes?since={ch['seq']}&cols=pratiche").json();print('tec changes 2',[(c['id'],c['deleted']) for c in ch['changes']])
# upload
r=T.post('/api/assets',files={'file':('a.jpg',b'\xff\xd8abc','image/jpeg')});print('upload',r.status_code);aid=r.json()['id'];print('blob',T.get('/api/blob/'+aid).status_code,TestClient(server.app).get('/api/blob/'+aid).status_code)
# config
P(A,'config/azienda',{'rs':'We','listino':{'AGN':{'cond_metano':600}},'ddtNext':1})
print('sup cfg',sorted(Sv.get('/api/db/doc/config/azienda').json()['data']))
P(Sv,'config/azienda',{'rs':'HACK','ddtNext':5});print('cfg after sup',A.get('/api/db/doc/config/azienda').json()['data'])
# inactive
d=A.get('/api/db/doc/utenti/u_t').json()['data'];d['attivo']=False;P(A,'utenti/u_t',d);print('inactive',T.get('/api/auth/me').status_code)
print('login wrong',TestClient(server.app).post('/api/auth/login',json={'email':'boss@x.it','password':'no'}).status_code,'ok',TestClient(server.app).post('/api/auth/login',json={'email':'BOSS@x.it','password':'password1'}).status_code)
# --- blocco 2: catalogo, preventivi, fatture
P(A,'catalogo/k1',{'id':'k1','cat':'materiale','modello':'Kit fumi','costo':45,'prezzo':90,'giacenza':3})
P(A,'preventivi/pv1',{'id':'pv1','num':'P1/2026','righe':[]});P(A,'fatture/f1',{'id':'f1','num':'1'})
print('sup preventivi',ids(Sv,'preventivi'),'fatture',ids(Sv,'fatture'),'sup cat costo?','costo' in Sv.get('/api/db/doc/catalogo/k1').json()['data'])
print('sup scrive fattura',P(Sv,'fatture/f2',{'id':'f2'}).status_code)
# --- codice cliente e cifratura
import asyncio
P(A,'clienti/c20',{'id':'c20','nome':'Anna','cf':'VRDNNA80A41H501X','tel':'3331112222','email':'anna@x.it','codice':'FALSO'})
d=A.get('/api/db/doc/clienti/c20').json()['data'];print('codice',d['codice'],'cf in chiaro per chi legge',d['cf']=='VRDNNA80A41H501X')
raw=asyncio.get_event_loop().run_until_complete(server.db.docs.find_one({'col':'clienti','id':'c20'}))['data']
print('nel database cifrato',raw['cf'].startswith('enc1:') and raw['tel'].startswith('enc1:') and 'anna@x.it' not in str(raw))
d['codice']='CL-99999';d['nome']='Anna V';P(A,'clienti/c20',d);print('codice immutabile',A.get('/api/db/doc/clienti/c20').json()['data']['codice'])
print('lista decifrata',[x['data'].get('tel') for x in A.get('/api/db/list/clienti').json()['docs'] if x['id']=='c20'])
