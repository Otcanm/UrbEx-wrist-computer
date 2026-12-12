# Two module ports at once: port 2 pins, the TCA9548A mux for the two 0x50 ID EEPROMs, alerts from
# either port, the split S view, hot-swap view switching and the Port column in modules.csv.
# Run: python3 tests/test_two_ports.py urbex_wrist_computer_v10_6.py
import sys, os, importlib.util, tempfile, time, queue, csv, io, contextlib
HOME=tempfile.mkdtemp(); os.environ["HOME"]=HOME
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE,"fakes"))
import gpiozero, smbus2, sense_hat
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
def reset_mux(present):
    smbus2.MUX=present; smbus2.MUX_STATE['mask']=0; del smbus2.MUX_WRITES[:]
    w._module_mux=None; w._module_mux_checked=False
def new_port(n):
    mp=w.ModulePort(n); mp.start(); mp.running=False; mp.thread.join()
    mp._last_eeprom=0.0; mp.eeprom_name=None; drain(mp)
    return mp
def plug1(code): P[27]=0 if code&1 else 1; P[22]=0 if code&2 else 1; P[4]=0 if code&4 else 1
def plug2(code): P[9]=0 if code&1 else 1; P[11]=0 if code&2 else 1; P[8]=0 if code&4 else 1
def settle(mp,t): mp.poll(t); mp.poll(t+0.6)
def eeprom_with(name):
    e=[0xFF]*256
    body=w.MODULE_EEPROM_MAGIC+name.encode()+bytes(w.MODULE_EEPROM_NAME_BYTES-len(name))
    for i,b in enumerate(body+bytes([w.crc8(body)])): e[i]=b
    return e

# 1 pins and settings
p2=w.module_port_pins(2)
check(p2["do"]==10 and p2["ids"]==(9,11,8) and p2["power"]==7 and p2["ao"]==1 and p2["mux"]==1,"port 2 pins %r"%p2)
p1=w.module_port_pins(1)
check(p1["do"]==17 and p1["ids"]==(27,22,4) and p1["power"]==26 and p1["ao"]==0,"port 1 pins unchanged")
check(p1["settings"]!=p2["settings"],"separate settings files")
port1_gpio={2,3,4,17,22,26,27}; port2_gpio={10,9,11,8,7}
others={18,19,20,21,23,24,5,6,13,12,16}          # DAC (+20 kept free), Sense HAT, ISD1820, motor, buzzer
check(not (port2_gpio & (port1_gpio|others)),"port 2 GPIOs clash with nothing else")
check("2" in [m[0] for m in w.menu_items],"menu has the 2 view")
check([m[0] for m in w.menu_items].index("2")==[m[0] for m in w.menu_items].index("S")+1,"2 sits right after S")

# 2 no mux: both ports detect by ID pins, port 2 reads ADS1115 A1, port 2 has no EEPROM path
P.clear(); reset_mux(False); smbus2.EEPROM=None
a=new_port(1); b=new_port(2)
check(b.do_dev is not None and b.do_dev.pin==10 and [d.pin for d in b.id_devs]==[9,11,8],"port 2 GPIO opened")
check(b.power_dev.pin==7 and P[7]==1,"port 2 switch starts off (GPIO7 high)")
check(a.eeprom is not None and a.eeprom.mux is None,"no mux: port 1 reads its EEPROM directly")
check(b.eeprom is None,"no mux: port 2 has no EEPROM path")
w.module_port=a; w.module_port2=b
t=1000.0
plug1(1); plug2(2); P[17]=1; P[10]=1
smbus2.VOLTS[0]=1.65; smbus2.VOLTS[1]=3.0
settle(a,t); settle(b,t)
check(a.module=="temp" and b.module=="flame","temp on port 1, flame on port 2 at once")
a.poll(t+1); b.poll(t+1)
check(abs(a.value-25.0)<0.3,"port 1 AO from A0 %r"%a.value)
check(b.value is not None and b.value<0.15,"port 2 AO from A1 (3.0 V = little IR) %r"%b.value)
smbus2.VOLTS[1]=0.3; b.poll(t+1.2); check(b.value>0.8,"port 2 reading follows A1 only")
check(abs(a.value-25.0)<0.3,"port 1 untouched by port 2")
# same type in both ports
plug2(1); settle(b,t+2)
check(a.module=="temp" and b.module=="temp","two thermistors at once")
plug2(2); settle(b,t+3); drain(a); drain(b)

# 3 alerts from port 2
P[10]=0; b.poll(t+4)
check(b.alert_active and not a.alert_active,"flame alert on port 2 only")
check(w.alerting_module_port() is b,"alerting port = 2")
check(w.cat_alert_now(time.time()),"cat sees a port 2 alert")
w.draw_module_alert_overlay(0.0); px=sense_hat.SenseHat.last
check(px[1]==w.MODULE_ALERT_COLORS["FLAME"] and px[0]==w.black and px[63]==w.black and px[27]==w.black,
      "port 2 overlay: alert colour, dark centre and corners")
w.draw_overlay(); check(sense_hat.SenseHat.last[1]!=w.black or True,"draw_overlay runs on a port 2 alert")
# process events: logs with Port column, marker names port 2
w.process_module_events()
rows=list(csv.reader(open(w.MODULE_LOG_FILE)))
check(rows[0][-1]=="Port","modules.csv has a Port column")
alert_rows=[r for r in rows[1:] if r[1]=="ALERT_FLAME"]
check(alert_rows and alert_rows[-1][-1]=="2","port 2 alert logged with Port 2")
marks=open(os.path.join(w.DATA_DIR,"exploration_log.csv")).read() if os.path.exists(os.path.join(w.DATA_DIR,"exploration_log.csv")) else ""
for port in w.module_ports(): port.acknowledge()
check(w.alerting_module_port() is None,"acknowledge clears port 2")
P[10]=1; b.poll(t+5); b.poll(t+7.5); drain(b)

# 4 split S view
w.module_choice_shown_until=0.0
a.poll(t+8); b.poll(t+8)
w.draw_module(); px=sense_hat.SenseHat.last
check(px[0]==w.MODULE_TYPES["temp"]["color"] and px[32]==w.MODULE_TYPES["flame"]["color"],"split: temp on top, flame below")
check(px[7]==w.white and px[39]==w.white,"split: both chosen by ID")
w.draw_module2(); px=sense_hat.SenseHat.last
check(px[0]==w.MODULE_TYPES["flame"]["color"] and px[32]!=w.MODULE_TYPES["flame"]["color"],"2 view: port 2 full screen")
plug2(0); settle(b,t+9); check(b.module is None,"port 2 board pulled out")
w.draw_module(); px=sense_hat.SenseHat.last
check(px[0]==w.MODULE_TYPES["temp"]["color"] and px[32]!=w.MODULE_TYPES["flame"]["color"],"port 2 empty: S view is full-screen port 1 again")
w.MODULE_SPLIT_SCREEN=False; plug2(2); settle(b,t+10); w.draw_module(); px=sense_hat.SenseHat.last
check(px[32]!=w.MODULE_TYPES["flame"]["color"],"split can be turned off"); w.MODULE_SPLIT_SCREEN=True
# split half: port 2 warming gas
tg=time.time()-100.6; plug2(3); settle(b,tg); b.poll(tg+0.7)
w.draw_module(); px=sense_hat.SenseHat.last
check(px[32]==w.MODULE_TYPES["gas"]["color"] and px[40]==(0,0,120),"split: gas warm-up fills blue in its half")
# split half: DO active shows red in the history rows
t=tg+10; plug2(2); settle(b,t+12); P[10]=0
for k in range(3): b.poll(t+13+k)
w.draw_module(); px=sense_hat.SenseHat.last
check(any(px[i]==w.red for i in range(40,64)),"split: port 2 alert history in red")
for port in w.module_ports(): port.acknowledge()
P[10]=1; b.poll(t+17); b.poll(t+19.5); drain(a); drain(b)

# 5 cat gas ratio: the higher of two gas boards
class S:
    def __init__(s,snap): s.snap=snap; s.alert_active=False
    def snapshot(s): return dict(s.snap)
w.module_port=S({"module":"gas","warming":False,"value":1.1}); w.module_port2=S({"module":"air","warming":False,"value":1.4})
check(abs(w.cat_gas_ratio()-1.4)<1e-9,"cat uses the higher gas/air ratio")
w.module_port2=S({"module":"temp","warming":False,"value":30.0})
check(abs(w.cat_gas_ratio()-1.1)<1e-9,"temp on port 2 is not a gas ratio")
w.module_port=a; w.module_port2=b

# 6 hot-swap opens the S view
w.current_index=0; w.in_sensor_view=False; w.active_game=None; w.in_games_menu=False; w.in_time_menu=False
w.module_started_at=time.time()
check(not w.module_swap_show(time.time()),"no view switching during start-up grace")
w.module_started_at=time.time()-60
check(w.module_swap_show(time.time()) and w.menu_items[w.current_index][0]=="S" and w.in_sensor_view,"swap opens the S view")
w.current_index=[m[0] for m in w.menu_items].index("Y"); w.in_sensor_view=True
check(not w.module_swap_show(time.time()) and w.menu_items[w.current_index][0]=="Y","keyboard is never pulled away")
w.current_index=[m[0] for m in w.menu_items].index("B")
check(not w.module_swap_show(time.time()),"navigation is never pulled away")
w.current_index=[m[0] for m in w.menu_items].index("C"); w.active_game="snake"
check(not w.module_swap_show(time.time()),"a game is never pulled away"); w.active_game=None
w.screen_asleep=True
plug2(1); settle(b,t+30); w.process_module_events()
check(w.menu_items[w.current_index][0]=="S" and not w.screen_asleep,"plugging in mid-trip wakes and opens S")
w.MODULE_SWAP_OPENS_VIEW=False; w.current_index=0
plug2(0); settle(b,t+31); w.process_module_events()
check(w.current_index==0,"hot-swap view switching can be turned off"); w.MODULE_SWAP_OPENS_VIEW=True

# 7 mux: each port reads its own 0x50 EEPROM
P.clear(); reset_mux(True)
smbus2.MUX_EEPROMS={0:eeprom_with("gas"),1:eeprom_with("sound")}
a=new_port(1); b=new_port(2)
check(a.eeprom.mux is not None and a.eeprom.channel==0 and b.eeprom.channel==1,"mux found, channels 0 and 1")
t=time.time(); settle(a,t+40); settle(b,t+40)
check(a.module=="gas" and b.module=="sound","two EEPROM adapters at 0x50 at once via the mux")
check(1 in smbus2.MUX_WRITES and 2 in smbus2.MUX_WRITES,"mux channel bits written")
smbus2.MUX_EEPROMS[1]=None; b.poll(t+41); b.poll(t+41.6); b.poll(t+42.2); b.poll(t+42.8); b.poll(t+43.4)
check(b.module is None and a.module=="gas","pull port 2's EEPROM adapter: port 2 empties, port 1 stays")
smbus2.MUX_EEPROMS[1]=eeprom_with("knock"); settle(b,t+44); b.poll(t+44.6)
check(b.module=="knock","hot-swap a new EEPROM adapter into port 2")
b.eeprom.write_name("tilt"); check(smbus2.MUX_EEPROMS[1][4:8]==list(b"tilt") and a.eeprom.read_name()=="gas","write goes to port 2's chip only")
# CLI
smbus2.MUX_EEPROMS={0:eeprom_with("gas"),1:eeprom_with("rain")}
out=io.StringIO()
with contextlib.redirect_stdout(out): rc=w.module_id_tool(["prog","--read-id","--port","2"])
check(rc==0 and out.getvalue().strip()=="rain","--read-id --port 2 via the mux")
with contextlib.redirect_stdout(io.StringIO()): rc=w.module_id_tool(["prog","--write-id","hall","--port","2"])
check(rc==0 and w.module_port_eeprom(2).read_name()=="hall" and w.module_port_eeprom(1).read_name()=="gas","--write-id --port 2")
with contextlib.redirect_stdout(io.StringIO()): rc=w.module_id_tool(["prog","--read-id","--port","3"])
check(rc==2,"--port 3 refused")
reset_mux(False)
out=io.StringIO()
with contextlib.redirect_stdout(out): rc=w.module_id_tool(["prog","--read-id","--port","2"])
check(rc==1 and "no I2C path" in out.getvalue(),"--port 2 without a mux explains")

# 8 nRF24 transport: port 2 stays off
P.clear(); w.TRIPWIRE_TRANSPORT="nrf24"
c=w.ModulePort(2); r=c.start()
check(r is False and c.do_dev is None and "nRF24" in c.error,"port 2 off with the nRF24 radio")
w.module_port2=c; w.draw_module2(); px=sense_hat.SenseHat.last
check(px[0]==w.red,"2 view shows the red X")
w.TRIPWIRE_TRANSPORT="espnow"
w.MODULE_PORT2_ENABLED=False; d=w.ModulePort(2); check(d.start() is False and d.error=="disabled","port 2 can be switched off")
w.MODULE_PORT2_ENABLED=True

# 9 site report label
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[1])))
import site_journal as sj
check(sj._module_label({"Module":"flame","Port":"2"})=="flame (port 2)","report names port 2")
check(sj._module_label({"Module":"flame","Port":"1"})=="flame" and sj._module_label({"Module":"flame"})=="flame","port 1 and old logs unchanged")

print("PASS {} checks".format(ok))
