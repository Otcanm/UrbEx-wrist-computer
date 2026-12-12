PINS={}   # pin -> logic level (0/1) as seen on the wire
class DigitalInputDevice:
    def __init__(s,pin,pull_up=False):
        s.pin=pin; s.pull_up=pull_up
        PINS.setdefault(pin, 1 if pull_up else 0)
    @property
    def value(s):
        lvl=PINS[s.pin]
        return (1-lvl) if s.pull_up else lvl
    def close(s): pass
LOG=[]
class OutputDevice:
    def __init__(s,pin,active_high=True,initial_value=False):
        s.pin=pin; s.ah=active_high; s._set(initial_value)
    def _set(s,v):
        s.state=1 if v else 0; PINS[s.pin]=(s.state if s.ah else 1-s.state); LOG.append((s.pin,s.state))
    def on(s): s._set(True)
    def off(s): s._set(False)
    def close(s): pass
