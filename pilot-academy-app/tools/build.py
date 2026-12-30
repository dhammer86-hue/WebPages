"""Build the hosted Pilot Academy files from the page Claude made in the artifact.

    python3 -I pilot-academy-app/tools/build.py pilot-academy-app/source/alex-pilot-academy.html

Save each new version of the artifact page over that source file first.

Run from the repository root. It writes:
  pilot-img/pN.jpg                    the museum pictures, moved out of the page
  pilot-academy-app/app.js, app.css   the app, loaded by both pages below
  pilot-academy-app/index.html        the small page pasted into Google Apps Script
  alex-math6-pilot-academy.html       the github.io link students open

Students can use the github.io link without signing in (progress stays on
the device). The Sign in button takes them to the Apps Script app, which
saves progress to their school account and merges in what was on the device.
"""
import base64, json, re, sys

SITE = 'https://dhammer86-hue.github.io/WebPages'
APP_URL = ('https://script.google.com/a/macros/cga.school/s/'
           'AKfycbzROeWNEUF1itw7WKoDnJCxLHgxmWeXtpHHNekOFsmCJodi0R2g9zjNbFZ6HDextM-Bkw/exec')
HOME_URL = SITE + '/alex-math6-pilot-academy.html'
FONTS = ('https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600'
         '&family=Nunito:wght@600;700;800&display=swap')

t = open(sys.argv[1], encoding='utf-8').read()


def sub(old, new):
    global t
    assert t.count(old) == 1, 'The page changed here, so the build needs updating: ' + old[:70]
    t = t.replace(old, new)


# Museum pictures become files on the site, which keeps the app small.
lines = t.split('\n')
fi = next(i for i, l in enumerate(lines) if l.startswith('const FLEET='))
fleet = json.loads(lines[fi][len('const FLEET='):].rstrip(';'))
for key, p in fleet.items():
    m = re.match(r'data:image/jpeg;base64,(.+)$', p.get('img') or '')
    if m:
        open(f'pilot-img/{key}.jpg', 'wb').write(base64.b64decode(m.group(1)))
        p['img'] = f'{SITE}/pilot-img/{key}.jpg'
lines[fi] = 'const FLEET=' + json.dumps(fleet, ensure_ascii=False, separators=(',', ':')) + ';'

# Optional extra practice for some lessons, kept in source/extra-practice.json.
import os
extra = json.load(open(os.path.join(os.path.dirname(sys.argv[1]), 'extra-practice.json'), encoding='utf-8'))
li = next(i for i, l in enumerate(lines) if l.startswith('const LESSONS='))
lessons = json.loads(lines[li][len('const LESSONS='):].rstrip(';'))
for l in lessons:
    if l['id'] in extra:
        l['extra'] = [dict(q, id=f"{l['id']}-x{n + 1}", work=q.get('work')) for n, q in enumerate(extra.pop(l['id']))]
assert not extra, 'Extra practice for unknown lessons: ' + ', '.join(extra)
lines[li] = 'const LESSONS=' + json.dumps(lessons, ensure_ascii=False, separators=(',', ':')) + ';'
t = '\n'.join(lines)

# Work area: a tap with no movement still leaves a dot (or erases a spot).
sub('cv.addEventListener("pointerdown",e=>{down=true;[lx,ly]=pos(e);cv.setPointerCapture(e.pointerId);e.preventDefault();});',
    'cv.addEventListener("pointerdown",e=>{down=true;[lx,ly]=pos(e);cv.setPointerCapture(e.pointerId);e.preventDefault();'
    'ctx.globalCompositeOperation=erase?"destination-out":"source-over";ctx.fillStyle=color;'
    'ctx.beginPath();ctx.arc(lx,ly,(erase?26:3.5)/2,0,Math.PI*2);ctx.fill();});')

# "It's time for Homework 2!" once every lesson in an assignment's modules is finished.
# An exam also waits for the homework on its modules, and a final exam waits for the term's
# other exams. An item with an "opens" date is not announced before that day.
sub('function topbar(){', r"""function lessonsCovered(it){return LESSONS.filter(l=>it.mods.includes(l.mod)).every(l=>S.p[l.id]&&S.p[l.id].done);}
function itemDone(it){const r=result(it);return !!(r&&r.done);}
function isReady(it){
 if(itemDone(it)||!lessonsCovered(it))return false;
 if(it.opens&&new Date()<new Date(it.opens+"T00:00:00"))return false;
 const same=termItems(tOf(it));
 if(it.type==="exam"){if(same.some(x=>x.type==="hw"&&x.mods.some(m=>it.mods.includes(m))&&!itemDone(x)))return false;}
 if(it.type==="term"&&same.some(x=>x.type==="exam"&&!itemDone(x)))return false;
 return true;
}
function readyHTML(its){return its.length?`<div class="ready">${its.map(it=>{const [name,...rest]=it.title.split(":");return `<div class="readyrow"><span><b>It’s time for ${esc(name)}!</b> ${esc(rest.join(":").trim())}</span><button data-open="${it.id}">Start</button></div>`;}).join("")}</div>`:"";}
function topbar(){""")
sub('${JET}</div>${tabs}${body}', '${JET}</div>${readyHTML(termItems(T).filter(isReady))}${tabs}${body}')
sub('if(!r||!r.started)return{t:"Not started",c:""};', 'if(!r||!r.started)return isReady(it)?{t:"Ready! It’s time to start.",c:"prog"}:{t:"Not started",c:""};')
sub('S.p[l.id]={done:true,stars:Math.max(prev.stars||0,st)};save();',
    'const wasReady=ITEMS.filter(isReady).map(x=>x.id);S.p[l.id]={done:true,stars:Math.max(prev.stars||0,st)};save();const nowReady=ITEMS.filter(x=>isReady(x)&&!wasReady.includes(x.id));')
sub('Lesson complete!</h2>', 'Lesson complete!</h2>${readyHTML(nowReady)}')
sub('if(nx)$("#pnxt").onclick=()=>learn(nx.id);', 'document.querySelectorAll("[data-open]").forEach(b=>b.onclick=()=>openItem(b.dataset.open));if(nx)$("#pnxt").onclick=()=>learn(nx.id);')

# Extra practice: a second, optional question set for a lesson. It earns miles but leaves
# the lesson's stars and the "It's time for..." messages alone.
sub('<button class="ghost" data-prac="${l.id}">Guided practice</button>',
    '<button class="ghost" data-prac="${l.id}">Guided practice</button>${l.extra&&!xpDone(l.id)?`<button class="ghost" data-xprac="${l.id}">Extra practice</button>`:""}')
sub('<div class="row"><button data-learn="${l.id}">',
    '${l.extra&&S.xp&&S.xp[l.id]?`<div class="meta">Extra practice done: ${S.xp[l.id].best} of ${l.extra.length} first try</div>`:""}<div class="row"><button data-learn="${l.id}">')
sub('document.querySelectorAll("[data-prac]").forEach(b=>b.onclick=()=>startPractice(b.dataset.prac));',
    'document.querySelectorAll("[data-prac]").forEach(b=>b.onclick=()=>startPractice(b.dataset.prac));document.querySelectorAll("[data-xprac]").forEach(b=>b.onclick=()=>startPractice(b.dataset.xprac,true));')
sub('<button id="startp">Start guided practice</button>',
    '<button id="startp">Start guided practice</button>${l.extra&&!xpDone(l.id)?`<button class="ghost" id="startx">Extra practice</button>`:""}')
sub('$("#startp").onclick=()=>startPractice(lid);', '$("#startp").onclick=()=>startPractice(lid);if($("#startx"))$("#startx").onclick=()=>startPractice(lid,true);')
sub('function startPractice(lid){', 'function startPractice(lid,extra){extra=!!(extra&&lessonById(lid).extra);')
sub('qs:l.qs.map(q=>Object.assign({},q))', 'extra,qs:(extra?l.extra:l.qs).map(q=>Object.assign({},q))')
sub('n0:l.qs.length', 'n0:(extra?l.extra:l.qs).length')
sub('<b>${esc(l.title)}</b><div id="pchips">', '<b>${esc(l.title)}${PR.extra?" | Extra practice":""}</b><div id="pchips">')
sub('S.p[l.id]={done:true,stars:Math.max(prev.stars||0,st)};',
    'if(PR.extra){S.xp=S.xp||{};const px=S.xp[l.id]||{};S.xp[l.id]={done:true,best:Math.max(px.best||0,PR.first)};}else S.p[l.id]={done:true,stars:Math.max(prev.stars||0,st)};')
sub('>Lesson complete!</h2>', '>${PR.extra?"Extra practice complete!":"Lesson complete!"}</h2>')
sub('$("#pagain").onclick=()=>startPractice(l.id);', '$("#pagain").onclick=(x=>()=>startPractice(l.id,x))(PR.extra);')

# Lesson order: each lesson, then its extra practice if it has one. After extra practice the
# main button goes to the next unfinished step; after guided practice, to the next unfinished
# lesson (this lesson's extra practice is offered beside it). The lessons page opens scrolled
# to the first unfinished step, marked "Up next".
sub('function home(){\n V={view:"home"};', r"""function xpDone(lid){return !!(S.xp&&S.xp[lid]&&S.xp[lid].done);}
function lessonDone(lid){return !!(S.p[lid]&&S.p[lid].done);}
function orderedLessons(t){return TERM_MODS[t].flatMap(m=>LESSONS.filter(l=>l.mod===m));}
function termOfLesson(l){return +Object.keys(TERM_MODS).find(t=>TERM_MODS[t].includes(l.mod));}
function lessonSteps(t){const out=[];orderedLessons(t).forEach(l=>{out.push({l,extra:false,done:lessonDone(l.id)});if(l.extra)out.push({l,extra:true,done:xpDone(l.id)});});return out;}
function nextAfter(l,extra){
 if(extra){const st=lessonSteps(termOfLesson(l)),i=st.findIndex(s=>s.l.id===l.id&&s.extra);return st.slice(i+1).find(s=>!s.done)||null;}
 const ls=orderedLessons(termOfLesson(l)),i=ls.findIndex(x=>x.id===l.id),n=ls.slice(i+1).find(x=>!lessonDone(x.id));return n?{l:n,extra:false}:null;
}
function goStep(s){if(s.extra)startPractice(s.l.id,true);else learn(s.l.id);}
function scrollToNext(){
 const s=lessonSteps(curT()).find(x=>!x.done);if(!s)return;
 const b=document.querySelector(`[data-learn="${s.l.id}"]`),c=b&&b.closest(".card");if(!c)return;
 c.classList.add("upnext");setTimeout(()=>c.scrollIntoView({block:"center"}),40);
}
function home(){
 const cameFrom=V.view;V={view:"home"};""")
sub(' bindFacts();\n save();\n}', ' bindFacts();\n if(TAB==="learn"&&cameFrom!=="home")scrollToNext();\n save();\n}')
sub('let S=blankState(),V={view:"home"}', 'let S=blankState(),V={view:"start"}')
sub('${nx?`<button id="pnxt">Next lesson: ${esc(nx.title)}</button>`:""}',
    '${nxs?`<button id="pnxt">${nxs.extra?"Next: Extra practice for "+esc(nxs.l.title):"Next lesson: "+esc(nxs.l.title)}</button>`:""}${!PR.extra&&l.extra&&!xpDone(l.id)?`<button class="ghost" id="pxtra">Extra practice</button>`:""}')
sub('if(nx)$("#pnxt").onclick=()=>learn(nx.id);', 'if(nxs)$("#pnxt").onclick=()=>goStep(nxs);if($("#pxtra"))$("#pxtra").onclick=()=>startPractice(l.id,true);')
sub('const TL=termLessons(TERM_MODS[1].includes(l.mod)?1:2),idx=TL.findIndex(x=>x.id===l.id),nx=TL[idx+1];',
    'const nxs=nextAfter(l,PR.extra);')

# Graded activities: no clock or suggested times on screen (they caused anxiety).
# Time is still recorded quietly and stays in the copied report for the teacher.
sub('<div class="timer" id="timer">${fmtTime(a.secs)}</div>', '')
sub('Suggested time: ${it.min} minutes${isHW?" | Points:', '${isHW?"Points:')
sub('" | Each question is worth 4 points. Show your work for partial credit."}', '"Each question is worth 4 points. Show your work for partial credit."}')
sub('<div class="meta">About ${it.min} minutes | ${esc(it.when)}</div>', '<div class="meta">${esc(it.when)}</div>')
sub('<div class="warn">About ${it.min} minutes. ${esc(rules)}', '<div class="warn">${esc(rules)}')
sub('<div class="tip">Time: about ${Math.max(1,Math.round(a.secs/60))} minutes (suggested ${it.min})</div>', '')

# Teacher resets are dated so an older copy on another device cannot bring the work back.
sub('delete S.a[b.dataset.r];save();', 'delete S.a[b.dataset.r];S.resetAt=Date.now();save();')
sub('S.p={};S.miles=0;S.drag=0;streak=0;save();', 'S.p={};S.xp={};S.miles=0;S.drag=0;streak=0;S.resetAt=Date.now();save();')

# Sign in or sign out button in the top bar.
sub('<div class="userchip"><span id="savestat"></span></div>',
    '<div class="userchip"><span id="savestat"></span>${acctButton()}</div>')

# Saving: the device always; the school account too when signed in.
sub('''function setStatus(t){const e=$("#savestat");if(e)e.textContent=t;}
function save(){
 S.updated=Date.now();
 try{localStorage.setItem(LS_KEY,JSON.stringify(S));setStatus("Saved in this browser");}catch(e){setStatus("Could not save in this browser");}
}''', '''const APP_URL=%s,HOME_URL=%s;
let CLOUD=false,WHO="",cloudT=null,cloudBusy=false,cloudAgain=false;
const localKey=()=>WHO?LS_KEY+":"+WHO:LS_KEY;
function setStatus(t){const e=$("#savestat");if(e)e.textContent=(WHO?WHO+" | ":"")+t;}
function acctButton(){
 if(CLOUD)return `<a class="acct ghost" href="${HOME_URL}#signout" target="_top" onclick="signOut()">Sign out</a>`;
 return `<a class="acct" href="${APP_URL}" onclick="return signIn()">Sign in to save to your account</a>`;
}
function signIn(){
 let u=APP_URL;
 try{localStorage.setItem("pilot:account","1");const s=localStorage.getItem(LS_KEY);if(s&&s.length<500000)u+="#import="+encodeURIComponent(btoa(unescape(encodeURIComponent(s))));}catch(e){}
 location.href=u;return false;
}
function signOut(){if(cloudT){clearTimeout(cloudT);pushCloud();}try{localStorage.removeItem(localKey());}catch(e){}return true;}
function save(){
 S.updated=Date.now();
 try{localStorage.setItem(localKey(),JSON.stringify(S));}catch(e){}
 if(CLOUD){setStatus("Saving...");clearTimeout(cloudT);cloudT=setTimeout(pushCloud,1500);}
 else setStatus("Saved on this device");
}
function pushCloud(){
 cloudT=null;
 if(cloudBusy){cloudAgain=true;return;}
 cloudBusy=true;
 google.script.run
  .withSuccessHandler(()=>{cloudBusy=false;setStatus("Saved to your account");if(cloudAgain){cloudAgain=false;pushCloud();}})
  .withFailureHandler(()=>{cloudBusy=false;cloudAgain=false;setStatus("Not saved yet. Check your internet connection.");clearTimeout(cloudT);cloudT=setTimeout(pushCloud,10000);})
  .saveProgress(JSON.stringify(S));
}''' % (json.dumps(APP_URL), json.dumps(HOME_URL)))
sub('function loadLocal(){try{const x=JSON.parse(localStorage.getItem(LS_KEY)||"null");',
    'function loadLocal(){try{const x=JSON.parse(localStorage.getItem(localKey())||"null");')

# Start: combine every copy of the progress so signing in never loses work.
sub('''window.addEventListener("beforeunload",()=>{try{localStorage.setItem(LS_KEY,JSON.stringify(S));}catch(e){}});

/* ===== start ===== */
const saved=loadLocal();if(saved)S=saved;
home();''', '''window.addEventListener("beforeunload",()=>{try{localStorage.setItem(localKey(),JSON.stringify(S));}catch(e){}if(CLOUD&&cloudT){clearTimeout(cloudT);pushCloud();}});

/* ===== start ===== */
function progressScore(a){if(!a)return -1;const n=o=>Object.keys(o||{}).length;return (a.submitted?1e9:0)+Object.keys(a.ok||{}).filter(k=>a.ok[k]).length*1e5+n(a.ans)*100+n(a.tries)+(a.secs||0)/1e7;}
function mergeProgress(list){
 list=list.filter(x=>x&&x.a);if(!list.length)return null;
 const reset=Math.max(0,...list.map(s=>s.resetAt||0));
 list=list.filter(s=>(s.updated||0)>=reset);
 list.sort((a,b)=>(b.updated||0)-(a.updated||0));
 const m=JSON.parse(JSON.stringify(list[0]));m.a={};m.p={};m.seen={};m.xp={};
 list.forEach(s=>{
  Object.keys(s.a||{}).forEach(id=>{if(progressScore(s.a[id])>progressScore(m.a[id]))m.a[id]=s.a[id];});
  Object.keys(s.p||{}).forEach(id=>{const c=m.p[id],n=s.p[id];m.p[id]=c?{done:!!(c.done||n.done),stars:Math.max(c.stars||0,n.stars||0)}:n;});
  Object.assign(m.seen,s.seen||{});
  Object.keys(s.xp||{}).forEach(id=>{const c=m.xp[id],n=s.xp[id];m.xp[id]=c?{done:true,best:Math.max(c.best||0,n.best||0)}:n;});
 });
 m.miles=Math.max(...list.map(s=>s.miles||0));m.drag=Math.max(...list.map(s=>s.drag||0));
 m.p=m.p||{};return m;
}
function boot(){
 CLOUD=!!(window.google&&google.script&&google.script.run);
 if(!CLOUD&&window.PILOT_SHELL&&(boot.waits=(boot.waits||0)+1)<30){setTimeout(boot,100);return;}
 if(!CLOUD){const saved=loadLocal();if(saved)S=saved;home();return;}
 app.innerHTML=topbar()+`<div class="card signin"><h2>Loading your progress...</h2></div>`;
 const fail=()=>{app.innerHTML=topbar()+`<div class="card signin"><h2>Could not load your progress</h2><p>Make sure you are signed in with your school Google account and connected to the internet, then try again.</p><div class="row" style="justify-content:center"><button id="retry">Try again</button></div></div>`;$("#retry").onclick=boot;};
 google.script.url.getLocation(loc=>{
  let carried=null;const m=/(?:^|&)import=([^&]+)/.exec(loc.hash||"");
  if(m){try{carried=JSON.parse(decodeURIComponent(escape(atob(decodeURIComponent(m[1])))));}catch(e){}try{google.script.history.replace(null,{},"");}catch(e){}}
  google.script.run.withSuccessHandler(res=>{
   WHO=res.email||"";let cloud=null;try{cloud=res.data?JSON.parse(res.data):null;}catch(e){}
   const merged=mergeProgress([cloud,loadLocal(),carried]);
   if(merged)S=merged;
   home();
  }).withFailureHandler(fail).getProgress();
 });
}
boot();''')

# Light and dark mode: a button in the top bar. Without a choice the page follows the device.
sub('function topbar(){', r"""const THEME_KEY="pilot:theme";
function curTheme(){const s=document.documentElement.dataset.theme;if(s==="light"||s==="dark")return s;return window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";}
function applyTheme(){let s=null;try{s=localStorage.getItem(THEME_KEY);}catch(e){}if(s==="light"||s==="dark")document.documentElement.dataset.theme=s;else delete document.documentElement.dataset.theme;}
function themeButton(){const d=curTheme()==="dark";return `<button class="themebtn" type="button" onclick="toggleTheme()" aria-label="Switch to ${d?"light":"dark"} mode" title="Switch to ${d?"light":"dark"} mode">${d?"☀️ Light mode":"🌙 Dark mode"}</button>`;}
function toggleTheme(){const next=curTheme()==="dark"?"light":"dark";try{localStorage.setItem(THEME_KEY,next);}catch(e){}document.documentElement.dataset.theme=next;document.querySelectorAll(".themebtn").forEach(b=>b.outerHTML=themeButton());}
applyTheme();
function topbar(){""")
sub('<div class="userchip"><span id="savestat"></span>${acctButton()}</div>',
    '<div class="userchip"><span id="savestat"></span>${themeButton()}${acctButton()}</div>')

# Teacher view: the teacher's school account sees every student's answers, question by question.
# Code.gs only sends every row to accounts listed in TEACHERS there.
sub('let CLOUD=false,WHO="",', 'let CLOUD=false,TEACHER=false,WHO="",')
sub('WHO=res.email||"";', 'WHO=res.email||"";TEACHER=!!res.teacher;')
sub('if(CLOUD)return `<a class="acct ghost" href="${HOME_URL}#signout"',
    'if(CLOUD)return (TEACHER?`<a class="acct" href="#" onclick="teacherView();return false">Teacher view</a>`:"")+`<a class="acct ghost" href="${HOME_URL}#signout"')
sub('function qOrder(id){return QS[id];}', r"""function qOrder(id){return QS[id];}

/* ===== teacher view ===== */
let TV={rows:[],term:0};
const TV_BLANK=()=>({ans:{},tries:{},first:{},ok:{},flag:{},work:{},secs:0,started:0,subAt:0,submitted:false});
function tvA(st,id){return st&&st.a&&st.a[id]?Object.assign(TV_BLANK(),st.a[id]):null;}
function tvDate(ms){if(!ms)return "-";const d=new Date(ms);return d.toLocaleDateString([],{month:"short",day:"numeric"})+", "+d.toLocaleTimeString([],{hour:"numeric",minute:"2-digit"});}
function tvMins(s){return s?Math.max(1,Math.round(s/60))+" min":"-";}
function tvHas(a,q){const v=a.ans[q.id];return v!==undefined&&String(v).trim()!=="";}
function tvResult(it,a){
 if(!a)return null;const qs=scorable(it.id),total=qs.length*PPQ;
 const earned=qs.reduce((s,q)=>s+qPts(it,q,a),0);
 const started=Object.keys(a.ans).length>0||Object.keys(a.tries).length>0||!!a.started;
 const done=it.type==="hw"?qs.every(q=>a.ok[q.id]):!!a.submitted;
 return{earned,total,pct:total?earned/total*100:0,started,done,n:qs.length,
  correct:qs.filter(q=>a.ok[q.id]).length,answered:qs.filter(q=>tvHas(a,q)).length,first:qs.filter(q=>a.first[q.id]===true).length};
}
function tvName(r){return r.email.split("@")[0];}
function tvShell(inner){
 app.innerHTML=topbar()+`<div class="card tv" style="margin-top:12px"><div class="row tvnav"><button class="ghost" id="tvhome">Back to hangar</button><button class="ghost" id="tvreload">Refresh</button><button class="ghost" id="tvprint">Print</button></div>${inner}</div>`;
 $("#tvhome").onclick=home;$("#tvreload").onclick=teacherView;$("#tvprint").onclick=()=>window.print();
}
function teacherView(){
 if(!CLOUD||!TEACHER)return;
 closeModal();V={view:"teacher"};
 tvShell(`<h2>Teacher view</h2><p>Loading every student’s progress...</p>`);
 google.script.run.withSuccessHandler(rows=>{
  TV.rows=(rows||[]).map(r=>{let st=null;try{st=JSON.parse(r.data);}catch(e){}return{email:r.email,saved:r.saved,S:st};}).filter(r=>r.S&&r.S.a)
   .sort((x,y)=>x.email.localeCompare(y.email));
  if(!TV.term)TV.term=curT();
  if(TV.open)tvDetail(TV.open.e,TV.open.id);else tvClass();
 }).withFailureHandler(e=>{tvShell(`<h2>Teacher view</h2><div class="warn">Could not load student progress: ${esc(e&&e.message||String(e))}</div>`);}).getAllProgress();
}
function tvCell(it,r){
 if(!r||!r.started)return `<span class="tvnone">Not started</span>`;
 if(r.done)return `<b>${r.pct.toFixed(0)}%</b><div class="tvsub">${it.type==="hw"?"Complete":"Submitted"}</div>`;
 return `<b>In progress</b><div class="tvsub">${it.type==="hw"?r.correct+" of "+r.n+" correct":r.answered+" of "+r.n+" answered"}</div>`;
}
function tvClass(){
 TV.open=null;const its=termItems(TV.term),les=its.length?[]:termLessons(TV.term);
 const head=its.map(it=>`<th>${esc(it.title.split(":")[0])}</th>`).join("")+les.map(l=>`<th>${esc(l.title)}</th>`).join("");
 const lesCell=(S,l)=>{const p=S.p&&S.p[l.id],x=S.xp&&S.xp[l.id];return `<td>${p&&p.done?`<b>${p.stars} of 3 stars</b>`:`<span class="tvnone">Not done</span>`}${x&&x.done?`<div class="tvsub">Extra: ${x.best} of ${l.extra?l.extra.length:x.best} first try</div>`:""}</td>`;};
 const body=TV.rows.map((row,ri)=>`<tr><th scope="row">${esc(tvName(row))}<div class="tvsub">Last saved ${esc(row.saved||"-")}</div></th>${its.map(it=>{const a=tvA(row.S,it.id),r=tvResult(it,a);return `<td>${r&&r.started?`<button class="tvbtn" data-e="${ri}" data-i="${it.id}">${tvCell(it,r)}</button>`:tvCell(it,r)}</td>`;}).join("")}${les.map(l=>lesCell(row.S,l)).join("")}</tr>`).join("");
 tvShell(`<h2>Teacher view</h2><p class="tip">${its.length?"Choose a score to see that student’s answer to every question.":"This term has practice only. Stars show how guided practice went."}</p>
 <div class="row">${Object.keys(TERM_MODS).map(Number).map(t=>`<button class="${TV.term===t?"":"ghost"}" data-term="${t}">${termName(t)}</button>`).join("")}</div>
 ${TV.rows.length?`<div class="tvwrap"><table class="tvtable tvclass"><thead><tr><th>Student</th>${head}</tr></thead><tbody>${body}</tbody></table></div>`:`<p>No student progress has been saved yet.</p>`}`);
 document.querySelectorAll("[data-term]").forEach(b=>b.onclick=()=>{TV.term=+b.dataset.term;tvClass();});
 document.querySelectorAll(".tvbtn[data-e]").forEach(b=>b.onclick=()=>tvDetail(+b.dataset.e,b.dataset.i));
}
function tvDetail(ri,id){
 const row=TV.rows[ri];if(!row)return tvClass();
 TV.open={e:ri,id};const it=itemById(id),a=tvA(row.S,id)||TV_BLANK(),r=tvResult(it,a),isHW=it.type==="hw",pending=!isHW&&!a.submitted;
 const kw=r.done&&KW[it.id]?KW[it.id][bandOf(r)/5]:null;
 const missed=[];
 const rows=qOrder(id).map((q,i)=>{
  const has=tvHas(a,q),ok=!!a.ok[q.id];
  if(q.t==="text")return `<tr><td>${i+1}</td><td class="tvq">${esc(q.q)}</td><td>${has?esc(a.ans[q.id]):`<span class="tvnone">No answer</span>`}</td><td>-</td><td><span class="tvb tvman">You score this</span></td><td>-</td><td>-</td></tr>`;
  let badge;if(pending)badge=has?`<span class="tvb tvman">Not submitted yet</span>`:`<span class="tvb tvnone">No answer yet</span>`;else if(ok)badge=`<span class="tvb tvok">Correct</span>`;else if(has||(a.tries[q.id]||0)>0)badge=`<span class="tvb tvno">Not correct</span>`;else badge=`<span class="tvb tvnone">No answer</span>`;
  if(!ok&&!pending)missed.push(i+1);
  const notes=[];
  if(isHW){const t=a.tries[q.id]||0;if(t)notes.push(t+(t===1?" try":" tries"));if(a.first[q.id]===true)notes.push("First try");}
  else{if(a.flag[q.id])notes.push("Flagged");}
  if(a.work&&a.work[q.id])notes.push("Work shown");
  return `<tr class="${ok?"":"tvmiss"}"><td>${i+1}</td><td class="tvq">${esc(q.q)}${q.fig?`<div class="tvfig">${q.fig}</div>`:""}</td><td><b>${has?esc(a.ans[q.id]):"-"}</b></td><td>${esc(answerText(q))}</td><td>${badge}</td><td>${pending?"-":qPts(it,q,a)+" of "+PPQ}</td><td>${notes.join("<br>")||"-"}</td></tr>`;
 }).join("");
 const studentOpts=TV.rows.map((x,i)=>`<option value="${i}"${i===ri?" selected":""}>${esc(tvName(x))}</option>`).join("");
 const itemOpts=ITEMS.map(x=>`<option value="${x.id}"${x.id===id?" selected":""}>${termName(tOf(x))}: ${esc(x.title)}</option>`).join("");
 tvShell(`<div class="row tvpick"><label>Student <select id="tvs">${studentOpts}</select></label><label>Assignment <select id="tvi">${itemOpts}</select></label><button class="ghost" id="tvall">All students</button></div>
 <h2 style="margin-top:10px">${esc(tvName(row))}: ${esc(it.title)}</h2>
 <div class="tvsum">
  <div><span>Score</span><b>${r.started&&!pending?r.pct.toFixed(0)+"%":"-"}</b><em>${pending?"Scored when submitted":r.earned+" of "+r.total+" points"}</em></div>
  <div><span>Correct</span><b>${pending?"-":r.correct+" of "+r.n}</b><em>${isHW?r.first+" on the first try":r.answered+" answered"}</em></div>
  <div><span>Status</span><b>${!r.started?"Not started":r.done?(isHW?"Complete":"Submitted"):"In progress"}</b><em>${!isHW&&a.subAt?tvDate(a.subAt):"Started "+tvDate(a.started)}</em></div>
  <div><span>Time</span><b>${tvMins(a.secs)}</b><em>${kw?"Keyword: "+esc(kw):"&nbsp;"}</em></div>
 </div>
 ${pending&&r.started?`<p class="tip">Answers are checked when the student submits. ${r.answered} of ${r.n} answered so far.</p>`:""}${r.started&&!pending?`<p class="tip">${missed.length?"Not correct: question"+(missed.length>1?"s ":" ")+missed.join(", "):"Every question correct."}</p>`:""}
 <div class="tvwrap"><table class="tvtable"><thead><tr><th>#</th><th>Question</th><th>Student answer</th><th>Correct answer</th><th>Result</th><th>Points</th><th>Notes</th></tr></thead><tbody>${rows}</tbody></table></div>`);
 $("#tvs").onchange=e=>tvDetail(+e.target.value,id);
 $("#tvi").onchange=e=>tvDetail(ri,e.target.value);
 $("#tvall").onclick=()=>{TV.term=tOf(it);tvClass();};
}""")

# Split into the shared stylesheet and script.
css = t[t.index('<style>') + 7:t.index('</style>')]
# The dark colours apply when the device asks for dark mode and no choice was made,
# or whenever the light/dark button chose dark.
DARK_Q = '@media (prefers-color-scheme:dark){:root{'
assert css.count(DARK_Q) == 1, 'The dark mode colours moved, so the build needs updating.'
dark_vars = css[css.index(DARK_Q) + len(DARK_Q):css.index('}}', css.index(DARK_Q))]
css = css.replace(DARK_Q + dark_vars + '}}',
                  '@media (prefers-color-scheme:dark){:root:not([data-theme=light]){' + dark_vars + '}}'
                  '\n:root[data-theme=dark]{' + dark_vars + '}')
css += ('\n.themebtn{background:transparent;color:var(--ink);border:3px solid var(--line);border-radius:12px;padding:4px 12px;font-size:16px;font-weight:800}'
        '\n.tvnav{margin-bottom:8px}.tvnav button,.tvpick button{font-size:16px;padding:6px 14px}'
        '\n.tvpick{align-items:flex-end;gap:14px}.tvpick label{display:flex;flex-direction:column;font-size:15px;font-weight:800;color:var(--soft)}'
        '\n.tvpick select{font:inherit;font-size:17px;font-weight:700;padding:6px 10px;border-radius:10px;border:2px solid var(--line);background:var(--panel);color:var(--ink);max-width:min(560px,90vw)}'
        '\n.tvwrap{overflow-x:auto;margin-top:12px}'
        '\n.tvtable{width:100%;border-collapse:collapse;font-size:17px}'
        '\n.tvtable th,.tvtable td{border-bottom:2px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}'
        '\n.tvtable thead th{font-size:14px;text-transform:uppercase;letter-spacing:.04em;color:var(--soft);white-space:nowrap}'
        '\n.tvtable tbody th{font-weight:800;white-space:nowrap}'
        '\n.tvtable tr.tvmiss td{background:color-mix(in srgb,var(--bad) 9%,transparent)}'
        '\n.tvclass td{min-width:120px}'
        '\n.tvq{min-width:220px;max-width:420px}.tvfig{margin-top:6px}.tvfig svg,.tvfig img{max-width:260px;height:auto}'
        '\n.tvsub{font-size:14px;font-weight:700;color:var(--soft)}'
        '\n.tvbtn{width:100%;text-align:left;background:transparent;color:var(--ink);border:2px solid var(--line);border-radius:10px;padding:6px 10px;font-size:17px}'
        '\n.tvbtn:hover{border-color:var(--accent)}'
        '\n.tvb{display:inline-block;border-radius:999px;padding:2px 10px;font-size:15px;font-weight:800;white-space:nowrap}'
        '\n.tvok{background:var(--good);color:var(--good-ink)}.tvno{background:var(--bad);color:#fff}'
        '\n.tvman{background:var(--gold);color:#3b2a00}.tvnone{color:var(--soft);font-weight:700}'
        '\n.tvsum{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-top:10px}'
        '\n.tvsum div{border:2px solid var(--line);border-radius:14px;padding:10px 14px;display:flex;flex-direction:column}'
        '\n.tvsum span{font-size:14px;font-weight:800;text-transform:uppercase;letter-spacing:.04em;color:var(--soft)}'
        '\n.tvsum b{font-size:26px;font-family:Fredoka,sans-serif;font-weight:600}.tvsum em{font-style:normal;font-size:15px;color:var(--soft);font-weight:700}'
        '\n@media print{.topbar,.tvnav,.tvpick,#modal{display:none!important}.card.tv{border:0;padding:0}.tvtable tr{break-inside:avoid}}')
css += ('\n.acct{display:inline-block;padding:6px 14px;border-radius:12px;background:var(--accent);'
        'color:var(--accent-ink);font-weight:800;font-size:16px;text-decoration:none}'
        '\n.acct.ghost{background:transparent;color:var(--ink);border:3px solid var(--line)}'
        '\n.ready{background:var(--panel);border:3px solid var(--gold);border-radius:18px;padding:12px 18px;margin-top:16px}'
        '\n.readyrow{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:21px;padding:4px 0;text-align:left}'
        '\n.card.upnext{outline:4px solid var(--gold);outline-offset:2px}'
        '\n.card.upnext::before{content:"Up next";display:inline-block;background:var(--gold);color:#3b2a00;font-weight:800;font-size:15px;border-radius:999px;padding:2px 12px;margin-bottom:8px}'
        '\n.readyrow b{color:var(--accent);font-family:Fredoka,sans-serif;font-weight:600;font-size:24px}\n')
js = t[t.index('<script>\n/* =====') + 8:t.rindex('</script>')]
open('pilot-academy-app/app.css', 'w', encoding='utf-8').write(css)
open('pilot-academy-app/app.js', 'w', encoding='utf-8').write(js)

LOADING = ('<div id="app"><p id="pilotmsg" style="text-align:center;margin-top:60px;font-size:20px;color:#4a5a75;'
           'background:#eef5fb;padding:20px;border-radius:12px">Loading Pilot Academy...</p></div>\n'
           '<div id="modal" hidden></div>')
PROBLEM = '''function pilotProblem(text) {
  var m = document.getElementById("pilotmsg");
  if (m) m.textContent = "Pilot Academy could not start. Please send this to your teacher: " + text;
}
window.addEventListener("error", function (e) { pilotProblem(e.message || "a file did not load"); });'''
APP_TAG = f'<script src="{SITE}/pilot-academy-app/app.js" onerror="pilotProblem(\'app.js did not load\')"></script>'

# The page pasted into Apps Script (signed in).
open('pilot-academy-app/index.html', 'w', encoding='utf-8').write(f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<base target="_top">
<link href="{FONTS}" rel="stylesheet">
<link rel="stylesheet" href="{SITE}/pilot-academy-app/app.css">
</head>
<body style="font-family:system-ui,sans-serif">
{LOADING}
<script>
window.PILOT_SHELL = true;
{PROBLEM}
</script>
{APP_TAG}
</body>
</html>
''')

# The github.io page (no sign-in needed). Anyone who signed in before goes straight to their account.
open('alex-math6-pilot-academy.html', 'w', encoding='utf-8').write(f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Alex’s Pilot Academy</title>
<link href="{FONTS}" rel="stylesheet">
<link rel="stylesheet" href="{SITE}/pilot-academy-app/app.css">
</head>
<body style="font-family:system-ui,sans-serif">
{LOADING}
<script>
{PROBLEM}
(function () {{
  try {{
    // Before sign-in was optional this link always went to the account, so anyone with
    // progress saved here from back then keeps going to their account.
    var old = localStorage.getItem("m6t1:alex");
    if (location.hash === "#signout") {{
      localStorage.removeItem("pilot:account");
      localStorage.removeItem("m6t1:alex");
      history.replaceState(null, "", location.pathname);
    }} else if (!localStorage.getItem("pilot:v2") && old) {{
      localStorage.setItem("pilot:account", "1");
    }}
    localStorage.setItem("pilot:v2", "1");
    if (localStorage.getItem("pilot:account") === "1") {{
      var u = {json.dumps(APP_URL)}, s = localStorage.getItem("m6t1:alex");
      if (s && s.length < 500000) u += "#import=" + encodeURIComponent(btoa(unescape(encodeURIComponent(s))));
      window.PILOT_LEAVING = true;
      location.replace(u);
    }}
  }} catch (e) {{}}
}})();
</script>
<script>if (!window.PILOT_LEAVING) document.write({json.dumps(APP_TAG).replace('</', '<\\/')});</script>
</body>
</html>
''')
print('built: pictures', sum(1 for p in fleet.values() if (p.get('img') or '').startswith('http')),
      '| app.js', len(js.encode()), 'bytes')
