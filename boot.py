import display_control as oled
import led_control as led
import battery_control as bat
import wifi_control as wifi


if not wifi.check_save():
    oled.configuration_required()
    wifi.enable_configuration()

if bat.is_charging():
    oled.charging()
    while bat.is_charging():
        led.charging()

oled.charge_level(bat.get_charge_level())
led.charge_level_blink(bat.get_charge_level())

oled.initialize()
led.off()
led.boot_step(0, True)

ap_found = wifi.activate()

if not ap_found:
    oled.set_network_wrong_ssid()
    led.boot_step(1, False)
    wifi.enable_configuration()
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
        wifi.enable_configuration()

