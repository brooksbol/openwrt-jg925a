import pathlib, subprocess, unittest, tempfile
SCRIPT=pathlib.Path(__file__).with_name('fan-control.sh')
class Policy(unittest.TestCase):
    def decision(self,t,p,a=0,s=8200):
        return subprocess.check_output(['/bin/sh',str(SCRIPT),'--policy',str(t),str(p),str(a),str(s)],text=True).strip()
    def test_cool_low_load(self): self.assertEqual(self.decision(35000,6900),'5000')
    def test_hot(self): self.assertEqual(self.decision(60000,6900,s=5000),'8200')
    def test_high_poe(self): self.assertEqual(self.decision(35000,90000,s=5000),'8200')
    def test_temperature_hysteresis(self):
        self.assertEqual(self.decision(55000,6900,s=5000),'5000')
        self.assertEqual(self.decision(55000,6900,s=8200),'8200')
    def test_load_hysteresis(self):
        self.assertEqual(self.decision(35000,70000,s=5000),'5000')
        self.assertEqual(self.decision(35000,70000,s=8200),'8200')
    def test_alarm(self): self.assertEqual(self.decision(35000,6900,1,5000),'8200')
    def test_bad_readings(self):
        for t,p,a in [('',6900,0),('bad',6900,0),(-1,6900,0),(35000,'',0),(35000,'NaN',0),(35000,-2,0),(35000,6900,''),(120000,6900,0),(35000,180001,0),('99999999999999999999',6900,0)]:
            with self.subTest(t=t,p=p,a=a):self.assertEqual(self.decision(t,p,a,5000),'8200')
    def test_never_off(self):
        for t in (10000,35000,50000,55000,60000,105000):
            for p in (0,60000,70000,90000,180000):self.assertIn(self.decision(t,p),('5000','8200'))
class DiscoveryFailure(unittest.TestCase):
    def run_case(self,names):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            fans=[]
            for i,name in enumerate(names):
                d=root/('hwmon'+str(i)); d.mkdir(); (d/'name').write_text(name+'\n')
                if name=='gpio_fan':
                    (d/'pwm1_enable').write_text('1\n'); fans.append(d)
            # Redirect only the fixed sysfs discovery glob into a disposable fixture.
            source=SCRIPT.read_text().replace('/sys/class/hwmon/hwmon*',str(root)+'/hwmon*')
            runner=root/'run.sh'; runner.write_text(source)
            r=subprocess.run(['/bin/sh',str(runner)],capture_output=True,timeout=3)
            self.assertEqual(r.returncode,1)
            for d in fans:self.assertEqual((d/'pwm1_enable').read_text(),'0\n')
    def test_duplicate_cpu_requests_high(self):self.run_case(['gpio_fan','cpu_thermal','cpu_thermal'])
    def test_duplicate_fans_requests_all_high(self):self.run_case(['gpio_fan','gpio_fan','cpu_thermal'])
    def test_missing_cpu_requests_high(self):self.run_case(['gpio_fan'])
if __name__=='__main__':unittest.main()
