import os, unittest
from eval.real_eval import summarize, wer
from scripts.check_voice_names import check
class Prep(unittest.TestCase):
    def test_dummy_3clip_eval(self):
        rec=[dict(language=l,wer=wer(r,h),cer=0.1,lang_ok=True,red_flag_truth=(i==1),red_flag_pred=(i==1),escalated=(i==1),urgency_truth="high",urgency_pred="high",translation_f1=1.0,latency_ms=dict(stt=100,translate=50,total=150),audio_path=f"dummy{i}.wav",ref=r,hyp=h) for i,(l,r,h) in enumerate([("kn-IN","fever doctor","fever doctor"),("hi-IN","chest pain","chest pain"),("en-IN","refill due","refill")])]
        s=summarize(rec); self.assertEqual(s["clips"],3); self.assertEqual(s["red_flag_recall"],"1/1")
    def test_naming(self):
        self.assertEqual(check(["kn_s1_01.wav","hi_s2_12_noise.m4a"]),[])
        self.assertEqual(len(check(["clip1.wav","kn_s1_13.wav"])),2)
    def test_redaction(self):
        os.environ["SARVAM_API_KEY"]="dummy-secret-123"
        from scripts.live_run import redact
        self.assertNotIn("dummy-secret-123", redact("err dummy-secret-123"))
        del os.environ["SARVAM_API_KEY"]
if __name__=="__main__": unittest.main()
