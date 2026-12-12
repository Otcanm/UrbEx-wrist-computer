ACTION_PRESSED="pressed"; ACTION_RELEASED="released"; ACTION_HELD="held"
import collections, time
class Ev:
    def __init__(s,d,a): s.direction=d; s.action=a
class Stick:
    script=collections.deque(); calls=0; limit=10**9
    def get_events(s):
        Stick.calls+=1
        if Stick.calls>Stick.limit: raise KeyboardInterrupt
        out=[]
        while Stick.script and Stick.script[0][0]<=Stick.calls:
            _,d,a=Stick.script.popleft(); out.append(Ev(d,a))
        return out
class SenseHat:
    last=None; letters=[]; history=[]; keep_history=False   # v10.6: history of set_pixels frames when keep_history
    def __init__(s): s.stick=Stick(); s.low_light=True
    def clear(s,*a):
        SenseHat.last=[(0,0,0)]*64
        if SenseHat.keep_history: SenseHat.history.append((time.time(), Stick.calls, list(SenseHat.last)))
    def set_rotation(s,r): pass
    def set_imu_config(s,*a): pass
    def set_pixels(s,p):
        assert len(p)==64 and all(len(c)==3 and all(0<=v<=255 for v in c) for c in p), p
        SenseHat.last=list(p)
        if SenseHat.keep_history: SenseHat.history.append((time.time(), Stick.calls, list(p)))
    def show_letter(s,ch,text_colour=None,back_colour=None): SenseHat.letters.append(ch)
    def show_message(s,*a,**k): pass
    def get_temperature(s): return 22.0
    def get_humidity(s): return 40.0
    def get_pressure(s): return 1013.0
    accel={"x":0,"y":0,"z":1.0}       # v10.6: tests may move the wrist
    def get_accelerometer_raw(s): return dict(SenseHat.accel)
    def get_compass_raw(s): return {"x":20,"y":0,"z":0}
    def get_compass(s): return 0.0
