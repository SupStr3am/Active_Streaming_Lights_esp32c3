import neopixel
from machine import Pin
import time
from led_rainbow import NeoPixelRainbow

led = Pin(8, Pin.OUT)
led_strip = neopixel.NeoPixel(Pin(0, Pin.OUT),4)
red_pixel = (255,0,0)
green_pixel = (0,255,0)
blue_pixel = (0, 0, 255)
white_pixel = (255, 255, 255)
off_pixel = (0,0,0)
BLINKS = 4

def off():
    led.value(1)
    led_strip.fill(off_pixel)
    led_strip.write()

def red():
    led.value(0)
    led_strip.fill(red_pixel)
    led_strip.write()
    
def green():
    led.value(0)
    led_strip.fill(green_pixel)
    led_strip.write()

def blue():
    led.value(0)
    led_strip.fill(blue_pixel)
    led_strip.write()

def boot_step(step: int, ok: bool):
    color = white_pixel if ok else red_pixel
    led_strip.__setitem__(step, color)
    led_strip.write()
    
    if step == 3:
        time.sleep(1)
        
def charge_level(charge_level: int):
    charge_level = 55
    num_leds = int(charge_level / 25) if charge_level <= 90 else 4
    led_strip.fill(off_pixel)
    for i in range(0,num_leds):
        led_strip.__setitem__(i, green_pixel)
    led_strip.write()

def charge_level_blink(charge_level: int):
    num_leds = int(charge_level / 25) if charge_level <= 90 else 4
    led_strip.fill(off_pixel)
    
    for i in range(0, BLINKS):
        cycle = 1
        full = False
        while cycle >0:
            for i in range(0,num_leds):
                led_strip.__setitem__(i, (0, cycle, 0))
            led_strip.write()
            time.sleep(0.001)
            if cycle == 255:
                full = True
            cycle += 1 if not full else -1

def charging():
    led_strip.fill(off_pixel)
    led_strip.write()
    for i in range(0,4):
        for y in range(0,256):
            led_strip.__setitem__(i, (0,y,0))
            led_strip.write()
            time.sleep(0.001)
    for i in range(0,4):
        for y in range(0,256):
            led_strip.__setitem__(3-i, (0,255-y,0))
            led_strip.write()
            time.sleep(0.001)

def emergency_boot():
    led_strip.fill(off_pixel)
    led_strip.write()
    for i in range(0,4):
        for y in range(0,256):
            led_strip.__setitem__(i, (0,0,y))
            led_strip.write()
            time.sleep(0.001)
    for i in range(0,4):
        for y in range(0,256):
            led_strip.__setitem__(3-i, (0,0,255-y))
            led_strip.write()
            time.sleep(0.001)
        
def finished():
    rainbow = NeoPixelRainbow(led_strip, 1.0)
    start_time = time.time()
    cycle = 0
    while time.time() - start_time <= 30:
        rainbow.rainbowCycle(cycle)
        rainbow.write()
        cycle = (cycle + 1) & 255
