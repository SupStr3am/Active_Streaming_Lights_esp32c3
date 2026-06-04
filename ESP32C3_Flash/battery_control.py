from machine import ADC
from machine import Pin
import time

voltage_meter = ADC(Pin(3))
voltage_meter.atten(ADC.ATTN_11DB)
SCALE_FACTOR = 1.48658192090
FULL = 4.2
LOW = 3.7

def get_voltage():
    voltage = 0
    for i in range(0,10):
        voltage += (voltage_meter.read() / 65535) * 3.3 * 2 * 10 * SCALE_FACTOR
        time.sleep(0.001)
    voltage /= 10
    voltage = round(voltage,3)
    return voltage

def is_charging():
    if get_voltage() > FULL + 0.2:
        return True
    return False

def get_charge_level():
    voltage = get_voltage()
    charge = int(round((voltage - LOW) / (FULL - LOW) * 100, 0))
    if charge > 100:
        charge = 100
    elif charge < 0:
        charge = 0
    
    return charge
    