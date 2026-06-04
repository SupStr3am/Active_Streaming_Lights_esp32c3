import json
from paho.mqtt import client as mqtt

BROKER = "mqtt5"

devices = {}
next_id = 1

client = mqtt.Client()

def on_message(client, userdata, msg):
    global next_id

    topic = msg.topic
    payload = json.loads(msg.payload)

    if topic == "register":

        mac = payload["mac"]

        if mac not in devices:
            devices[mac] = next_id
            next_id += 1

        device_id = devices[mac]

        response_topic = f"register/{mac}"

        response = {
            "client_id": device_id,
            "topic": f"cam/{device_id}"
        }

        client.publish(
            response_topic,
            json.dumps(response)
        )

client.on_message = on_message

client.connect(BROKER)

client.subscribe("register")

client.loop_forever()