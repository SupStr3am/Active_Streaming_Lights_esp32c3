# ESP32-C3 Camera Streaming Tally Lights Code

Link to 3D-Print Files and Instructions: 

## General 

This is the code for my DIY Camera Tally Lights.
The lights are working via MQTT, recieving signals to turn on / off the light.

### Setup
* MQTT broker needs to run (docker-compose)
* Python base station service needs to run
  * if it is run in the same docker compose you can leave the BROKER variable as is.
  * if not change the BROKER variable to the mqtt brokers ip / hostname
* Change the OBS script to fit how your OBS is used
  * to test the lights without obs or if you use it in a different way you can test the lights using this command:
  ```powershell
  \mosquitto_pub.exe -h YOUR_BROKER_IP -t "cam/1" -m '{\"state\":\"live\"}'
  ```
* Flash the ESP32
* start it up

### Workflow
* esp boots showing the power level (on display and led)
* esp tries to connect to wifi
  *  if there are wifi credentials in the file on the device it tries to connect to the saved wifi
  *  if there are no saved wifi credentials, the specified SSID is not available or the password is wrong the esp will open its own access point named CameraLight[MAC]. You can connect to this AP and go to the esps default ip **192.168.4.1** to very basically configure new credentials.
*  esp tries to connect to mqtt broker
  * if there is a mqtt broker ip in the file, the device tries to connect to this mqtt broker
  * if there is no saved file or the mqtt connect does time out, the esp will open its own access point named CameraLight[MAC]. You can connect to this AP and go to the esps default ip **192.168.4.1** to very basically configure new mqtt ip.
* esp registers to a mqtt topic with its own mac on which a python server responds with a client_id
  * if this is not possible because maybe the python server is not running, boot will fail
* esp shows its ip and client_id on the display. lights turn off
* esp publishes to its own topic
* esp waits for commands from the mqtt topic
  * commands can be "live" for red, "next" for green, "finished" for rainbow paradise or anything other ("off") to turn off

## Additional Files
These are configuration files that might be created on the esp to make initial configuration easier.

* WIFI.json
```json
{
  "SSID": "YOUR_WIFI_SSID",
  "PASS": "YOUR_WIFI_PASSWORD"
}
```

* mqtt_broker.json
```json
{
  "IP": "X.X.X.X"
}
```
