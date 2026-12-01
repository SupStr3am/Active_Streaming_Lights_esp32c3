import json
import socket
import network
import time
import ubinascii

wlan = network.WLAN(network.STA_IF)
ap = network.WLAN(network.AP_IF) 

ap_mac = ubinascii.hexlify(ap.config('mac')).decode()
AP_SSID = f"CamLight-{str(ap_mac)}"
AP_PASS = "12345678"

SSID = ""
PASSWORD = ""
MQTT_BROKER = ""

def check_save():
    global SSID, PASSWORD
    try:
        with open("WIFI.json","r") as f:
            data = json.loads(f.read())
        SSID = data["SSID"]
        PASSWORD = data["PASS"]
    except Exception:
        print("no saved WIFI data found!")
        return False
    
    print("found existing WIFI data!")
    return True

def save_WIFI():
    try:
        data = {}
        data["SSID"] = SSID
        data["PASS"] = PASSWORD
        with open("WIFI.json","w") as f:
            f.write(json.dumps(data))
    except Exception as ex:
        print(f"failed to save WIFI data! {ex}")
        return False
    
    print("saved WIFI data!")
    return True

def read_broker():
    global MQTT_BROKER
    try:
        with open("mqtt_broker.json","r") as f:
            data = json.loads(f.read())
        MQTT_BROKER = data["IP"]
    except Exception:
        print("no saved BROKER data found!")
    
    print("found existing BROKER data!")

def save_broker():
    try:
        data = {}
        data["IP"] = MQTT_BROKER
        with open("mqtt_broker.json","w") as f:
            f.write(json.dumps(data))
    except Exception as ex:
        print(f"failed to save BROKER data! {ex}")
    
    print("saved BROKER data!")

def activate():
    wlan.active(True)
    wlan.config(txpower=8.5) 

    print("MAC:", ubinascii.hexlify(wlan.config('mac')).decode())

    print("Scanning...")
    ap_found = False
    for ap in wlan.scan():
        ap = str(ap)
        print(ap)
        if SSID in ap:
            ap_found = True
    
    if not ap_found:
        print("Specified SSID not found!")
    return ap_found

def connect():
    print("Connecting...")
    wlan.connect(SSID, PASSWORD)

    for i in range(10):
        if wlan.isconnected():
            break
        time.sleep(1)

    if wlan.isconnected():
        print("Connected!")
        print(wlan.ifconfig())
    
    return (wlan.isconnected(), wlan.status(), wlan.ifconfig()[0])

def wifi_configuration_web_page():
  html = """\
<!DOCTYPE html>
<html>
<head>
    <title>WiFi Setup</title>
</head>
<style>
    body {
        font-family: Arial, sans-serif;
        font-size: 32px;
        margin: 20px;
        display: flex;
        flex-direction: column;
        align-items: center;
        align-content: center;
    }
    label {
        font-weight: bold;
    }
    input {
        width: stretch;
    }
    input[type="text"], input[type="password"] {
        padding: 8px;
        margin-top: 5px;
    }
    input[type="submit"] {
        padding: 10px 20px;
        background-color: #4CAF50;
        color: white;
        border: none;
        cursor: pointer;
    }
    input[type="submit"]:hover {
        background-color: #45a049;
    }
</style>
<body>
    <div>
        <h2>WiFi Configuration</h2>
        <form action="/save" method="get">
            <label>SSID:</label><br>
            <input type="text" name="ssid"><br><br>

            <label>Password:</label><br>
            <input type="password" name="password"><br><br>

            <input type="submit" value="Save">
        </form>
    </div>
</body>
</html>
"""
  return html

def enable_wifi_configuration():
    global SSID, PASSWORD
    
    server = socket.socket()
    
    ap.active(True)
    ap.config(essid=AP_SSID, password=AP_PASS, txpower=8.5)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    print(ap.status())
    addr = socket.getaddrinfo('0.0.0.0', 80)[0][-1]
    print(f"AP activated - {AP_SSID}")
    
    server.bind(addr)
    server.listen(1)

    print("WIFI Configuration web server running")

    
    while True:
        client, addr = server.accept()
        print("Client connected:", addr)
        request = client.recv(1024).decode()

        # -----------------------------
        # Very simple manual parsing
        # -----------------------------

        if "GET /save?" in request:
            try:
                start = request.find("GET /save?") + 10
                end = request.find(" HTTP")

                data = request[start:end]

                print("RAW:", data)

                parts = data.split("&")

                for part in parts:

                    if part.startswith("ssid="):
                        ssid = part[5:]

                    if part.startswith("password="):
                        password = part[9:]

                # Replace %20 with spaces
                SSID = ssid.replace("%20", " ")
                PASSWORD = password.replace("%20", " ")

                print(f"Recieved configuration - {SSID}:{PASSWORD}")
                if SSID and PASSWORD:
                    save_WIFI()
                break;
            except Exception as e:
                print("ERROR:", e)
                break;

        # -----------------------------
        # Send page
        # -----------------------------

        client.send('HTTP/1.0 200 OK\r\nContent-type: text/html\r\n\r\n')
        client.send(wifi_configuration_web_page())

        client.close()
    
    server.close()
    ap.active(False)
        
def broker_configuration_web_page():
  html = """\
<!DOCTYPE html>
<html>
<head>
    <title>MQTT Setup</title>
</head>
<style>
    body {
        font-family: Arial, sans-serif;
        font-size: 32px;
        margin: 20px;
        display: flex;
        flex-direction: column;
        align-items: center;
        align-content: center;
    }
    label {
        font-weight: bold;
    }
    input {
        width: stretch;
    }
    input[type="text"], input[type="password"] {
        padding: 8px;
        margin-top: 5px;
    }
    input[type="submit"] {
        padding: 10px 20px;
        background-color: #4CAF50;
        color: white;
        border: none;
        cursor: pointer;
    }
    input[type="submit"]:hover {
        background-color: #45a049;
    }
</style>
<body>
    <div>
        <h2>MQTT Configuration</h2>
        <form action="/save" method="get">
            <label>MQTT Broker:</label><br>
            <input type="text" name="broker"><br><br>
            <input type="submit" value="Save">
        </form>
    </div>
</body>
</html>
"""
  return html

def enable_broker_configuration():
    global MQTT_BROKER
    
    ap.active(True)
    ap.config(essid=AP_SSID, password=AP_PASS, txpower=8.5)
    print(ap.status())
    addr = socket.getaddrinfo('0.0.0.0', 80)[0][-1]
    print(f"AP activated - {AP_SSID}")
    
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(addr)
    server.listen(1)

    print("MQTT Configuration web server running")

    configured = False
    while not configured:
        client, addr = server.accept()
        print("Client connected:", addr)
        request = client.recv(1024).decode()

        # -----------------------------
        # Very simple manual parsing
        # -----------------------------

        if "GET /save?" in request:
            try:
                start = request.find("GET /save?") + 10
                end = request.find(" HTTP")

                data = request[start:end]
                print("RAW:", data)
                parts = data.split("&")

                for part in parts:
                    if part.startswith("broker="):
                        broker = part[7:]

                # Replace %20 with spaces
                MQTT_BROKER = broker.replace("%20", " ")
                print(f"Recieved MQTT configuration - [{MQTT_BROKER}]")
                if MQTT_BROKER:
                    save_broker()
                configured = True
            except Exception as e:
                print("ERROR:", e)
                configured = True

        # -----------------------------
        # Send page
        # -----------------------------

        client.send('HTTP/1.0 200 OK\r\nContent-type: text/html\r\n\r\n')
        client.send(broker_configuration_web_page())

        client.close()
    
    server.close()
    ap.active(False)
    print("Socket and AP closed!")
