// Genera docs/GUIDA_UTENTE.md dalle guide contenute in prototipo/index.html
// Uso: node tools/genera_guida.js
const fs=require('fs'),path=require('path');
const h=fs.readFileSync(path.join(__dirname,'..','prototipo','index.html'),'utf8');
const a=h.indexOf('const ST3='),b=h.indexOf('const HELPV=');
const RUOLI={admin:'Amministratore',ufficio:'Amministrazione',supervisor:'Supervisor',tecnico:'Tecnico / installatore',esterno:'Azienda esterna'};
const G=new Function(h.slice(a,b)+';return GUIDE')();
let md='# Guida utente – CRM operativo caldaie\n\nQuesta guida è la stessa che trovi nel programma, nella sezione **Guida** (e con il pulsante **?** in alto in ogni pagina). Lì ogni guida ha anche il pulsante "Mostrami nel programma", che accompagna passo passo sulle schermate.\n\n';
for(const [k,n] of Object.entries(RUOLI)){const gs=G.filter(g=>g.r.includes(k));md+=`## ${n}\n\n${gs.map(g=>`- [${g.t}](#${g.id})`).join('\n')}\n\n`}
md+='---\n\n';
for(const g of G){md+=`<a id="${g.id}"></a>\n### ${g.t}\n\n*${g.d}* · circa ${g.min} min · per: ${g.r.map(r=>RUOLI[r]).join(', ')}\n\n`;g.p.forEach((s,i)=>{md+=`${i+1}. **${s.t}** – ${s.d}${s.x&&s.x.r?` _(solo ${s.x.r.map(r=>RUOLI[r]).join(', ')})_`:''}\n`});md+='\n'}
fs.writeFileSync(path.join(__dirname,'..','docs','GUIDA_UTENTE.md'),md);console.log('docs/GUIDA_UTENTE.md:',G.length,'guide');
