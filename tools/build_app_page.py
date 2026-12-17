"""design/prototype.html → android/app/src/main/assets/www/index.html
웹 프로토타입을 앱 화면으로 바꾼다: 글꼴 로컬화, 네이티브 브리지(광고·진동·뒤로 가기),
테스트 도구는 디버그 빌드에서만.  사용: python3 tools/build_app_page.py
"""
import pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
s = (root / 'design/prototype.html').read_text()

def R(a, b, count=1):
    global s
    assert s.count(a) == count, f'not found once: {a[:70]!r}'
    s = s.replace(a, b)

s = s[s.index('<style>'):]
R('<style>\n', '''<style>
@font-face{font-family:"Gowun Batang";src:url(fonts/GowunBatang-Bold.woff2) format("woff2");font-weight:400 700;font-display:swap}
@font-face{font-family:"Gowun Dodum";src:url(fonts/GowunDodum-Regular.woff2) format("woff2");font-display:swap}
@font-face{font-family:"Nanum Pen Script";src:url(fonts/NanumPenScript-Regular.woff2) format("woff2");font-display:swap}
''')
R('-webkit-tap-highlight-color:transparent}', '-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;overscroll-behavior:none}\ntextarea{-webkit-user-select:text;user-select:text}')
R('/* ---------- data ---------- */', '''/* ---------- native bridge ---------- */
const NATIVE = window.Native || null;
const IS_DEBUG = !NATIVE || (NATIVE.isDebug && NATIVE.isDebug());
function haptic(ms){ try{ if(NATIVE) NATIVE.vibrate(ms); else if(navigator.vibrate) navigator.vibrate(ms); }catch(e){} }

/* ---------- data ---------- */''')
# 테스트 도구: 디버그 빌드에서만
a = s.index('    <details class="test"'); b = s.index('</details>', a) + len('</details>')
s = s[:a] + '    ${IS_DEBUG?`' + s[a:b] + '`:\'\'}' + s[b:]
R('테스트 도구 (프로토타입 전용)', '테스트 도구 (디버그 빌드 전용)')
R("  root.querySelectorAll('.modepick button')", "  if(IS_DEBUG){\n  root.querySelectorAll('.modepick button')")
R("$('#tReset').textContent='한 번 더 누르면 모두 지워져요'; } };", "$('#tReset').textContent='한 번 더 누르면 모두 지워져요'; } };\n  }")
R("let testMode=null; try{", "let testMode=null; if(IS_DEBUG) try{")
# 상태를 네이티브에도 복사 (iOS: 위젯·알림·기록 백업. Android에는 아직 없음)
R("function save(){ try{ localStorage.setItem(KEY, JSON.stringify(S)); }catch(e){} }",
  "function save(){ const j=JSON.stringify(S); try{ localStorage.setItem(KEY, j); }catch(e){} try{ if(NATIVE&&NATIVE.saveState) NATIVE.saveState(j); }catch(e){} }")
R("if(navigator.vibrate) try{navigator.vibrate(12);}catch(e){}", "haptic(12);")
R("  S.papers.splice(idx,1); S.cranes.push(key);", "  haptic(30);\n  S.papers.splice(idx,1); S.cranes.push(key);")
# 광고: 미리보기의 runAd()를 네이티브 보상형 광고로 바꾼다 (purpose: paper | streak)
R("function haptic(ms){ try{ if(navigator.vibrate) navigator.vibrate(ms); }catch(e){} }\n", "")
a = s.index('/* ---------- ad ---------- */'); b = s.index('/* ---------- ad end ---------- */')
s = s[:a] + """/* ---------- ad ---------- */
let adBusy=false, adPending=null;
function adButtons(on,text){ ['#adBtn','#saveBtn'].forEach(id=>{ const b=$(id); if(b){ b.disabled=!on; if(text&&!on) b.textContent=text; } }); }
window.onAdResult=function(ok){
  const pend=adPending; adBusy=false; adPending=null;
  const purpose=pend?pend.purpose:'paper';
  track(ok==='reward'?'reward_done':ok==='unavailable'?'reward_notready':'reward_skip', purpose);
  if(ok==='reward' && pend) pend.onReward();
  else { renderHome();
    if(ok==='unavailable') toast('광고를 불러오지 못했어요. 잠시 후 다시 눌러주세요');
    else if(ok==='closed') toast(purpose==='streak'?'광고를 끝까지 보면 연속 기록을 이어갈 수 있어요':'광고를 끝까지 보면 색종이를 받을 수 있어요'); }
};
function runAd(purpose,onReward){
  if(adBusy) return;
  track('reward_click',purpose);
  if(NATIVE){ adBusy=true; adPending={purpose,onReward}; adButtons(false,'광고를 불러오는 중이에요'); NATIVE.showRewardedAd(); return; }
  const a=document.createElement('div'); a.className='ad'; a.innerHTML=`<b>광고 영역</b><span>미리보기라 실제 광고 대신 3초 기다려요</span><span id="adc">3</span>`;
  document.body.appendChild(a); let c=3;
  const iv=setInterval(()=>{ c--; const el=$('#adc'); if(el) el.textContent=c; if(c<=0){ clearInterval(iv); a.remove(); track('reward_done',purpose); onReward(); } },1000);
}
""" + s[b:]
# 익명 사용 기록: 미리보기의 빈 track()을 실제로 보내는 것으로 바꾼다 (worker/ 서버, api.ohsangplay.com/crane)
R("function track(e,mode,k){}", r'''const STATS_URL='https://api.ohsangplay.com/crane/api/events';
let STQ=[]; try{ STQ=JSON.parse(localStorage.getItem('cranejar.q'))||[]; }catch(e){ STQ=[]; }
function appInfo(){ try{ return JSON.parse(NATIVE&&NATIVE.appInfo?NATIVE.appInfo():'{}')||{}; }catch(e){ return {}; } }
function stSave(){ try{ localStorage.setItem('cranejar.q', JSON.stringify(STQ)); }catch(e){} }
function track(e,mode,k){
  if(!NATIVE||!NATIVE.appInfo) return;
  STQ.push({e, mode: mode||'', k: k==null?'':String(k)}); if(STQ.length>300) STQ=STQ.slice(-300); stSave();
  if(STQ.length>=30) stFlush();
}
function stDid(){ if(!S.did){ const a=new Uint8Array(12); crypto.getRandomValues(a); S.did=Array.from(a,b=>b.toString(16).padStart(2,'0')).join(''); save(); } return S.did; }
let stBusy=false;
function stFlush(){
  if(stBusy||!STQ.length) return;
  const info=appInfo(), batch=STQ.slice(0,60);
  const body=JSON.stringify({did: stDid(), plat: info.plat||'web', ver: info.ver||'?', ev: batch});
  if(IS_DEBUG){ try{ console.log('[stats]', body); }catch(e){} STQ.splice(0,batch.length); stSave(); return; }
  stBusy=true;
  fetch(STATS_URL,{method:'POST', mode:'no-cors', keepalive:true, headers:{'Content-Type':'text/plain'}, body})
    .then(()=>{ STQ.splice(0,batch.length); stSave(); }).catch(()=>{}).finally(()=>{ stBusy=false; });
}
// 하루 한 번: 추적 허용(iOS)·알림(iOS)·위젯 개수·다크 모드
function stStatus(){
  const t=today(); let d=''; try{ d=localStorage.getItem('cranejar.st')||''; }catch(e){}
  if(d===t) return; try{ localStorage.setItem('cranejar.st',t); }catch(e){}
  const i=appInfo();
  if(i.att) track('st_att','',i.att);
  if(i.notif) track('st_notif','',i.notif);
  if(i.widgets!=null) track('st_widget','',i.widgets>=3?'3+':String(i.widgets));
  track('st_theme','',matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
}''')

R('/* ---------- boot ---------- */', '''/* ---------- usage stats: launch ---------- */
(function(){
  if(!S.since){ const ts=[S.wishStart].concat(S.archive.map(a=>a.start)).filter(Boolean); S.since=ts.length?Math.min.apply(null,ts):Date.now(); save(); }
  track('open', bucket((Date.now()-S.since)/864e5,[[1,'d0'],[2,'d1'],[7,'d2-6'],[28,'w1-3'],[1e9,'m1+']]), S.wish?'home':'onboard');
  track('stock','',bucket(S.papers.length,[[0,'0'],[5,'1-5'],[10,'6-10'],[20,'11-20'],[1e9,'21+']]));
  document.addEventListener('visibilitychange',()=>{ if(document.hidden){ track('session','',String(Math.min(10,sessionFolds))); sessionFolds=0; stStatus(); stFlush(); } });
  setTimeout(stFlush,5000); setInterval(stFlush,30000);
})();

/* ---------- boot ---------- */''')
R('/* ---------- boot ---------- */', '''/* ---------- back button (called by the app) ---------- */
window.onBackPressed=function(){
  const c=document.querySelector('.cele'); if(c){ const ok=c.querySelector('#celeOk'); if(ok) ok.click(); else c.remove(); return true; }
  const m=document.querySelector('.modal'); if(m){ m.remove(); return true; }
  if($('#fold')){ closeFold(); return true; }
  return false;
};

/* ---------- boot ---------- */''')
R('<div id="root"></div>', '</head>\n<body>\n<div id="root"></div>')
s = '''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover">
<title>천 마리 학</title>
''' + s + '\n</body>\n</html>\n'
assert 'fonts.googleapis' not in s
(root / 'android/app/src/main/assets/www/index.html').write_text(s)
print('ok', len(s))
