import network
import ubinascii
import time
import json
import display_control as oled
import led_control as led
import wifi_control as wifi
from umqtt.simple import MQTTClient

wifi.read_broker()
wlan = network.WLAN(network.STA_IF)

# --------------------
# DEVICE ID
# --------------------

mac = ubinascii.hexlify(
    network.WLAN().config('mac')
).decode()

print("MAC:", mac)

# --------------------
# MQTT
# --------------------

client = MQTTClient(
    client_id=mac,
    server=wifi.MQTT_BROKER
)

assigned_topic = None

def callback(topic, msg):
    global assigned_topic

    topic = topic.decode()
    msg = msg.decode()

    print("RX:", topic, msg)

    data = json.loads(msg)

    # registration response
    if topic == "register/" + mac:
        assigned_topic = data["topic"]
        client.subscribe(assigned_topic)
        print("Subscribed:", assigned_topic)
        
        client_id = data["client_id"]
        oled.set_client_id(client_id)
        led.boot_step(3, True)
        
        led.off()

    else:
        print("Device command:", data)
        if topic == assigned_topic:
            state = data["state"]
            print(f"Set state to {state}")
            if state == "live":
                led.red()
            elif state == "next":
                led.green()
            elif state == "finished":
                led.finished()
            else:
                led.off()
            

client.set_callback(callback)

connected = False
while not connected:
    try:
        print(f"Trying to connect to: {wifi.MQTT_BROKER}")
        client.connect()
        connected = True
        oled.reset()
    except Exception:
        print(f"No response from BROKER[{wifi.MQTT_BROKER}] - enabeling Broker configuration")
        oled.configuration_required()
        led.blue()
        wifi.enable_broker_configuration()
        led.off()

# listen for registration response
client.subscribe("register/" + mac)

# send registration request
client.publish(
    "register",
    json.dumps({
        "mac": mac
    })
)

# main loop
boot_time = time.time()
while True:
    client.check_msg()
    time.sleep(0.1)