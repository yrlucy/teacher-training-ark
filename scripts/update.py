"""Conservative public announcement discovery. Never treat unknown dates as open registrations."""
import json, os, re, time, hashlib, datetime as dt
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
NOW=dt.datetime.now(ZoneInfo('Asia/Taipei'))
TODAY=NOW.date().isoformat()
UA='TeacherArkTracker/1.0 (public teacher training announcements)'
SESSION=requests.Session()
SESSION.headers.update({'User-Agent':UA})
ROBOTS={}
EVENT=re.compile('研習|增能|工作坊|培訓|研討會|論壇|講座|研修|報名|課程')
DATE=re.compile(r'(?<!\d)(?:民國\s*)?(\d{2,4})\s*(?:年|[-/.])\s*(\d{1,2})\s*(?:月|[-/.])\s*(\d{1,2})(?:日)?(?!\d)')
CITIES='臺北市 新北市 基隆市 桃園市 新竹市 新竹縣 苗栗縣 臺中市 彰化縣 南投縣 雲林縣 嘉義市 嘉義縣 臺南市 高雄市 屏東縣 宜蘭縣 花蓮縣 臺東縣 澎湖縣 金門縣 連江縣'.split()
def read(name):return json.loads((ROOT/'data'/f'{name}.json').read_text(encoding='utf-8'))
def write(name,obj):
    p=ROOT/'data'/f'{name}.json';tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');tmp.replace(p)
def norm(s):return re.sub(r'\s+','',s or '').lower().replace('台','臺')
def matches(s,topics):
    n=norm(s)
    return [t['id'] for t in topics if any(norm(w) in n for w in t['keywords'])]
def valid_url(url):
    p=urlparse(url);host=(p.hostname or '').lower()
    return p.scheme in ('http','https') and (host.endswith('.edu.tw') or host.endswith('.gov.tw') or host.endswith('.inservice.edu.tw') or host=='inservice.edu.tw')
def dates(s):
    out=[]
    for match in DATE.finditer(s):
        y,m,d=map(int,match.groups());y=y+1911 if y<300 else y
        try: val=dt.date(y,m,d).isoformat()
        except ValueError:continue
        if 2020<=y<=2100 and val not in out:out.append(val)
    return out
def labelled_dates(lines,pattern):
    for line in lines:
        if re.search(pattern,line):
            ds=dates(line)
            if ds:return ds[0] if len(ds)==1 else ''
    return ''
def check_robots(url):
    if not valid_url(url):raise ValueError('非允許之教育/政府網域')
    p=urlparse(url);origin=f'{p.scheme}://{p.netloc}'
    if origin not in ROBOTS:
        rp=RobotFileParser();rp.set_url(origin+'/robots.txt')
        try:
            r=SESSION.get(origin+'/robots.txt',timeout=10,allow_redirects=False)
            if r.status_code==200:rp.parse(r.text.splitlines())
            elif r.status_code==404:rp.parse(['User-agent: *','Disallow:'])
            else:raise RuntimeError('robots.txt 未確認')
        except requests.RequestException:raise RuntimeError('robots.txt 連線失敗')
        ROBOTS[origin]=rp
    if not ROBOTS[origin].can_fetch(UA,url):raise RuntimeError('robots.txt 限制')

def get(url):
    check_robots(url)
    time.sleep(0.8)
    r=SESSION.get(url,timeout=15,allow_redirects=False,stream=True);r.raise_for_status()
    if 300<=r.status_code<400:raise RuntimeError('來源重導向需調整網址')
    if 'html' not in r.headers.get('Content-Type','').lower():raise RuntimeError('非HTML；附件須人工檢查')
    data=bytearray()
    for chunk in r.iter_content(32768):
        data.extend(chunk)
        if len(data)>2_500_000:raise RuntimeError('頁面過大')
    return BeautifulSoup(bytes(data),'html.parser')
def non_course(title):
    return bool(re.search(r"講師名單|師資名單|錄取名單|得獎名單|核銷|成果報告", title))
def page_record(title,url,source,soup,topics):
    if non_course(title):return None
    for tag in soup.select('script,style,nav,footer,header,aside'):tag.decompose()
    body=(soup.select_one('article') or soup.select_one('main') or soup.body or soup)
    lines=[s.strip() for s in body.stripped_strings if s.strip()]
    combined=' '.join(lines)[:45000]
    if not EVENT.search(title):return None
    tags=matches(title,topics) or matches(combined,topics)
    if not tags:return None
    # Only explicit labelled dates; ambiguous multiple sessions remain unassigned.
    start=labelled_dates(lines,r'研習日期|研習時間|辦理時間|活動日期|開課日期')
    deadline=labelled_dates(lines,r'報名截止|報名期限|報名至|報名時間|報名方式')
    published=labelled_dates(lines,r'公告日期|發佈日期|發布日期')
    if start and deadline and deadline>start:deadline=''
    code=re.search(r'(?:研習代碼|課程代碼|課程編號)\s*[:：]?\s*(\d{5,9})',combined)
    city=next((c for c in CITIES if c in title.replace('台','臺')),'待確認')
    audience='待確認'
    for name,pattern in [('高中','高中|高級中等'),('國中','國中|國民中學'),('國小','國小|國民小學')]:
        if re.search(pattern,title):audience=name;break
    registration=''
    for a in body.select('a[href]'):
        href=urljoin(url,a['href'])
        if re.search('報名',a.get_text(' ',strip=True)) and href.startswith('https://') and ('forms.gle/' in href or 'docs.google.com/forms/' in href or valid_url(href)):
            registration=href;break
    return {'id':hashlib.sha256(url.encode()).hexdigest()[:16],'title':title[:250],'topics':tags,'start':start,'end':'','deadline':deadline,'published':published,'first_seen':TODAY,'city':city,'format':'待確認','audience':audience,'organizer':'','code':code.group(1) if code else '', 'hours':'','confidence':'自動發現・請查核','sources':[{'name':source,'url':url}],'registration':registration,'note':'自動擷取的單一日期可能不代表所有場次；多場次、附件及未確認欄位請查看原公告。'}
def merge(records,new):
    for old in records:
        if old.get('code') and new.get('code') and old['code'] != new['code']:
            continue
        same_url=any(s['url']==new['sources'][0]['url'] for s in old['sources'])
        # Prefer exact date + same code, or exact normalized title/date. Never merge different sessions.
        same_session=bool(new.get('start') and old.get('start')==new['start'] and ((new.get('code') and new['code']==old.get('code')) or norm(new['title'])==norm(old['title'])))
        official_code=bool(new.get('official') and new.get('code') and old.get('code')==new['code'])
        if same_url or same_session or official_code:
            if new.get('official'):
                first=old.get('first_seen') or new['first_seen']
                ident=old.get('id') or new['id']
                deadline=old.get('deadline','')
                if old.get('start') != new['start']:deadline=''
                all_sources={x['url']:x for x in new['sources']+old['sources']}
                all_topics=sorted(set(old['topics']+new['topics']))
                old.update(new)
                old.update(id=ident,first_seen=first,deadline=deadline,sources=list(all_sources.values()),topics=all_topics)
                return
            if old.get('official'):
                old['topics']=sorted(set(old['topics']+new['topics']))
                if not same_url:old['sources'].extend(new['sources'])
                return
            old['topics']=sorted(set(old['topics']+new['topics']))
            if not same_url:old['sources'].extend(new['sources'])
            if old.get('confidence','').startswith('自動'):
                for key in ['start','deadline','published','registration','code']:
                    if new.get(key):old[key]=new[key]
            return
    records.append(new)
def search_api(topic):
    token=os.environ.get('BRAVE_SEARCH_API_KEY','')
    if not token:return []
    q='('+' OR '.join('"'+k+'"' for k in topic['keywords'][:5])+') (研習 OR 工作坊 OR 研討會) (site:edu.tw OR site:gov.tw)'
    response=SESSION.get('https://api.search.brave.com/res/v1/web/search',params={'q':q,'country':'TW','search_lang':'zh-hant','count':10,'freshness':'pm'},headers={'X-Subscription-Token':token,'Accept':'application/json'},timeout=20)
    response.raise_for_status()
    return [(BeautifulSoup(x.get('title',''),'html.parser').get_text(' ',strip=True),x.get('url',''),'Brave 搜尋・公開原站') for x in response.json().get('web',{}).get('results',[])]
def main():
    topics,sources,records=read('topics'),read('sources'),read('courses')
    log=[];candidates={}; seen={s['url'] for c in records for s in c['sources'] if not c.get('confidence','').startswith('自動')}
    # Do not mistake administrative notices for bookable courses.
    records=[c for c in records if c.get('code') or not non_course(c.get('title',''))]
    from search_inservice import search_public_courses
    official=[]
    try:
        official, official_logs=search_public_courses(topics, lambda title:matches(title,topics), check_robots)
        log.extend(official_logs)
        for c in official:merge(records,c)
    except Exception as e:
        log.append({'name':'全國教師在職進修資訊網','status':'查詢失敗','note':f'{type(e).__name__}: {str(e)[:160]}'})
    log.append({'name':'全國教師在職進修資訊網','status':'本次同步摘要','note':f'本次取得 {len(official)} 筆不重複官方課程；各關鍵字完整度見下方。'})
    for src in sources:
        if src['mode']=='inservice':continue
        if src['mode']=='manual':
            log.append({'name':src['name'],'status':'手動查詢','note':src.get('note','')});continue
        try:
            soup=get(src['url']);n=0
            for a in soup.select('a[href]'):
                title=a.get_text(' ',strip=True);url=urljoin(src['url'],a['href']).split('#')[0]
                if valid_url(url) and url!=src['url'] and not non_course(title) and EVENT.search(title) and matches(title,topics):
                    candidates[url]=(title,src['name']);n+=1
            log.append({'name':src['name'],'status':'列表連線成功','note':f'符合標題的候選 {n} 筆；不代表完整清單'})
        except Exception as e:log.append({'name':src['name'],'status':'連線失敗或受限','note':type(e).__name__})
    if os.environ.get('BRAVE_SEARCH_API_KEY'):
        for t in topics:
            try:
                results=search_api(t)
                for title,url,source in results:
                    if valid_url(url) and EVENT.search(title):candidates.setdefault(url,(title,source))
                log.append({'name':'全網搜尋：'+t['name'],'status':'搜尋完成','note':f'{len(results)} 筆索引候選'})
                time.sleep(1)
            except Exception as e:log.append({'name':'全網搜尋：'+t['name'],'status':'搜尋失敗','note':type(e).__name__})
    else:log.append({'name':'全網搜尋API','status':'未設定','note':'目前僅掃描指定公開來源；設定 BRAVE_SEARCH_API_KEY 後擴大索引搜尋。'})
    ok=fail=0
    for url,(title,source) in list(candidates.items())[:60]:
        if url in seen:continue
        try:
            new=page_record(title,url,source,get(url),topics)
            if new:merge(records,new);ok+=1
        except Exception:fail+=1
    write('courses',records)
    write('status',{'last_run':NOW.strftime('%Y-%m-%d %H:%M')+'（臺灣）','mode':'scheduled','sources':log,'note':f'全教網本次取得 {len(official)} 筆不重複官方課程；其他來源候選 {len(candidates)} 筆；讀取並整理 {ok} 筆；詳情讀取失敗 {fail} 筆。保留先前資料，不將未擷取到的資料視為不存在。'})
    print(f'Candidates {len(candidates)}, processed {ok}, failed {fail}')
if __name__=='__main__':main()
