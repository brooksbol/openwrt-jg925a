import pathlib,subprocess,unittest
S=pathlib.Path(__file__).with_name('poe-led-control.sh')
class Policy(unittest.TestCase):
    def run_pure(self,*args):return subprocess.run(['/bin/sh',str(S),*args],capture_output=True,text=True)
    def test_powered(self):self.assertEqual(self.run_pure('--policy','Delivering power').stdout.strip(),'5:0')
    def test_fault(self):
        for s in ['Fault','Other fault']:self.assertEqual(self.run_pure('--policy',s).stdout.strip(),'4:0')
    def test_unpowered(self):
        for s in ['Disabled','Searching','Requesting power']:self.assertEqual(self.run_pure('--policy',s).stdout.strip(),'0:0')
    def test_unknown_cannot_claim_power(self):
        for s in ['', 'unknown', 'Delivering power\nFault', "$(true)"]:
            self.assertEqual(self.run_pure('--policy',s).stdout.strip(),'0:1')
    def test_masks_and_fields(self):
        for x in [0,0xffffffff,0x12345678,0x80000000,0xdeadbeef]:
            for m in [0,4,5]:
                r=self.run_pure('--encode','0x%08x'%x,str(m));self.assertEqual(r.returncode,0)
                y=int(r.stdout,16);self.assertEqual(y&~448,x&~448);self.assertEqual(y&448,m<<6)
    def test_invalid_word_or_mode_refused(self):
        for w,m in [('0x0','5'),('0x100000000','5'),('0x0000000;','5'),('0x00000000','7'),('0x00000000','-1')]:
            self.assertNotEqual(self.run_pure('--encode',w,m).returncode,0)
if __name__=='__main__':unittest.main()
