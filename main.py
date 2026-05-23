import network
import ubinascii
import time
import json
import display_control as oled
import led_control as led
from umqtt.simple import MQTTClient

BROKER = "10.0.0.105"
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
    server=BROKER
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
            else:
                led.off()
            

client.set_callback(callback)

client.connect()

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
while True:
    client.check_msg()
    time.sleep(0.1)