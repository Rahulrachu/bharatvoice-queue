import pathlib,unittest
R=pathlib.Path(__file__).parent.parent
class V9(unittest.TestCase):
 def test_docs(self):
  for f in ["JUDGES.md","docs/demo-first10s-and-thumbnail.md","docs/honest-failure-slide.md","docs/discord-intro-posts.md","docs/clinic-walkthrough-kit.md","assets/demo-thumbnail-14to1.png"]:
   self.assertTrue((R/f).exists(),f)
  self.assertIn("NOT MEASURED",(R/"docs/honest-failure-slide.md").read_text())
  self.assertIn("demo-thumbnail-14to1",(R/"README.md").read_text())
 def test_tv_a11y(self):
  s=(R/"screens.html").read_text()
  for x in ["eta_low_min","eta_high_min","toUpperCase","aria-pressed","Skip to main",'tabindex="-1"',"--mut:#55635a"]:
   self.assertIn(x,s)
if __name__=="__main__":unittest.main()
