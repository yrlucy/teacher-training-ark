'use strict';
const D=window.ARK_DATA, $=id=>document.getElementById(id);
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const safe=v=>{try{const u=new URL(v);return ['https:','http:'].includes(u.protocol)?esc(u.href):'#'}catch{return '#'}};
const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Taipei',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
const dateParts=Object.fromEntries(parts.map(p=>[p.type,p.value]));
const today=dateParts.year+'-'+dateParts.month+'-'+dateParts.day;
const diff=date=>(Date.parse(date)-Date.parse(today))/86400000;
const names=Object.fromEntries(D.topics.map(t=>[t.id,t.name]));
let page='courses',topic='',saved;
try{saved=new Set(JSON.parse(localStorage.getItem('ark-saved')||'[]'))}catch{saved=new Set()}
let month=new Date(today+'T00:00:00Z');month.setUTCDate(1);
function state(c){
  if(c.closed||(c.end&&c.end<today)||(c.start&&!c.end&&c.start<today)||(c.deadline&&c.deadline<today))return ['past','已截止／結束'];
  if(c.deadline)return diff(c.deadline)<=3?['soon','3天內截止']:['upcoming','截止日未到'];
  return ['unknown','報名待確認'];
}
const active=c=>state(c)[0]!=='past';
const txt=v=>esc(v||'待確認');
function link(url,label){return url&&safe(url)!=='#'?'<a href="'+safe(url)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+'</a>':''}
function dateText(value){return value?esc(value.replace(/-/g,'/')):'待確認'}
function card(c){
  const [s,sl]=state(c),isSaved=saved.has(c.id);
  const tags=[c.audience,c.city,c.format,c.hours?c.hours+' 小時':'',c.code?'代碼 '+c.code:''].filter(v=>v&&v!=='待確認');
  return '<article class="course" data-state="'+s+'"><div class="card-top"><div class="badges">'+c.topics.map(t=>'<span class="tag">'+esc(names[t]||t)+'</span>').join('')+'<span class="state '+s+'">'+sl+'</span></div><button class="star" data-save="'+esc(c.id)+'" aria-pressed="'+isSaved+'" aria-label="'+(isSaved?'取消收藏':'收藏')+'">'+(isSaved?'★':'☆')+'</button></div>'
    +'<h3>'+esc(c.title)+'</h3><div class="org">'+(c.organizer?esc(c.organizer):'承辦單位待確認')+'</div>'
    +'<div class="facts"><div class="fact"><span>研習日期</span><strong>'+dateText(c.start)+(c.end&&c.end!==c.start?' ～ '+dateText(c.end):'')+'</strong></div><div class="fact"><span>報名截止</span><strong>'+dateText(c.deadline)+'</strong></div></div>'
    +(tags.length?'<div class="extra">'+[...new Set(tags)].map(t=>'<span>'+esc(t)+'</span>').join('')+'</div>':'')
    +'<div class="source-note">'+esc(c.confidence||'待查核')+' · '+c.sources.length+' 個公告來源'+(c.published?' · 公告 '+esc(c.published):'')+'</div>'
    +'<div class="card-actions"><button class="primary" data-detail="'+esc(c.id)+'">研習詳情</button>'+link(c.sources[0]?.url,'原始公告')+(s!=='past'?link(c.registration,'報名頁'):'')+'</div></article>';
}
function statusMatch(c,s){
  if(s==='all')return true;
  if(s==='active'||!s)return active(c);
  if(s==='upcoming')return ['upcoming','soon'].includes(state(c)[0]);
  return state(c)[0]===s;
}
function filtered(){
  const q=$('search').value.trim().toLowerCase(),a=$('audience').value,city=$('city').value,s=$('status').value;
  return D.courses.filter(c=>(page!=='saved'||saved.has(c.id))&&(!topic||c.topics.includes(topic))&&(!q||[c.title,c.organizer,c.code,c.note,...c.topics.map(t=>names[t])].join(' ').toLowerCase().includes(q))&&(!a||c.audience===a||(a==='高中'&&['中小學','各級'].includes(c.audience)))&&(!city||c.city===city)&&statusMatch(c,s))
  .sort((a,b)=>{
    const rank=Number(!active(a))-Number(!active(b));if(rank)return rank;
    const k=$('sort').value;
    if(k==='new')return (b.first_seen||'').localeCompare(a.first_seen||'');
    const f=k==='deadline'?'deadline':'start';
    if(!active(a)&&!active(b))return (b[f]||'').localeCompare(a[f]||'');
    return (a[f]||'9999').localeCompare(b[f]||'9999');
  });
}
const info={
 courses:['研習情報總覽','掌握最新研習、報名期限與教師專業發展機會。'],
 saved:['我的收藏','保留感興趣的研習，方便安排進修時間。'],
 archive:['歷史研習','查詢已截止或已結束的過往研習公告。'],
 calendar:['研習行事曆','檢視研習日期及報名截止日期。'],
 sources:['搜尋監控','查看每一次資料更新的結果及搜尋來源。']
};
function render(){
  const list=filtered(),s=$('status').value;
  $('heading').textContent=info[page][0];$('intro-copy').textContent=info[page][1];
  $('list-title').textContent=page==='saved'?'已收藏研習':page==='archive'?'歷史研習':names[topic]||'全部研習';
  $('count').textContent=list.length+' 筆符合條件'+(s==='active'?' · 已隱藏截止及結束研習':'');
  $('cards').innerHTML=list.map(card).join('')||'<div class="empty"><strong>目前沒有符合條件的研習</strong><p>可調整搜尋條件，或等待下一次資料更新。</p><button class="subtle" data-action="reset">清除篩選</button></div>';
  document.querySelectorAll('[data-page]').forEach(b=>b.classList.toggle('active',b.dataset.page===page&&!b.hasAttribute('data-shortcut')));
  document.querySelectorAll('[data-topic]').forEach(b=>b.classList.toggle('active',page==='courses'&&b.dataset.topic===topic));
  $('course-view').hidden=!['courses','saved','archive'].includes(page);$('calendar-view').hidden=page!=='calendar';$('source-view').hidden=page!=='sources';
  $('metrics').hidden=page!=='courses';
  $('ark-visual').hidden=page!=='courses';$('intro').classList.toggle('compact',page!=='courses');
  if(page==='calendar')cal();metrics();
}
function metrics(){
  const cs=D.courses.filter(active);
  const arr=[['今日新增',cs.filter(c=>c.first_seen===today).length,'＋'],['截止日未到',cs.filter(c=>['upcoming','soon'].includes(state(c)[0])).length,'✓'],['3天內截止',cs.filter(c=>state(c)[0]==='soon').length,'◷'],['報名待確認',cs.filter(c=>state(c)[0]==='unknown').length,'?']];
  $('metrics').innerHTML=arr.map(([t,n,icon])=>'<div class="metric"><span class="metric-icon" aria-hidden="true">'+icon+'</span><div><small>'+t+'</small><b>'+n+'</b></div></div>').join('');
}
function cal(){
  const data=D.courses.filter(c=>$('calendar-history').checked||active(c)),y=month.getUTCFullYear(),m=month.getUTCMonth(),first=month.getUTCDay(),days=new Date(Date.UTC(y,m+1,0)).getUTCDate();
  $('month').textContent=y+'年 '+(m+1)+'月';
  let html=['日','一','二','三','四','五','六'].map(x=>'<div class="day head">'+x+'</div>').join('');
  for(let i=0;i<first;i++)html+='<div class="day"></div>';
  for(let d=1;d<=days;d++){
    const date=y+'-'+String(m+1).padStart(2,'0')+'-'+String(d).padStart(2,'0');
    html+='<div class="day">'+d+data.filter(c=>c.start===date||c.deadline===date).map(c=>'<button data-detail="'+esc(c.id)+'" class="'+(c.start!==date?'deadline':'')+'">'+(c.start===date?'研習：':'截止：')+esc(c.title)+'</button>').join('')+'</div>';
  }
  for(let i=(first+days)%7;i>0&&i<7;i++)html+='<div class="day"></div>';
  $('calendar').innerHTML='<div class="calgrid">'+html+'</div>';
  $('unknown-dates').innerHTML=data.filter(c=>!c.start).map(card).join('')||'<div class="empty">無待確認日期的研習</div>';
}
function detail(id){
  const c=D.courses.find(x=>x.id===id);if(!c)return;
  $('detail-content').innerHTML='<div class="badges">'+c.topics.map(t=>'<span class="tag">'+esc(names[t]||t)+'</span>').join('')+'<span class="state '+state(c)[0]+'">'+state(c)[1]+'</span></div><h2>'+esc(c.title)+'</h2><p>'+esc(c.note||'詳細內容請以原始公告為準。')+'</p><div class="meta">'+[['研習日期',c.start+(c.end&&c.end!==c.start?' ～ '+c.end:'')],['報名截止',c.deadline],['承辦單位',c.organizer],['教育階段',c.audience],['地區',c.city],['時數',c.hours],['公告日期',c.published],['首次發現',c.first_seen]].map(([k,v])=>'<div><span>'+k+'</span>'+txt(v)+'</div>').join('')+'</div><h3>原始來源</h3><ul>'+c.sources.map(s=>'<li>'+link(s.url,s.name)+'</li>').join('')+'</ul>'+(active(c)?link(c.registration,'前往報名頁'):'')+'<p class="muted">自動擷取內容可能不完整，請核對原文；未確認欄位不代表沒有資料。</p>';
  $('detail').showModal();
}
$('topics').innerHTML=[{id:'',name:'全部主題'},...D.topics].map(t=>'<button data-topic="'+esc(t.id)+'">'+esc(t.name)+'<span>'+D.courses.filter(c=>active(c)&&(!t.id||c.topics.includes(t.id))).length+'</span></button>').join('');
$('city').innerHTML+=[...new Set(D.courses.map(c=>c.city).filter(Boolean))].sort().map(c=>'<option>'+esc(c)+'</option>').join('');
$('notice').textContent=D.status.last_run?'最後嘗試更新：'+D.status.last_run+'｜'+D.status.note:'尚未啟用 GitHub 自動更新。已載入初始資料，不代表目前全部研習。';
const update=D.status.last_run?'最後更新嘗試：'+D.status.last_run:'尚未進行自動更新';
$('side-status').textContent=update;
$('side-update').innerHTML='<strong>'+esc(update)+'</strong> · 每日 08:00、17:00 <button data-page="sources" data-shortcut>更新紀錄</button>';
$('sources').innerHTML=D.sources.map(s=>{const log=D.status.sources?.find(x=>x.name===s.name);return '<article class="source"><strong>'+link(s.url,s.name)+'</strong><p>'+esc(log?log.status+'｜'+(log.note||''):s.mode==='manual'?'尚未建立自動查詢介面':'等待首次掃描')+'</p><p class="muted">'+esc(s.note||'公開公告連結掃描')+'</p></article>'}).join('')+(D.status.sources||[]).filter(s=>!D.sources.some(x=>x.name===s.name)).map(s=>'<article class="source"><strong>'+esc(s.name)+'</strong><p>'+esc(s.status+'｜'+(s.note||''))+'</p></article>').join('');
$('keyword-list').innerHTML=D.topics.map(t=>'<article class="source"><strong>'+esc(t.name)+'</strong><p>'+esc(t.keywords.join('、'))+'</p></article>').join('');
function reset(){for(const k of ['search','audience','city'])$(k).value='';$('status').value=page==='archive'?'past':'active';$('sort').value='date';topic=''}
function navigate(p){if(!info[p])return;page=p;reset();render()}
document.addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return;
  if(b.hasAttribute('data-page'))navigate(b.dataset.page);
  if(b.hasAttribute('data-topic')){page='courses';reset();topic=b.dataset.topic;render()}
  if(b.dataset.save){const id=b.dataset.save;saved.has(id)?saved.delete(id):saved.add(id);try{localStorage.setItem('ark-saved',JSON.stringify([...saved]))}catch{}render()}
  if(b.dataset.detail)detail(b.dataset.detail);
  if(b.dataset.action==='reset'){reset();render()}
});
for(const id of ['search','audience','city','status','sort'])$(id).addEventListener(id==='search'?'input':'change',()=>{
  if(id==='status'&&page==='archive'&&$('status').value!=='past')page='courses';
  render();
});
$('clear').onclick=()=>{reset();render()};
$('reload').onclick=()=>location.reload();
$('close').onclick=()=>$('detail').close();
$('prev').onclick=()=>{month.setUTCMonth(month.getUTCMonth()-1);cal()};
$('next').onclick=()=>{month.setUTCMonth(month.getUTCMonth()+1);cal()};
$('calendar-history').onchange=cal;
$('export').onclick=()=>{
  const clean=v=>{v=String(v??'');if(/^[=+\-@\t\r]/.test(v))v="'"+v;return '"'+v.replace(/"/g,'""')+'"'};
  const rows=[['研習名稱','主題','研習日期','報名截止','報名狀態','教育階段','地點','來源'],...filtered().map(c=>[c.title,c.topics.map(t=>names[t]).join('、'),c.start,c.deadline,state(c)[1],c.audience,c.city,c.sources[0]?.url])];
  const u=URL.createObjectURL(new Blob(['\ufeff'+rows.map(r=>r.map(clean).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=u;a.download='教師研習方舟情報.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);
};
render();
