# Default module port set-up with the parts on hand: Freenove ADS7830 board (8-bit, 0x4B) as the ADC and
# ID pin jumpers instead of ID EEPROMs. Run: python3 tests/test_ads7830.py urbex_wrist_computer_v10_6.py
import sys, os, importlib.util, tempfile, queue
HOME=tempfile.mkdtemp(); os.environ["HOME"]=HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),"fakes"))
import gpiozero, smbus2, sense_hat
import modules_switch; sys.argv[1] = modules_switch.with_modules(sys.argv[1])   # modules are off for now: test them switched on
spec=importlib.util.spec_from_file_location("w", sys.argv[1]); w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
P=gpiozero.PINS
ok=0
def check(c,msg):
    global ok
    assert c,msg; ok+=1
def drain(mp):
    out=[]
    while True:
        try: out.append(mp.events.get_nowait()[:2])
        except queue.Empty: return out
def new_port(n=1):
    mp=w.ModulePort(n); mp.start(); mp.running=False; mp.thread.join(); drain(mp)
    return mp
def plug1(code): P[27]=0 if code&1 else 1; P[22]=0 if code&2 else 1; P[4]=0 if code&4 else 1
def plug2(code): P[9]=0 if code&1 else 1; P[11]=0 if code&2 else 1; P[8]=0 if code&4 else 1

# defaults
check(w.MODULE_ADC_CHIP=="ADS7830","ADS7830 is the default ADC")
check(w.MODULE_EEPROM_ENABLED is False,"ID EEPROM off by default (ID jumpers)")
check(w.MODULE_ADC_ADDRESS is None and w.ADS7830.ADDRESSES[0]==0x4B,"looks at the Freenove address 0x4B first")
# channel command bytes from the ADS7830 datasheet (single-ended, CH0..CH7)
want=[0x84,0xC4,0x94,0xD4,0xA4,0xE4,0xB4,0xF4]
check([w.ADS7830.command(c) for c in range(8)]==want,"single-ended command bytes")

P.clear(); P[17]=1; P[10]=1
a=new_port(1); b=new_port(2)
check(isinstance(a.adc,w.ADS7830) and a.adc.address==0x4B,"port 1 found the ADS7830 at 0x4B")
check(isinstance(b.adc,w.ADS7830),"port 2 found it too (shared chip)")
check(a.eeprom is None and b.eeprom is None,"no EEPROM reader when it is off")
smbus2.ADS7830_ADDR=0x48
c=new_port(1); check(c.adc is not None and c.adc.address==0x48,"falls back to 0x48 (A0/A1 low)")
smbus2.ADS7830_ADDR=0x4B

# volts
smbus2.VOLTS[0]=1.65; smbus2.VOLTS[1]=0.8
v0=a.adc.read_volts(0); check(abs(v0-1.65)<0.015,"A0 reads 1.65 V within one 8-bit step (%r)"%v0)
check(smbus2.LAST_ADS7830==0,"port 1 AO is A0")
v1=b.adc.read_volts(w.MODULE2_AO_CHANNEL); check(abs(v1-0.8)<0.015 and smbus2.LAST_ADS7830==1,"port 2 AO is A1")
smbus2.VOLTS[0]=3.4; check(abs(a.adc.read_volts(0)-3.3)<0.001,"clips at 3.3 V")

# thermistor on port 1 by ID jumper, water on port 2 by ID jumper
t=1000.0
plug1(1); a.poll(t); a.poll(t+0.6); check(a.module=="temp" and a.source=="id","temp found by ID jumper")
smbus2.VOLTS[0]=1.65; a.poll(t+1.0); check(a.value is not None and abs(a.value-25.0)<0.5,"25 C at mid-scale (%r)"%a.value)
plug2(4); b.poll(t); b.poll(t+0.6); check(b.module=="water","water found on port 2 by ID jumper")

# no ADC at all: digital-only, no crash
smbus2.PRESENT=False
d=new_port(1); check(d.adc is None,"no ADC -> digital-only")
smbus2.PRESENT=True

# the ADS1115 still works when chosen
w.MODULE_ADC_CHIP="ADS1115"
e=new_port(1); check(isinstance(e.adc,w.ADS1115) and e.adc.address==0x48,"ADS1115 still selectable")
w.MODULE_ADC_CHIP="ADS7830"
print("PASS %d checks"%ok)
