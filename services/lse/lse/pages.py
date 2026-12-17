"""Pages HTML minimales (sans framework ni dépendance). Tout contenu dynamique passe par textContent."""

_STYLE = """<style>
body{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;background:#1d1420;color:#f3e8ef}
a{color:#ff8fb8}h1,h2{font-weight:600}fieldset{border:1px solid #5a3b55;border-radius:8px;margin:1rem 0}
label{display:inline-block;min-width:180px;margin:.25rem 0}input,select,textarea{background:#2a1d2e;color:#f3e8ef;
border:1px solid #5a3b55;border-radius:6px;padding:.3rem}button{background:#d9487f;color:#fff;border:0;border-radius:6px;
padding:.5rem 1rem;cursor:pointer;margin:.2rem}pre{white-space:pre-wrap;background:#2a1d2e;padding:1rem;border-radius:8px}
.card{border:1px solid #5a3b55;border-radius:8px;padding:1rem;margin:1rem 0}.muted{color:#b9a3b4;font-size:.9em}
table{border-collapse:collapse}td,th{border:1px solid #5a3b55;padding:.3rem .5rem;font-size:.9em}
</style>"""

_TOKEN_JS = """<script>
function hdr(){const t=sessionStorage.getItem('lse_admin')||'';return t?{'X-LSE-Admin':t,'Content-Type':'application/json'}:{'Content-Type':'application/json'}}
function setTok(){sessionStorage.setItem('lse_admin',document.getElementById('tok').value)}
async function api(m,u,b){const r=await fetch(u,{method:m,headers:hdr(),body:b?JSON.stringify(b):undefined});
 const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.detail?JSON.stringify(j.detail):r.status);return j}
function el(t,txt,cls){const e=document.createElement(t);if(txt!==undefined)e.textContent=txt;if(cls)e.className=cls;return e}
</script>
<p class="muted">Jeton admin (si LSE_ADMIN_TOKEN est défini) : <input id="tok" type="password" size="20"><button onclick="setTok()">OK</button></p>"""

INDEX_HTML = f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>Love Song Engine</title>{_STYLE}
<h1>Love Song Engine — Music Intelligence Studio</h1>
<p class="muted">Prototype. Les scores sont descriptifs et provisoires : aucun ne prédit un succès ni la réécoute.</p>
<ul><li><a href="/creator">Song Creator</a> : brief, structure, paroles candidates, évaluation, export manuel</li>
<li><a href="/lab">Replay-50 Lab</a> : expériences d'écoute à l'aveugle et réécoutes volontaires</li>
<li><a href="/docs">API</a> (statistiques lexicales, similarité, exports)</li></ul></html>"""

CREATOR_HTML = f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>Song Creator</title>{_STYLE}{_TOKEN_JS}
<h1>Song Creator</h1><p><a href="/">← accueil</a></p>
<form id="f"><fieldset><legend>Thème prêt à l'emploi</legend>
<label>Thème <select name="theme_id" id="theme"><option value="">(libre)</option></select></label>
<p class="muted" id="themedesc"></p></fieldset><fieldset><legend>Brief</legend>
<label>Langue <select name="language"><option>fr</option><option>en</option></select></label>
<label>Langue secondaire <input name="secondary_language" size="4"></label><br>
<label>Thème <input name="theme" value="déclaration"></label><label>Émotion <input name="emotion" value="tendresse"></label><br>
<label>Public <input name="audience" value="grand public"></label><label>Genre <input name="genre" value="pop"></label>
<label>Sous-genre <input name="subgenre"></label><br>
<label>Tempo (BPM) <input name="tempo" type="number" value="100"></label><label>Tonalité <input name="key" value="C major"></label>
<label>Mesure <input name="time_signature" value="4/4" size="4"></label><br>
<label>Énergie <input name="energy" type="range" min="0" max="1" step="0.1" value="0.6"></label>
<label>Dansabilité <input name="danceability" type="range" min="0" max="1" step="0.1" value="0.5"></label><br>
<label>Type de voix <input name="vocal_type" value="voix solo"></label><label>Durée (s) <input name="length_s" type="number" value="200"></label><br>
<label>Structure <select name="structure"><option>pop</option><option>ballad</option><option>konpa</option><option>rap</option><option>gospel</option></select></label><br>
<label>Densité de rimes <input name="rhyme_density" type="range" min="0" max="1" step="0.1" value="0.7"></label>
<label>Répétition <input name="repetition_level" type="range" min="0" max="1" step="0.1" value="0.5"></label>
<label>Créativité <input name="creativity_level" type="range" min="0" max="1" step="0.1" value="0.5"></label><br>
<label>Hook (facultatif) <input name="hook" size="40"></label><br>
<label>Tags (séparés par des virgules) <input name="tags" size="70"></label><br>
<label>Description / histoire <textarea name="story" rows="4" cols="70"></textarea></label><br>
<label>Nombre de candidats <input name="n" type="number" value="5" min="1" max="10"></label>
<label>Graine <input name="seed" type="number" value="1"></label>
</fieldset><button type="submit">Générer</button></form>
<div id="out"></div>
<script>
const NUM=['tempo','length_s'],FLT=['energy','danceability','rhyme_density','repetition_level','creativity_level'];
let THEMES=[];const F=document.getElementById('f'),TS=document.getElementById('theme');
async function loadThemes(){{THEMES=await (await fetch('/api/themes?language='+F.language.value)).json();const cur=TS.value;
 TS.querySelectorAll('option[value]:not([value=""])').forEach(o=>o.remove());
 for(const t of THEMES){{const o=el('option',t.label);o.value=t.id;TS.append(o)}}TS.value=cur;if(cur)applyTheme()}}
function applyTheme(){{const t=THEMES.find(x=>x.id===TS.value);document.getElementById('themedesc').textContent=t?t.description:'';if(!t)return;
 for(const[k,v]of Object.entries(t.brief)){{if(F[k])F[k].value=v}}F.tags.value=t.tags.join(', ');F.story.value=t.description}}
TS.onchange=applyTheme;F.language.onchange=loadThemes;loadThemes();
document.getElementById('f').onsubmit=async e=>{{e.preventDefault();const fd=new FormData(e.target),b={{}};
 for(const[k,v]of fd.entries()){{if(k==='n'||k==='seed')continue;b[k]=k==='tags'?v.split(',').map(x=>x.trim()).filter(x=>x):NUM.includes(k)?parseInt(v):FLT.includes(k)?parseFloat(v):v}}
 if(!b.secondary_language)b.secondary_language=null;const out=document.getElementById('out');out.textContent='…';
 try{{const r=await api('POST','/api/generate',{{brief:b,n:parseInt(fd.get('n')),seed:parseInt(fd.get('seed'))}});out.textContent='';
  out.append(el('p','Lot '+r.batch_id+' — moteur '+r.backend+' — front de Pareto : '+r.pareto_front.join(', '),'muted'));
  for(const w of r.blueprint.warnings)out.append(el('p','⚠ '+w));
  for(const c of r.candidates){{const d=el('div',undefined,'card');d.append(el('h3',c.candidate_id+' — J provisoire '+c.scores.provisional_J));
   const s=c.scores;d.append(el('p','prosodie '+s.prosody+' · rimes tenues '+s.rhyme_adherence+' · diversité des rimes '+s.rhyme_diversity+
    ' (HHI '+s.hhi_families+') · diversité lexicale '+s.lexical_diversity+' · originalité '+s.originality+' ('+s.similarity.verdict+')'+
    (s.cliche_pairs.length?' · clichés : '+s.cliche_pairs.map(p=>p.join('/')).join(', '):''),'muted'));
   const ta=el('textarea');ta.rows=14;ta.cols=80;ta.value=c.lyrics;d.append(ta);
   const sv=el('button','Enregistrer ma version');sv.onclick=async()=>{{await api('POST',`/api/generations/${{r.batch_id}}/${{c.candidate_id}}/edit`,{{lyrics:ta.value}});sv.textContent='Enregistré ✓'}};
   const ex=el('button','Export pour générateur (Markdown)');ex.onclick=async()=>{{const t=await fetch(`/api/generations/${{r.batch_id}}/${{c.candidate_id}}/export`,{{headers:hdr()}});
    const pre=el('pre',await t.text());d.append(pre)}};d.append(sv,ex);
   for(const x of c.refusals)d.append(el('p','⚠ '+x));out.append(d)}}
 }}catch(err){{out.textContent='Erreur : '+err.message}}}};
</script></html>"""

LAB_HTML = f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>Replay-50 Lab</title>{_STYLE}{_TOKEN_JS}
<h1>Replay-50 Lab</h1><p><a href="/">← accueil</a></p>
<p class="muted">Importez vos versions audio (droits attestés), ouvrez l'expérience, créez un lien par participant.
Les participants ne voient jamais le nom des versions.</p>
<div class="card"><button onclick="tpl()">Créer « Experiment 001 — Global Romantic Pop »</button>
<button onclick="list()">Rafraîchir</button><div id="exps"></div></div>
<div class="card" id="detail"></div>
<script>
async function tpl(){{const r=await api('POST','/api/experiments/template/001');
 for(const v of r.variants_to_add){{await api('POST',`/api/experiments/${{r.id}}/variants`,{{label:v.label,name:v.name,rights_status:'own_work',rights_note:'à compléter : origine et droits de cette version'}})}}list()}}
async function list(){{const x=document.getElementById('exps');x.textContent='';
 for(const e of await api('GET','/api/experiments')){{const b=el('button','#'+e.id+' '+e.name+' ['+e.status+']');b.onclick=()=>show(e.id);x.append(el('br'),b)}}}}
async function show(id){{const d=document.getElementById('detail');d.textContent='';d.append(el('h2','Expérience '+id));
 for(const L of 'ABCDE'){{const row=el('p','Version '+L+' : ');const f=el('input');f.type='file';f.accept='audio/*';
  const b=el('button','Importer');b.onclick=async()=>{{const file=f.files[0];if(!file)return;const h=hdr();h['Content-Type']=file.type||'application/octet-stream';
   const r=await fetch(`/api/experiments/${{id}}/variants/${{L}}/audio`,{{method:'PUT',headers:h,body:file}});b.textContent=r.ok?'Importé ✓':'Erreur '+r.status}};row.append(f,b);d.append(row)}}
 const o=el('button','Ouvrir l\\'expérience');o.onclick=async()=>{{try{{await api('POST',`/api/experiments/${{id}}/open`);o.textContent='Ouverte ✓'}}catch(e){{o.textContent=e.message}}}};
 const ps=el('input');ps.placeholder='pseudonyme';const pb=el('button','Créer un lien participant');const pl=el('p');
 pb.onclick=async()=>{{try{{const r=await api('POST',`/api/experiments/${{id}}/participants`,{{pseudonym:ps.value}});pl.textContent=location.origin+r.link}}catch(e){{pl.textContent=e.message}}}};
 const rs=el('button','Résultats');const pre=el('pre');rs.onclick=async()=>{{pre.textContent=JSON.stringify(await api('GET',`/api/experiments/${{id}}/results`),null,2)}};
 d.append(o,el('br'),ps,pb,pl,rs,pre)}}
list();
</script></html>"""

PARTICIPANT_HTML = f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>Écoute</title>{_STYLE}
<h1 id="t">Étude d'écoute</h1><div id="c"></div>
<script>
const base=location.pathname;
function el(t,txt,cls){{const e=document.createElement(t);if(txt!==undefined)e.textContent=txt;if(cls)e.className=cls;return e}}
async function post(u,b){{const r=await fetch(base+u,{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(b||{{}})}});return r.json()}}
const Q=[['preference_rating','J\\'aime ce morceau'],['emotional_rating','Il me touche'],['groove_rating','Le groove me fait bouger'],
 ['danceability_rating','On peut danser dessus'],['intelligibility_rating','Je comprends les paroles'],['originality_rating','Il me paraît original'],
 ['replay_intent','J\\'ai envie de le réécouter']];
async function render(){{const s=await (await fetch(base+'/state')).json();const c=document.getElementById('c');c.textContent='';
 document.getElementById('t').textContent=s.experiment;
 if(s.consent_status==='withdrawn'){{c.append(el('p','Participation retirée, données supprimées. Merci.'));return}}
 if(s.consent_status!=='accepted'){{c.append(el('p',s.consent_text));const y=el('button','J\\'accepte');y.onclick=async()=>{{await post('/consent',{{accepted:true}});render()}};
  const n=el('button','Je refuse');n.onclick=async()=>{{await post('/consent',{{accepted:false}});c.textContent='Merci, aucune donnée ne sera enregistrée.'}};c.append(y,n);return}}
 c.append(el('p',s.exposure_done?`Vous pouvez réécouter librement ces morceaux pendant ${{s.window_days}} jours, seulement si vous en avez envie.`
  :'Écoutez chaque morceau en entier une fois, puis répondez (1 = pas du tout, 7 = tout à fait).','muted'));
 for(let i=1;i<=s.tracks;i++){{const d=el('div',undefined,'card');d.append(el('h3','Morceau '+i));const a=el('audio');a.controls=true;a.preload='none';a.src=base+'/audio/'+i;
  let started=false;a.onplay=()=>{{started=true}};a.onended=()=>{{post('/play',{{slot:i,completed:true}});started=false}};
  a.onpause=()=>{{if(started&&!a.ended&&a.currentTime<a.duration*0.9){{post('/play',{{slot:i,skipped:true,position_s:a.currentTime}});started=false}}}};d.append(a);
  if(!s.exposure_done&&!s.rated_first.includes(i)){{const f=el('form');for(const[k,l]of Q){{const r=el('label',l+' ');const x=el('input');x.type='number';x.min=1;x.max=7;x.name=k;x.required=true;r.append(x);f.append(r,el('br'))}}
   const h=el('label','Ce dont je me souviens du refrain ');const hx=el('input');hx.name='hook_recall';hx.size=40;h.append(hx);f.append(h,el('br'));
   const b=el('button','Envoyer');f.append(b);f.onsubmit=async e=>{{e.preventDefault();const v={{slot:i,phase:'first'}};for(const[k]of Q)v[k]=parseInt(f[k].value);v.hook_recall=hx.value;await post('/rating',v);render()}};d.append(f)}}
  c.append(d)}}
 const w=el('button','Retirer ma participation (supprime mes données)');w.onclick=async()=>{{if(confirm('Supprimer vos données ?')){{await post('/withdraw');render()}}}};c.append(w)}}
render();
</script></html>"""
