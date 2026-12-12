VOLTS={0:1.65}; PRESENT=True; EEPROM=None; EEPROM_FAIL=0; GATE=None
# TCA9548A fake: MUX=True makes 0x70 answer; MUX_EEPROMS[channel] is the EEPROM behind each channel
MUX=False; MUX_EEPROMS={}; MUX_STATE={'mask':0}; MUX_WRITES=[]   # GATE=(pin, on_level): ADC reads 0 V unless that pin is at on_level
class SMBus:
    def __init__(s,n): s.cfg=0
    def write_i2c_block_data(s,addr,reg,data):
        if not PRESENT: raise OSError("no device")
        assert addr==0x48 and reg==1
        s.cfg=(data[0]<<8)|data[1]
    def write_byte(s,addr,val):
        if addr!=0x70 or not MUX: raise OSError("no mux")
        MUX_STATE['mask']=val; MUX_WRITES.append(val)
    def _eeprom(s):
        if not MUX: return EEPROM
        m=MUX_STATE['mask']
        chans=[c for c in range(8) if m>>c&1]
        return MUX_EEPROMS.get(chans[0]) if len(chans)==1 else None
    def write_byte_data(s,addr,reg,val):
        assert addr==0x50
        e=s._eeprom()
        if e is None: raise OSError("no eeprom")
        e[reg]=val
    def read_i2c_block_data(s,addr,reg,n):
        global EEPROM_FAIL
        if addr==0x50:
            if EEPROM_FAIL: EEPROM_FAIL-=1; raise OSError("glitch")
            e=s._eeprom()
            if e is None: raise OSError("no eeprom")
            return [e[reg+i] for i in range(n)]
        if not PRESENT: raise OSError("no device")
        if reg==1: return [0x80|((s.cfg>>8)&0x7f), s.cfg&0xff]
        ch=((s.cfg>>12)&7)-4
        if GATE is not None:
            import gpiozero
            if gpiozero.PINS.get(GATE[0])!=GATE[1]: return [0,0]
        raw=int(round(VOLTS.get(ch,0.0)/4.096*32768)); raw=max(-32768,min(32767,raw))&0xffff
        return [raw>>8, raw&0xff]
    def close(s): pass
