import sys, os, tempfile, runpy
os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),"fakes"))
import smbus2; smbus2.EEPROM=[0xFF]*256
for args in (["--read-id"],["--write-id","air"],["--read-id"],["--write-id"]):
    sys.argv=["prog"]+args
    try: runpy.run_path(sys.argv_path if False else os.environ["P"], run_name="__main__")
    except SystemExit as e: print("exit", e.code)
