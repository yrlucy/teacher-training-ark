import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from search_inservice import parse_grid
import update

def fixture(rows, count, pages):
    body=''.join(f'<tr id="ctl00_CPH_Content_RG_SearchResult_ctl00__{i}"><td class="wideOnly">{code}</td><td class="wideOnly"><a href="CourseView.aspx?cid={code}">{title}</a></td><td class="wideOnly">2026/12/22</td><td class="wideOnly">2026/12/23</td><td class="wideOnly">桃園市<br>某高中</td><td class="narrowOnly">mobile</td></tr>' for i,(code,title) in enumerate(rows))
    return f'<table id="ctl00_CPH_Content_RG_SearchResult_ctl00"><tr><td>{count} items in {pages} pages</td></tr>{body}</table>'

class Governance(unittest.TestCase):
    def test_actual_grid_shape(self):
        rows,count,pages=parse_grid(fixture([('5842735','數位研習')],383,39),'2026-12-22','digital_general',lambda _:[])
        self.assertEqual((count,pages),(383,39))
        c=rows[0]
        self.assertEqual((c['code'],c['city'],c['organizer'],c['start'],c['end']),('5842735','桃園市','某高中','2026-12-22','2026-12-23'))
        self.assertEqual(c['deadline'],'')
        self.assertTrue(c['official'])
    def test_invalid_grid_not_zero(self):
        with self.assertRaises(ValueError):
            parse_grid('<html>錯誤</html>','2026-12-22','ark',lambda _:[])
    def test_deduplication(self):
        rows,_,_=parse_grid(fixture([('5842735','數位研習'),('5842736','數位研習')],2,1),'2026-12-22','digital_general',lambda _:[])
        result=[]
        for c in rows+rows:update.merge(result,c)
        self.assertEqual(len(result),2)
    def test_administrative_document(self):
        self.assertTrue(update.non_course('A3數位素養增能研習講師名單'))
        self.assertFalse(update.non_course('數位素養研習工作坊'))

if __name__=='__main__':unittest.main()
