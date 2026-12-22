"""Read the public official course search, using its actual form and pager."""
import datetime as dt
import re
import time
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from zoneinfo import ZoneInfo

URL = "https://www2.inservice.edu.tw/NAPP/OpenQuery.aspx"
NAME = "全國教師在職進修資訊網"
GRID = "#ctl00_CPH_Content_RG_SearchResult_ctl00"
ROWS = 'tr[id^="ctl00_CPH_Content_RG_SearchResult_ctl00__"]'
FIELD = "#ctl00_CPH_Content_RTB_CourseName"
SUBMIT = "#ctl00_CPH_Content_RB_Submit"
MAX_PAGES = 60
QUERIES = [
    ("AI人才方舟", "ark"), ("AI方舟人才", "ark"), ("數位", "digital_general"),
    ("生成式AI", "genai"), ("生成式 AI", "genai"), ("生成式人工智慧", "genai"),
    ("自主學習", "self"), ("國文", "chinese"), ("國語文", "chinese"),
    ("學科中心", "center"), ("教育政策", "policy"),
    ("A1", "series"), ("A2", "series"), ("A3", "series"),
    ("B1", "series"), ("B2", "series"),
]

def parse_grid(html, today, tag, match_topics):
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one(GRID)
    if table is None:
        raise ValueError("找不到官方課程列表")
    text = table.get_text(" ", strip=True)
    match = re.search(r"(\d[\d,]*)\s+items?\s+in\s+(\d[\d,]*)\s+pages?", text, re.I)
    expected, pages = (int(v.replace(",", "")) for v in match.groups()) if match else (None, None)
    rows = []
    for tr in table.select(ROWS):
        td = tr.select("td.wideOnly")
        if len(td) < 5:
            raise ValueError("官方欄位變更")
        code = td[0].get_text(strip=True)
        link = td[1].select_one("a[href]")
        if not re.fullmatch(r"\d{5,9}", code) or not link:
            raise ValueError("無法辨識課程代碼或詳情連結")
        title = link.get_text(" ", strip=True)
        start, end = (dt.date.fromisoformat(td[i].get_text(strip=True).replace("/", "-")).isoformat() for i in (2,3))
        parts = list(td[4].stripped_strings)
        city = parts[0].replace("台","臺") if parts else "待確認"
        organizer = " ".join(parts[1:])
        url = urljoin(URL, link["href"])
        if url != urljoin(URL, "CourseView.aspx?cid=" + code):
            raise ValueError("官方詳情網址格式變更")
        audience = next((label for label, pat in [
            ("中小學",r"中小學"),("高中",r"高中|高級中等|普技高"),("國中",r"國中|國民中學"),("國小",r"國小|國民小學")
        ] if re.search(pat,title)), "待確認")
        rows.append(dict(id="inservice-"+code, title=title, topics=sorted(set(match_topics(title)+[tag])),
            start=start, end=end, deadline="", published="", first_seen=today, city=city,
            organizer=organizer, audience=audience, format="線上" if "線上" in title else "待確認",
            code=code, hours="", confidence="全教網課程列表・報名待確認", official=True,
            sources=[{"name":NAME,"url":url}], registration=url,
            note="課程代碼、日期及辦理單位來自全教網公開查詢。報名期限、資格、名額請點入官方詳情確認。"))
    if expected is None and not rows:
        if table.select_one(".rgNoRecords") or re.search(r"查無資料|無符合|No records",text,re.I):
            return [],0,0
        raise ValueError("未能確認查詢結果是否為零")
    return rows, expected if expected is not None else len(rows), pages if pages is not None else 1

def search_public_courses(topics, match_topics, robots_check):
    from playwright.sync_api import sync_playwright
    today=dt.datetime.now(ZoneInfo("Asia/Taipei")).date().isoformat()
    records, logs = {}, []
    start_clock=time.monotonic()
    try:
        robots_check(URL)
    except Exception as exc:
        return [],[{"name":NAME,"status":"未查詢／來源限制","note":str(exc)[:250]}]
    with sync_playwright() as p:
        with p.chromium.launch(headless=True) as browser:
            with browser.new_context(locale="zh-TW", timezone_id="Asia/Taipei") as context:
                page=context.new_page()
                page.set_default_timeout(18000)
                for term, tag in QUERIES:
                    name=f"全教網：{term}"
                    collected={}
                    expected=None
                    pages=0
                    error=""
                    if time.monotonic()-start_clock>1800:
                        logs.append({"name":name,"status":"未查詢","note":"本次查詢已達時間上限"})
                        continue
                    try:
                        response=page.goto(URL, wait_until="domcontentloaded", timeout=25000)
                        if response and response.status>=400:
                            raise RuntimeError(f"HTTP {response.status}；停止此來源")
                        page.locator(FIELD).fill(term)
                        page.locator(SUBMIT).click()
                        page.locator(GRID).wait_for(state="attached")
                        initial_rows, initial_count, _=parse_grid(page.content(),today,tag,match_topics)
                        # Set 50 rows per page using the visible official pager when available.
                        try:
                            combo=page.locator(".rgPager .rcbActionButton").first
                            if initial_count>10 and combo.is_visible():
                                combo.click(timeout=3000)
                                option=page.locator(".rcbItem").filter(has_text=re.compile(r"^50$")).first
                                if option.is_visible():
                                    option.click(timeout=3000)
                                    page.wait_for_function("(target) => document.querySelectorAll('tr[id^=ctl00_CPH_Content_RG_SearchResult_ctl00__]').length >= target", arg=min(initial_count,50), timeout=10000)
                                page.wait_for_timeout(1200)
                        except Exception:
                            # The default ten rows per page still works.
                            page.keyboard.press("Escape")
                        visited=set()
                        for i in range(MAX_PAGES):
                            rows, count, total_pages=parse_grid(page.content(),today,tag,match_topics)
                            expected=count
                            codes=tuple(c["code"] for c in rows)
                            if codes in visited:
                                raise RuntimeError("分頁未前進，已保留已讀資料")
                            visited.add(codes)
                            pages+=1
                            for c in rows: 
                                collected[c["code"]]=c
                            if len(collected)>=count or total_pages==0:
                                break
                            if time.monotonic()-start_clock>1800:
                                raise RuntimeError("達本次執行時間上限")
                            nxt=page.locator(".rgPager .rgPageNext[href]").first
                            if not nxt.is_visible():
                                raise RuntimeError("找不到下一頁")
                            prior=codes[0]
                            time.sleep(1.5)
                            nxt.click()
                            page.wait_for_function("(prior) => {const row=document.querySelector('tr[id^=ctl00_CPH_Content_RG_SearchResult_ctl00__] td.wideOnly');return row && row.textContent.trim() !== prior;}", arg=prior, timeout=20000)
                        if len(collected)!=expected:
                            error=f"未完整擷取（上限 {MAX_PAGES} 頁或分頁異常）"
                    except Exception as exc:
                        error=f"{type(exc).__name__}: {str(exc).splitlines()[0][:180]}"
                    for code,c in collected.items():
                        if code in records:
                            records[code]["topics"]=sorted(set(records[code]["topics"]+c["topics"]))
                        else:
                            records[code]=c
                    complete=expected is not None and len(collected)==expected and not error
                    note=f"官網顯示 {expected if expected is not None else '未確認'} 筆；讀取 {len(collected)} 筆／{pages} 頁"+("；"+error if error else "")
                    logs.append({"name":name,"status":"完整讀取" if complete else "部分讀取／失敗","note":note})
                    print(name, note, flush=True)
                    if "HTTP 403" in error or "HTTP 429" in error or "HTTP 503" in error:
                        logs.append({"name":NAME,"status":"停止查詢","note":"來源拒絕或限制請求，保留已讀資料"})
                        break
                    time.sleep(1.5)
    return list(records.values()),logs
