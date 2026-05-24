import display_control as oled
import led_control as led
import battery_control as bat
import wifi_control as wifi
import boot_control as boot
import time

skip_charging = boot.read_charges()

if not wifi.check_save():
    oled.configuration_required()
    wifi.enable_wifi_configuration()

if not skip_charging:
    if bat.is_charging():
        oled.charging()
        boot.write_charging()
        while bat.is_charging():
            led.charging()
    
    oled.charge_level(bat.get_charge_level())
    led.charge_level_blink(bat.get_charge_level())
    boot.reset_charging()
else:
    oled.emergency_boot()
    led.emergency_boot()

oled.initialize()
led.off()
led.boot_step(0, True)

ap_found = wifi.activate()

if not ap_found:
    oled.set_network_wrong_ssid()
    led.boot_step(1, False)
    wifi.enable_wifi_configuration()
else:
    led.boot_step(1, True)
    connected, status, ip = wifi.connect()

    if connected:
        oled.set_network_connceted(ip.split('.')[3])
        led.boot_step(2, True)
    elif status == 202:
        print("Wrong Password!")
        oled.set_network_wrong_password()
        led.boot_step(2, False)
        wifi.enable_wifi_configuration()

