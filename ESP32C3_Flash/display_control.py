import ssd1306
import machine

i2c = machine.SoftI2C(scl=machine.Pin(6), sda=machine.Pin(5))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)
_ip = ""
_client_id = ""

def initialize():
    oled.fill(0)
    oled.text("CAM Light", 27, 24)
    oled.text("cam: xx", 27, 34)
    oled.text("", 27, 44)
    oled.text("  init...", 27, 56)
    oled.show()

def set_network_connceted(ip):
    global _ip
    _ip = ip
    oled.fill_rect(27,44,101,19,0)
    oled.text("", 27, 44)
    oled.text(f"ip:  .{ip}", 27, 56)
    oled.show()

def set_network_wrong_ssid():
    oled.fill_rect(27,44,101,19,0)
    oled.text("wrong", 27, 44)
    oled.text("     ssid", 27, 56)
    oled.show()

def set_network_wrong_password():
    oled.fill_rect(27,44,101,19,0)
    oled.text("wrong", 27, 44)
    oled.text(" password", 27, 56)
    oled.show()

def set_client_id(client_id):
    global _client_id
    _client_id = client_id
    oled.fill_rect(27,34,101,9,0)
    oled.text(f"cam: {client_id}", 27, 34)
    oled.show()
    
def charging():
    oled.fill(0)
    oled.text("charging", 27, 34)
    oled.show()
    
def charge_level(charge_level: int):
    blanks = 0
    if charge_level < 100:
        blanks = 1
    if charge_level < 10:
        blanks = 2
    
    oled.fill(0)
    oled.text(f"  {" "*blanks}{charge_level}%", 27, 34)
    oled.show()

def configuration_required():
    oled.fill(0)
    oled.text("CAM Light", 27, 24)
    oled.text("config", 27, 44)
    oled.text(" required", 27, 56)
    oled.show()

def emergency_boot():
    oled.fill(0)
    oled.text("boot...", 27, 24)
    oled.text("emergency", 27, 44)
    oled.text("     mode", 27, 56)
    oled.show()

def reset():
    oled.fill(0)
    oled.text("CAM Light", 27, 24)
    oled.text(f"cam: {_client_id}", 27, 34)
    oled.text("", 27, 44)
    oled.text(f"ip:  .{_ip}", 27, 56)
    oled.show()

def text(text: str):
    oled.fill(0)
    oled.text(text, 27, 24)
    oled.show()