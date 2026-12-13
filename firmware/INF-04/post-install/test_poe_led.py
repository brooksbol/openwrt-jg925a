import pathlib,subprocess,unittest
S=pathlib.Path(__file__).with_name('poe-led-once.sh')
class Encoding(unittest.TestCase):
    def encode(self,word,mode):
        return subprocess.run(['/bin/sh',str(S),'--encode',word,str(mode)],capture_output=True,text=True)
    def test_exact_comware_on(self):self.assertEqual(self.encode('0x00000000',5).stdout.strip(),'0x00000140')
    def test_off(self):self.assertEqual(self.encode('0x00000140',0).stdout.strip(),'0x00000000')
    def test_other_fields_preserved(self):
        for x in [0x3f,0xffffffff,0x89abcdef,0x80000000,0xdeadbeef]:
            for mode in (0,5):
                with self.subTest(x=x,mode=mode):
                    r=self.encode('0x%08x'%x,mode);self.assertEqual(r.returncode,0)
                    self.assertEqual(int(r.stdout,16),(x&~448)|(mode<<6))
                    self.assertEqual(int(r.stdout,16)&~448,x&~448)
    def test_reject_bad_values(self):
        for word in ['','0x0','0x100000000','0xzzzzzzzz','0X00000000','$(true)','0x0000000;']:
            self.assertNotEqual(self.encode(word,5).returncode,0)
    def test_reject_modes(self):
        for mode in [-1,1,7,8,'$(true)']:self.assertNotEqual(self.encode('0x00000000',mode).returncode,0)
if __name__=='__main__':unittest.main()
