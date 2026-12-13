import pathlib,subprocess,unittest
S=pathlib.Path(__file__).with_name('root-url.sh')
class Listen(unittest.TestCase):
    def valid(self,s):return subprocess.run(['/bin/sh',str(S),'--validate',s],capture_output=True).returncode==0
    def test_unicast(self):
        for s in ['192.0.2.1:443','198.51.100.254:443','203.0.113.9:443']:self.assertTrue(self.valid(s))
    def test_reject_exposure_or_wrong_port(self):
        for s in ['',':443','0.0.0.0:443','127.0.0.1:443','224.0.0.1:443','255.255.255.255:443','[::]:443','192.0.2.1:80','192.0.2.1:443 198.51.100.1:443']:
            with self.subTest(s=s):self.assertFalse(self.valid(s))
    def test_reject_bad_input(self):
        for s in ['1.2.3:443','1.2.3.4.5:443','256.2.3.4:443','01.2.3.4:443','$(true):443','1.2.3.4/24:443']:
            self.assertFalse(self.valid(s))
if __name__=='__main__':unittest.main()
