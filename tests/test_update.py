import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import update as u
from bs4 import BeautifulSoup
class Tests(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(u.dates('115年12月19日、2026-12-20'),['2026-12-19','2026-12-20'])
        self.assertEqual(u.dates('115年2月31日'),[])
    def test_match(self):
        self.assertIn('ark',u.matches('AI 人才方舟計畫 教師增能',u.read('topics')))
        self.assertNotIn('series',u.matches('A10 體育',u.read('topics')))
    def test_conservative(self):
        page=BeautifulSoup('<article><p>研習日期：115年12月19日、115年12月20日</p><p>報名截止：115年12月17日</p></article>','html.parser')
        x=u.page_record('AI人才方舟研習','https://www.cyc.edu.tw/test','測試',page,u.read('topics'))
        self.assertEqual(x['start'],'')
        self.assertEqual(x['deadline'],'2026-12-17')
    def test_merge(self):
        data=[{'title':'研習','code':'123456','start':'2026-12-15','sources':[{'url':'https://a.edu.tw/1'}],'topics':['ark']}]
        new={'title':'研習','code':'123456','start':'2026-12-16','sources':[{'url':'https://b.edu.tw/1'}],'topics':['ark']}
        u.merge(data,new);self.assertEqual(len(data),2)
        new=dict(new,start='2026-12-15',sources=[{'url':'https://c.edu.tw/1'}]);u.merge(data,new);self.assertEqual(len(data),2)
    def test_allowlist(self):
        self.assertFalse(u.valid_url('http://localhost/test'))
        self.assertTrue(u.valid_url('https://pads.moe.edu.tw/'))
if __name__=='__main__':unittest.main()
