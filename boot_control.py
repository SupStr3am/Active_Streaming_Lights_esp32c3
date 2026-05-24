import time
import json

def reset_charging():
    data = {"boots": 0}
    try:
        with open("boot_log.json","w") as f:
            f.write(json.dumps(data))
    except Exception as ex:
        print(f"failed to write boot data: {ex}")
        
    print("reset boot data")

def read_charges():
    charging_boot_times = 0
    try:
        with open("boot_log.json","r") as f:
            charging_boot_times = json.loads(f.read())["boots"]
    except Exception as ex:
        print(f"failed to read boot data: {ex}")

    if charging_boot_times >= 2:
        print("Logged 3 boots while in charging - booting into emergency mode!")
        reset_charging()
        return True
    
    return False

def write_charging():
    charging_boot_times = 0
    try:
        with open("boot_log.json","r") as f:
            charging_boot_times = json.loads(f.read())["boots"]
    except Exception as ex:
        print(f"failed to read boot data: {ex}")
    
    charging_boot_times += 1
    data = {"boots": charging_boot_times}
    
    try:
        with open("boot_log.json","w") as f:
            f.write(json.dumps(data))
    except Exception as ex:
        print(f"failed to write boot data: {ex}")