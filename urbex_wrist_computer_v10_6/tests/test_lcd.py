# Second screen (16x2 I2C LCD, urbex_lcd.py): the driver against a fake PCF8574 + HD44780, menu names,
# every view's text, alarm priority, backlight, unplug / replug, address search and bus clashes.
# Run: python3 tests/test_lcd.py urbex_wrist_computer_v10_6.py
import sys, os, importlib.util, tempfile, time
HOME=tempfile.mkdtemp(); os.environ["HOME"]=HOME
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE,"fakes"))
import gpiozero, smbus2, sense_hat
import modules_switch; sys.argv[1] = modules_switch.with_modules(sys.argv[1])   # modules are off for now: test them switched on
spec=importlib.util.spec_from_file_location("w", sys.argv[1]); w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
L=w.urbex_lcd
assert L is not None, "urbex_lcd.py did not load"
ok=0
def check(c,msg):
    global ok
    assert c,msg; ok+=1
errors=[]
w.log_error=lambda text: errors.append(text)

# 1 text helpers
check(L.fit("hello")=="hello"+" "*11 and len(L.fit("x"*40))==16,"fit pads and cuts to 16")
check(L.fit("23\xb0C")[2]==L.DEGREE,"degree sign mapped to the LCD's own")
check(L.fit("☃")[0]=="?","characters the LCD lacks become ?")
check(L.two_sides("Temperature", L.ICON_BELL)=="Temperature    "+L.ICON_BELL,"icons pinned right")
check(L.mmss(65)=="1:05" and L.mmss(3725)=="1:02:05","mm:ss and h:mm:ss")
check(L.compass_point(0)=="N" and L.compass_point(91)=="E" and L.compass_point(350)=="N","compass points")

# 2 I2C address: never clashes with the other chips on the bus
bus_devices={0x1C,0x1E,0x46,0x5C,0x5F,0x6A,0x29,   # Sense HAT IMU/mag, ATtiny, pressure, humidity, (v2) colour
             0x48,0x49,0x4A,0x4B,0x4C,0x4D,          # ADS7830 (0x4B, tries 0x48-0x4A), DAC
             0x50,0x51}                             # ID EEPROMs (off by default)
check(not (set(L.LCD_ADDRESSES) & bus_devices),"LCD search range clashes with nothing")
check(L.LCD_ADDRESSES[:2]==(0x27,0x3F),"0x27 / 0x3F tried first")

# 3 the main program's state
w.checkin=w.CheckInTimer(os.path.join(HOME,"ci.json")); w.mandown=w.ManDownMonitor(os.path.join(HOME,"md.json"))
w.tripwire=w.TripwireLink()
class Port:
    def __init__(s,n,module=None,value=None,alert=False):
        s.n=n; s.module=module; s.value=value; s.alert_active=alert
    def snapshot(s): return {"port":s.n,"module":s.module,"value":s.value,"do_active":None}
w.module_port=Port(1); w.module_port2=Port(2)

# 4 driver against the fake LCD
smbus2.LCD=smbus2.FakeLcd(0x27)
scr=L.SecondScreen(vars(w), open_bus=lambda: smbus2.SMBus(1), start=False)
w.in_sensor_view=False; w.in_time_menu=False; w.in_games_menu=False
w.current_index=[m[0] for m in w.menu_items].index("T")
t=1000.0
def show(now):
    scr.update(now); return scr.worker.step(now)
check(show(t),"LCD found and written")
lcd=smbus2.LCD
check(scr.worker.address==0x27,"found at 0x27")
check(lcd.line(0).startswith("Menu "+L.RIGHT_ARROW+" T") and lcd.line(1)==L.fit("Temperature"),"menu shows the letter's name: %r %r"%(lcd.line(0),lcd.line(1)))
check(lcd.backlight,"backlight on")
check(lcd.cgram[0:8]==L.CUSTOM_CHARS[0] and lcd.cgram[8:16]==L.CUSTOM_CHARS[1],"custom icons loaded")

# 5 only changed characters are rewritten
before=lcd.bytes
w.current_index=[m[0] for m in w.menu_items].index("H")
show(t+1)
check(lcd.line(0).startswith("Menu "+L.RIGHT_ARROW+" H") and lcd.line(1)==L.fit("Humidity"),"menu moved to H")
small=lcd.bytes-before
before=lcd.bytes; show(t+2)
check(lcd.bytes==before,"no change = no I2C traffic")
check(small < 16*2*6,"a menu step rewrites less than a full screen (%d bytes)"%small)

# 5b every menu name fits on the bottom line
for names in (L.VIEW_NAMES.values(), [m[2] for m in w.TIME_TOOL_ITEMS], [m[2] for m in w.GAME_MENU_ITEMS]):
    for name in names: check(len(name)<=16,"%r fits"%name)
check(all(m[0] in L.VIEW_NAMES for m in w.menu_items),"every menu letter has a name")

# 6 every view has text, and none of them raises
w.in_sensor_view=True
w.last_accel=(0.0,0.0,1.0)
w.keyboard_text=[(c,(1,1,1)) for c in "HELLO\nWORLD THIS IS LONG"]
for i,(letter,_,_) in enumerate(w.menu_items):
    w.current_index=i
    title,detail=L.view_lines(L._Live(vars(w)),letter,t)
    check(isinstance(title,str) and title,"view %s has a title"%letter)
    l1,l2,alarm=L.screen_lines(L._Live(vars(w)),t)
    check(len(l1)==16 and len(l2)==16 and not alarm,"view %s fits"%letter)
w.current_index=[m[0] for m in w.menu_items].index("T")
show(t+3)
check(lcd.line(0).startswith("Temperature") and (L.DEGREE+"C") in lcd.line(1),"T view: %r"%lcd.line(1))
w.current_index=[m[0] for m in w.menu_items].index("Y")
l1,l2,_=L.screen_lines(L._Live(vars(w)),t)
check(l2.rstrip().endswith("IS LONG_") and "HELLO/WORLD" in l1.rstrip()+l2,"Y view shows the typed text: %r %r"%(l1,l2))
w.current_index=[m[0] for m in w.menu_items].index("S")
w.module_port=Port(1,"gas",1.23)
l1,l2,_=L.screen_lines(L._Live(vars(w)),t)
check(l1.startswith("P1 Gas") and "1.23x" in l2,"S view: %r %r"%(l1,l2))
w.module_port2=Port(2,"temp",31.5)
l1,l2,_=L.screen_lines(L._Live(vars(w)),t)
check("temp" in l1 and "31.5" in l2,"split S view names both ports: %r %r"%(l1,l2))
w.module_port2=Port(2)

# 7 status icons: check-in running, man-down armed
w.current_index=[m[0] for m in w.menu_items].index("T")
w.checkin.start(t) if hasattr(w.checkin,"start") else None
w.mandown.arm(t)
l1,_,_=L.screen_lines(L._Live(vars(w)),t)
check(l1.endswith(L.ICON_CLOCK+L.ICON_PERSON),"clock + person icons: %r"%l1)

# 8 alarms take over in the matrix's order, and the backlight blinks
w.mandown.state=w.ManDownMonitor.ALARM
l1,l2,alarm=L.screen_lines(L._Live(vars(w)),t)
check(alarm and "MAN DOWN" in l1,"man-down alarm owns the LCD")
w.tripwire.alarm_active=True; w.tripwire.alarm_kind="TRIP"
l1,_,_=L.screen_lines(L._Live(vars(w)),t)
check("MAN DOWN" in l1,"man-down beats the tripwire")
w.mandown.state=w.ManDownMonitor.WATCHING
l1,l2,alarm=L.screen_lines(L._Live(vars(w)),t)
check(alarm and "TRIPWIRE" in l1,"then the tripwire: %r"%l1)
w.tripwire.alarm_active=False
w.module_port=Port(1,"gas",2.0,alert=True)
l1,l2,alarm=L.screen_lines(L._Live(vars(w)),t)
check(alarm and l1.startswith("!! P1 GAS !!") and "2.00x" in l2,"module alert: %r %r"%(l1,l2))
lights=set()
for k in range(4):
    show(t+10+k*0.5); lights.add(lcd.backlight)
check(lights=={True,False},"backlight blinks during an alarm")
w.module_port=Port(1)

# 9 the backlight follows the matrix's sleep
w.screen_asleep=True; show(t+20)
check(not lcd.backlight and lcd.line(0).startswith("Temperature"),"matrix asleep: backlight off, text kept")
w.screen_asleep=False; show(t+21)
check(lcd.backlight,"awake again: backlight on")

# 10 unplug and plug back in
lcd.fail=True
check(not show(t+21+L.LCD_PROBE_SECONDS) and scr.worker.lcd is None,"unplugged: let go, no exception")
check(any("lost" in e for e in errors),"loss logged")
lcd.fail=False
check(not show(t+23),"waits before looking again")
smbus2.LCD=smbus2.FakeLcd(0x27); lcd=smbus2.LCD
check(show(t+23+L.LCD_RETRY_SECONDS) and lcd.line(0).startswith("Temperature"),"plugged back in: found and redrawn")

# 11 a PCF8574A backpack at 0x3F, and no LCD at all
smbus2.LCD=smbus2.FakeLcd(0x3F)
s2=L.SecondScreen(vars(w), open_bus=lambda: smbus2.SMBus(1), start=False)
s2.update(t); check(s2.worker.step(t) and s2.worker.address==0x3F,"0x3F found")
smbus2.LCD=None
s3=L.SecondScreen(vars(w), open_bus=lambda: smbus2.SMBus(1), start=False)
s3.update(t); check(not s3.worker.step(t),"no LCD: nothing happens")

# 12 the background thread writes without the main loop waiting
smbus2.LCD=smbus2.FakeLcd(0x27); lcd=smbus2.LCD
s4=L.SecondScreen(vars(w), open_bus=lambda: smbus2.SMBus(1), start=True)
t0=time.time(); s4.update(); took=time.time()-t0
deadline=time.time()+3
while time.time()<deadline and not lcd.line(0).strip(): time.sleep(0.05)
check(lcd.line(0).startswith("Temperature"),"thread wrote the LCD")
check(took<0.05,"update() returns at once (%.3f s)"%took)
s4.goodbye()
check(lcd.line(0).startswith("Shutting down") and not lcd.backlight,"shutdown message, backlight off")

# 13 never presses anything: no acknowledge / press methods called
src=open(L.__file__).read()
check(".acknowledge(" not in src and ".press(" not in src and "safety_press" not in src,"the LCD code never answers an alarm")
print("test_lcd: %d checks OK"%ok)
