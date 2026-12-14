import sys, os, importlib.util, tempfile, json, time, queue
HOME=tempfile.mkdtemp(); os.environ["HOME"]=HOME
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),"fakes"))
import gpiozero, smbus2, sense_hat
import modules_switch; sys.argv[1] = modules_switch.with_modules(sys.argv[1])   # modules are off for now: test them switched on
spec=importlib.util.spec_from_file_location("w", sys.argv[1]); w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
# These checks cover the optional ADS1115 and ID EEPROM paths; the default ADS7830 / ID-jumper set-up is in test_ads7830.py
w.MODULE_ADC_CHIP="ADS1115"; w.MODULE_EEPROM_ENABLED=True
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
def new_port():
    P.clear()
    mp=w.ModulePort(); mp.start(); mp.running=False; mp.thread.join()
    if hasattr(mp,'_last_eeprom'): mp._last_eeprom=0.0; mp.eeprom_name=None   # the thread polled once with real time
    return mp
def plug(code):  # ground ID pins per code
    P[27]=0 if code&1 else 1; P[22]=0 if code&2 else 1; P[4]=0 if code&4 else 1

# 1 detection + settle
mp=new_port(); w.module_port=mp
check(mp.adc is not None,"adc found")
t=1000.0; mp.poll(t); check(mp.module is None,"none at start")
P[17]=1; plug(1); mp.poll(t+0.1); check(mp.module is None,"not settled yet")
mp.poll(t+0.7); check(mp.module=="temp","temp detected after settle")
check(("INSERTED","temp") in drain(mp),"inserted event")
# 2 thermistor
smbus2.VOLTS[0]=1.65; P[17]=1; mp.poll(t+1.0)
check(abs(mp.value-25.0)<0.2, "25C at mid-scale, got %r"%mp.value)
smbus2.VOLTS[0]=1.0; mp.poll(t+1.1); check(mp.value>25, "NTC to GND: lower volts = hotter (%r)"%mp.value)
check(w.thermistor_celsius(0.0) is None and w.thermistor_celsius(3.3) is None,"implausible -> None")
smbus2.VOLTS[0]=1.65; mp.poll(t+1.2)
check(mp.calibrate(23.0) and abs(mp.settings["temp_offset"]+2.0)<0.1, "temp offset calibration")
mp.poll(t+1.3); check(abs(mp.value-23.0)<0.2,"offset applied")
# temp DO active (low) -> HOT alert
drain(mp); P[17]=0; mp.poll(t+1.4); ev=drain(mp)
check(("ALERT","temp") in ev and mp.alert_active,"HOT alert from DO")
mp.acknowledge(); check(not mp.alert_active,"ack")
# 3 swap to flame while condition still on -> new module resets
P[17]=1; plug(2); mp.poll(t+2.0); mp.poll(t+2.6); ev=drain(mp)
check(mp.module=="flame" and ("REMOVED","temp") in ev and ("INSERTED","flame") in ev,"swap temp->flame %r"%ev)
P[17]=1; smbus2.VOLTS[0]=3.0; mp.poll(t+3); check(not mp.alert_active and mp.value<0.15,"flame idle")
P[17]=0; smbus2.VOLTS[0]=0.5; mp.poll(t+4); check(mp.alert_active and mp.alert_kind=="FLAME","flame alert")
mp.acknowledge(); mp.poll(t+5); check(not mp.alert_active,"no refire while still on")
P[17]=1; mp.poll(t+6); mp.poll(t+7); mp.poll(t+8.1); ev=drain(mp)
check(("CLEAR","flame") in ev,"clear after 2s")
P[17]=0; mp.poll(t+9); check(mp.alert_active,"refires after clearing")
mp.acknowledge(); P[17]=1
# invert DO
check(mp.toggle_invert() is True,"invert on"); drain(mp)
mp.poll(t+10); check(mp.do_active,"inverted: high = active")
mp.toggle_invert(); mp.poll(t+10.1); check(not mp.do_active,"invert off")
# 4 gas
mp.acknowledge(); plug(3); mp.poll(t+20); mp.poll(t+20.6); drain(mp)
check(mp.module=="gas","gas detected")
g0=t+20.6
smbus2.VOLTS[0]=0.6; P[17]=0 if not w.GAS_HAS_DO else 1  # v10.3: DO idle (high) on the 4-pin board
for s in range(0,123,1): mp.poll(g0+s)
check(mp.warming(g0+100) and not mp.warming(g0+121),"warm-up window")
ev=drain(mp)
check(("BASELINE","gas") in ev and abs(mp.gas_baseline-0.9)<0.01,"baseline = 0.6V*1.5 (%r)"%mp.gas_baseline)
check(not mp.alert_active and abs(mp.value-1.0)<0.01,"ratio 1 in clean air")
smbus2.VOLTS[0]=1.0; mp.poll(g0+130); check(mp.alert_active and mp.alert_kind=="GAS","gas alert at 1.67x")
mp.acknowledge()
# 5 manual choice + persistence
plug(0); mp.poll(t+300); mp.poll(t+301); check(mp.module is None,"unplugged")
check(mp.cycle_choice(1)=="temp","manual temp"); mp.poll(t+302); check(mp.module=="temp" and mp.source=="manual","manual source")
saved=json.load(open(w.MODULE_SETTINGS_FILE)); check(saved["choice"]=="temp","saved")
mp2=w.ModulePort(); check(mp2.settings["choice"]=="temp" and abs(mp2.settings["temp_offset"]+2)<0.1,"reload settings")
mp.cycle_choice(-1)
# 6 draws
w.module_port=mp
for code in (0,1,2,3):
    plug(code); mp.poll(t+400+code*10); mp.poll(t+400.6+code*10)
    for k in range(3): mp.poll(t+401+code*10+k)
    w.draw_module(); check(len(sense_hat.SenseHat.last)==64,"draw %d"%code)
mp.alert_active=True; mp.alert_kind="FLAME"; w.draw_module_alert_overlay(time.time()); mp.alert_active=False
# log
drain(mp); w.log_module_event("READING","gas"); rows=open(w.MODULE_LOG_FILE).read().splitlines()
check(rows[0].startswith("Timestamp,Event,Module") and len(rows)>=2,"csv log")
# 7 no ADC
smbus2.PRESENT=False; mp3=new_port(); check(mp3.adc is None,"no adc -> digital only")
plug(3); mp3.poll(t); mp3.poll(t+0.6); mp3.inserted_at=-1e9; mp3.poll(t+1)
w.module_port=mp3; w.draw_module(); px=sense_hat.SenseHat.last
check((px[2*8+1]==w.yellow) == (not w.GAS_HAS_DO),"gas without ADC: yellow X only for the analog-only board")
plug(2); mp3.poll(t+2); mp3.poll(t+2.6); P[17]=0; mp3.poll(t+3); check(mp3.alert_active and mp3.value is None,"flame DO works without ADC")
w.draw_module(); check(sense_hat.SenseHat.last[2*8+7]==w.red,"DO history column red")
smbus2.PRESENT=True
# 8 GPIO failure
real=gpiozero.DigitalInputDevice
class Boom:
    def __init__(s,*a,**k): raise RuntimeError("busy")
gpiozero.DigitalInputDevice=Boom; mp4=w.ModulePort(); r=mp4.start(); mp4.running=False; mp4.thread.join()
gpiozero.DigitalInputDevice=real
check(r is False and "GPIO" in mp4.error,"gpio failure reported"); mp4.poll(t)
w.module_port=mp4; w.draw_module(); check(sense_hat.SenseHat.last[0]==w.red,"red X on GPIO failure")
# 9 water (v10.1)
mp=new_port(); w.module_port=mp
check(P[26]==1,"switched rail off at start (PNP: pin high)")
P[17]=0; plug(4); mp.poll(t); mp.poll(t+0.6); ev=drain(mp)
check(mp.module=="water" and ("INSERTED","water") in ev,"water detected via ID2 %r"%ev)
check(not mp.alert_active,"water ignores the floating DO line")
smbus2.GATE=(26,0); smbus2.VOLTS[0]=0.3
gpiozero.LOG.clear(); mp.poll(t+0.7)
check(gpiozero.LOG==[(26,1),(26,0)],"powered only for the read %r"%gpiozero.LOG)
check(abs(mp.value-0.3/3.3)<0.01 and not mp.alert_active,"dry-ish reading with power gate (%r)"%mp.value)
gpiozero.LOG.clear(); mp.poll(t+1.5); check(gpiozero.LOG==[] and abs(mp.value-0.3/3.3)<0.01,"no read inside 2 s, value kept")
check(P[26]==1,"rail off between reads")
smbus2.VOLTS[0]=1.5; mp.poll(t+2.8); check(mp.alert_active and mp.alert_kind=="WATER","water alert")
mp.acknowledge(); w.draw_module(); check(sense_hat.SenseHat.last[0]==w.dodger_blue,"water colour in S view")
plug(1); mp.poll(t+3); mp.poll(t+3.6); check(mp.module=="temp" and P[26]==1,"swap to temp, rail off")
smbus2.GATE=None
# water by hand without ADC -> yellow X, never powered
smbus2.PRESENT=False; mp5=new_port(); w.module_port=mp5; plug(0)
while mp5.settings["choice"]!="water": mp5.cycle_choice(1)
gpiozero.LOG.clear(); mp5.poll(t); mp5.poll(t+3)
check(mp5.module=="water" and (26,1) not in gpiozero.LOG,"no ADC: never powers the board")
w.draw_module(); check(sense_hat.SenseHat.last[2*8+1]==w.yellow,"water without ADC shows yellow X")
mp5.settings["choice"]="auto"; mp5.save_settings()   # back to auto for later runs
smbus2.PRESENT=True
# 10 hall + slot (v10.2)
mp=new_port(); w.module_port=mp; mp.settings["choice"]="auto"
P[17]=1; plug(5); mp.poll(t); mp.poll(t+0.6); ev=drain(mp)
check(mp.module=="hall" and ("INSERTED","hall") in ev,"hall detected via ID0+ID2 %r"%ev)
check(not mp.alert_active and mp.value is None and mp.ao_volts is None,"hall idle, AO not used")
P[17]=0; mp.poll(t+1); mp.poll(t+1.7); check(mp.alert_active and mp.alert_kind=="MAGNET","magnet alert on DO low")
mp.acknowledge(); w.draw_module(); px=sense_hat.SenseHat.last
check(px[0]==w.medium_purple and px[2*8+7]==w.red,"hall colour + DO column even with the ADC")
P[17]=1; mp.poll(t+1.5); mp.poll(t+4)
check(mp.toggle_invert() is True,"hall invert = alert when magnet goes away"); mp.poll(t+4.1)
check(mp.alert_active,"inverted hall alerts with no magnet")
mp.acknowledge(); mp.toggle_invert()
P[17]=0; plug(6); mp.poll(t+10); mp.poll(t+10.6); ev=drain(mp)
check(mp.module=="slot" and ("INSERTED","slot") in ev and not mp.alert_active,"slot detected, unblocked = DO low = idle")
P[17]=1; mp.poll(t+11); check(mp.alert_active and mp.alert_kind=="SLOT","slot blocked alert")
mp.acknowledge(); w.draw_module(); check(sense_hat.SenseHat.last[0]==w.aqua,"slot colour")
plug(7); mp.poll(t+12); mp.poll(t+12.6); exp7=w.MODULE_ID_CODES.get(7,"none"); check(mp.module == (None if exp7=="none" else exp7),"code 7: free before v10.3, air from v10.3")
for name in ("hall","slot"):
    while mp.settings["choice"]!=name: mp.cycle_choice(1)
    mp.poll(t+13); check(mp.module==name and mp.source=="manual","manual "+name)
while mp.settings["choice"]!="auto": mp.cycle_choice(1)
# 11 gas DO (v10.3, 4-pin MQ-2 board)
if w.GAS_HAS_DO:
    mp=new_port(); w.module_port=mp; mp.settings["choice"]="auto"
    P[17]=0; plug(3); mp.poll(t); mp.poll(t+0.6); drain(mp)
    check(mp.module=="gas" and mp.warming(t+1),"gas warming")
    mp.poll(t+30); check(not mp.alert_active,"DO active during warm-up is ignored")
    saved_at=mp.inserted_at; mp.inserted_at=time.time()-30
    w.draw_module(); check(sense_hat.SenseHat.last[16]==(0,0,120),"warm-up fill shown"); mp.inserted_at=saved_at
    P[17]=1
    for k in range(0,100,5): mp.poll(t+31+k)
    mp.poll(t+125); check(not mp.alert_active,"idle after warm-up")
    P[17]=0; mp.poll(t+126); check(mp.alert_active and mp.alert_kind=="GAS","gas alert from DO")
    mp.acknowledge(); P[17]=1
    # without the ADS1115: DO still works, no yellow X
    smbus2.PRESENT=False; mp6=new_port(); w.module_port=mp6; mp6.settings["choice"]="auto"
    P[17]=1; plug(3); mp6.poll(t); mp6.poll(t+0.6); mp6.poll(t+200)
    w.draw_module(); px=sense_hat.SenseHat.last
    check(px[2*8+1]!=w.yellow and px[0]==w.yellow_green,"gas without ADC: no yellow X")
    P[17]=0; mp6.poll(t+201); mp6.poll(t+202.5)
    check(mp6.alert_active and mp6.value is None,"gas DO alert without ADC")
    w.draw_module(); check(sense_hat.SenseHat.last[2*8+7]==w.red,"gas DO column red")
    # spare Keyes 3-pin board: GAS_HAS_DO False -> DO ignored, ADC required
    w.MODULE_TYPES["gas"]["has_do"]=False; w.MODULE_NEEDS_ADC["gas"]=True
    mp7=new_port(); w.module_port=mp7; mp7.settings["choice"]="auto"
    P[17]=0; plug(3); mp7.poll(t); mp7.poll(t+0.6); mp7.poll(t+200)
    check(not mp7.alert_active,"Keyes mode ignores DO")
    w.draw_module(); check(sense_hat.SenseHat.last[2*8+1]==w.yellow,"Keyes mode without ADC: yellow X")
    w.MODULE_TYPES["gas"]["has_do"]=True; w.MODULE_NEEDS_ADC["gas"]=False
    smbus2.PRESENT=True
# 12 ID EEPROM + new boards (v10.3)
if hasattr(w, "ModuleIdEeprom"):
    check(all(c in w.MODULE_CHOICE_LETTERS for c in w.MODULE_CHOICES),"every choice has a letter")
    check(len(set(l for l,_ in w.MODULE_CHOICE_LETTERS.values()))==len(w.MODULE_CHOICE_LETTERS),"letters unique")
    mp=new_port(); w.module_port=mp; mp.settings["choice"]="auto"
    P[17]=1; plug(7); mp.poll(t); mp.poll(t+0.6); check(mp.module=="air","legacy code 7 = air")
    plug(0); mp.poll(t+1); mp.poll(t+1.6); check(mp.module is None,"unplugged")
    smbus2.EEPROM=[0xFF]*256                          # blank chip
    mp.poll(t+2.2); mp.poll(t+2.8); check(mp.module is None and mp.eeprom_name=="","blank EEPROM = no module %r %r %r"%(mp.module, mp.eeprom_name, mp.eeprom))
    w.draw_module(); check(sense_hat.SenseHat.last[2*8+3]==w.yellow,"blank EEPROM shows ?")
    mp.eeprom.write_name("air"); check(mp.eeprom.read_name()=="air","EEPROM write/read round trip")
    mp.poll(t+3.4); mp.poll(t+4.0); check(mp.module=="air" and mp.source=="id","EEPROM air detected")
    check(mp.warming(t+5),"air warms up like gas")
    P[17]=0; mp.poll(t+60); check(not mp.alert_active,"air DO ignored while warming")
    P[17]=1; mp.poll(t+200); P[17]=0; mp.poll(t+201); check(mp.alert_active and mp.alert_kind=="AIR","bad-air alert from DO")
    mp.acknowledge(); P[17]=1
    smbus2.EEPROM_FAIL=1; mp.poll(t+202); mp.poll(t+202.6); check(mp.module=="air","one I2C glitch does not unplug")
    plug(1); mp.poll(t+203.2); mp.poll(t+203.8); check(mp.module=="air","EEPROM wins over ID pins"); plug(0)
    mp.eeprom.write_name("sound"); drain(mp)
    mp.poll(t+204.4); mp.poll(t+205.0); check(mp.module=="sound","EEPROM sound")
    P[17]=1; mp.poll(t+206); check(not mp.alert_active,"sound idle")
    mp._on_edge(); mp.poll(t+206.1); check(mp.alert_active and mp.alert_kind=="SOUND","short pulse caught by edge latch")
    mp.acknowledge()
    mp.eeprom.write_name("bogus"); mp.poll(t+207); mp.poll(t+207.6); check(mp.module is None,"unknown name = no module")
    mp.eeprom.write_name("rain"); mp.poll(t+208.2); mp.poll(t+208.8); smbus2.VOLTS[0]=0.33; mp.poll(t+209)
    check(mp.module=="rain" and abs(mp.value-0.9)<0.01,"rain wetness from AO (%r)"%mp.value)
    smbus2.EEPROM=None; mp.poll(t+210); mp.poll(t+211); mp.poll(t+212); mp.poll(t+213)
    check(mp.module is None and mp.eeprom_name is None,"EEPROM removed -> back to ID pins")
    # CLI
    import io, contextlib
    smbus2.EEPROM=[0xFF]*256
    buf=io.StringIO()
    with contextlib.redirect_stdout(buf):
        r1=w.module_id_tool(["x","--write-id","knock"]); r2=w.module_id_tool(["x","--read-id"]); r3=w.module_id_tool(["x","--write-id","nope"])
    check(r1==0 and r2==0 and r3==2 and "knock" in buf.getvalue() and "verified" in buf.getvalue(),"CLI write/read %r"%buf.getvalue())
    smbus2.EEPROM=None
    with contextlib.redirect_stdout(buf): r4=w.module_id_tool(["x","--write-id","knock"])
    check(r4==1,"CLI refuses without EEPROM")
print("PASS", ok, "checks")
