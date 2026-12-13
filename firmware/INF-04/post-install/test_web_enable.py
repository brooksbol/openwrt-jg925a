"""Exercise the provisioning script against an isolated fake filesystem."""
import os,pathlib,subprocess,tempfile,unittest
SCRIPT=pathlib.Path(__file__).parents[1]/'enable-web-after-password.sh'
class WebEnable(unittest.TestCase):
    def run_case(self,helper=True,backup=False):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            for p in ['root/inf04','etc/config','etc/init.d','usr/sbin','tmp/sysinfo','bin']:(root/p).mkdir(parents=True,exist_ok=True)
            (root/'tmp/sysinfo/board_name').write_text('hpe,1920-24g-poe-180w\n')
            (root/'etc/shadow').write_text('root:$6$synthetic:0:0:0:0:0:0:0\n')
            (root/'etc/config/uhttpd').write_text('original\n')
            (root/'root/inf04/uhttpd.pending').write_text('pending\n')
            if backup:(root/'root/inf04-root-url-before.conf').write_text('prior\n')
            for path,body in [('bin/id','echo 0'),('etc/init.d/uhttpd','echo "$1" >> "'+d+'/actions"')]+([('usr/sbin/inf04-root-url','echo redirect >> "'+d+'/actions"')] if helper else []):
                p=root/path;p.write_text('#!/bin/sh\n'+body+'\n');p.chmod(0o755)
            text=SCRIPT.read_text()
            for p in ['/root/','/etc/','/usr/sbin/','/tmp/sysinfo/']:text=text.replace(p,d+p)
            script=root/'run.sh';script.write_text(text)
            q=subprocess.run(['/bin/sh',str(script)],env=dict(os.environ,PATH=str(root/'bin')+':'+os.environ['PATH']),capture_output=True)
            return q.returncode,(root/'etc/config/uhttpd').read_text(),(root/'actions').read_text() if (root/'actions').exists() else ''
    def test_missing_helper_no_mutation(self):self.assertEqual(self.run_case(helper=False),(1,'original\n',''))
    def test_repeat_backup_no_mutation(self):self.assertEqual(self.run_case(backup=True),(1,'original\n',''))
    def test_valid_order(self):self.assertEqual(self.run_case(),(0,'pending\n','redirect\nenable\nstart\n'))
if __name__=='__main__':unittest.main()
