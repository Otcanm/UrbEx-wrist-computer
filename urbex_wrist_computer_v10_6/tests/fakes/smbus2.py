VOLTS={0:1.65}; PRESENT=True; EEPROM=None; EEPROM_FAIL=0; GATE=None   # GATE=(pin, on_level): ADC reads 0 V unless that pin is at on_level
ADS7830_ADDR=0x4B; LAST_ADS7830=None   # the fake ADS7830 answers here only
EEPROM2=None   # second port's adapter EEPROM (24C02 with A0 high = 0x51)
class SMBus:
    def __init__(s,n): s.cfg=0
    def write_i2c_block_data(s,addr,reg,data):
        if not PRESENT: raise OSError("no device")
        assert addr==0x48 and reg==1
        s.cfg=(data[0]<<8)|data[1]
    def write_byte_data(s,addr,reg,val):
        assert addr in (0x50,0x51)
        e=EEPROM if addr==0x50 else EEPROM2
        if e is None: raise OSError("no eeprom")
        e[reg]=val
    def read_i2c_block_data(s,addr,reg,n):
        global EEPROM_FAIL
        if addr in (0x50,0x51):
            e=EEPROM if addr==0x50 else EEPROM2
            if addr==0x50 and EEPROM_FAIL: EEPROM_FAIL-=1; raise OSError("glitch")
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
    def read_byte_data(s,addr,cmd):
        # ADS7830 (Freenove board at 0x4B): one command byte, one 8-bit result, full scale 3.3 V
        global LAST_ADS7830
        if not PRESENT or addr!=ADS7830_ADDR: raise OSError("no device")
        assert cmd&0x8C==0x84, hex(cmd)
        bits=(cmd>>4)&7; ch=((bits&3)<<1)|(bits>>2)   # undo the chip's interleaved channel order
        LAST_ADS7830=ch
        if GATE is not None:
            import gpiozero
            if gpiozero.PINS.get(GATE[0])!=GATE[1]: return 0
        return max(0,min(255,int(round(VOLTS.get(ch,0.0)/3.3*255))))
    def close(s): pass
