import obspython as obs
import paho.mqtt.client as mqtt
import json
import re

# Script properties
MQTT_BROKER = "1.1.1.1" # Change
LISTENING_SCENES = "XXXXX,XXXXX" # Change
LIVE_SCENE = "XXXXX" # Change
mqtt_client = None
active_sources = set()
timer_enabled = False
last_active_scene = None
all_cams = set()

stream_finished = False
record_finished = False

def script_properties():
    props = obs.obs_properties_create()
    obs.obs_properties_add_text(props, "mqtt_broker", "MQTT Broker IP", obs.OBS_TEXT_DEFAULT)
    obs.obs_properties_add_text(props, "listening_scenes", "Listening Scenes (comma-separated)", obs.OBS_TEXT_DEFAULT)
    obs.obs_properties_add_text(props, "live_scene", "Live Scene Name", obs.OBS_TEXT_DEFAULT)
    return props

def is_valid_ip(ip_string):
    """Validate if string is a valid IP address"""
    ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if not re.match(ip_pattern, ip_string):
        return False
    parts = ip_string.split('.')
    return all(0 <= int(part) <= 255 for part in parts)

def script_update(settings):
    global MQTT_BROKER, LISTENING_SCENES, LIVE_SCENE, mqtt_client
    MQTT_BROKER = obs.obs_data_get_string(settings, "mqtt_broker")
    LISTENING_SCENES = obs.obs_data_get_string(settings, "listening_scenes")
    LIVE_SCENE = obs.obs_data_get_string(settings, "live_scene")
    
    
    # Initialize MQTT client if broker is set and valid
    if MQTT_BROKER and is_valid_ip(MQTT_BROKER):
        
        if mqtt_client is None:
            obs.script_log(obs.LOG_INFO, f"[INIT] Connecting to MQTT broker at {MQTT_BROKER}:1883")
            mqtt_client = mqtt.Client()
            mqtt_client.connect(MQTT_BROKER, 1883, 60)
            mqtt_client.loop_start()
            obs.script_log(obs.LOG_INFO, "[INIT] MQTT client initialized and connection loop started")
    elif MQTT_BROKER and not is_valid_ip(MQTT_BROKER):
        obs.script_log(obs.LOG_WARNING, f"[INIT] Invalid MQTT broker IP address: {MQTT_BROKER}")

def extract_cam_number(source_name):
    """Extract camera number from source name using 'Cam x' pattern"""
    match = re.search(r'Cam\s*(\d+)', source_name, re.IGNORECASE)
    if match:
        number = match.group(1)
        if number not in all_cams:
            all_cams.add(number)
        return number
    return None

def send_mqtt_message(cam_number, state):
    """Send MQTT message to broker"""
    if mqtt_client is None:
        obs.script_log(obs.LOG_WARNING, "MQTT client not initialized")
        return
    
    topic = f"cam/{cam_number}"
    payload = json.dumps({"state": state})
    
    try:
        mqtt_client.publish(topic, payload)
        obs.script_log(obs.LOG_INFO, f"[MQTT] Successfully published to {topic}: {payload}")
    except Exception as e:
        obs.script_log(obs.LOG_ERROR, f"[MQTT] Failed to publish MQTT message: {str(e)}")

def get_current_scene():
    """Get the name of the current active program scene"""
    current_scene = obs.obs_frontend_get_current_scene()
    if current_scene is None:
        return None
    scene_name = obs.obs_source_get_name(current_scene)
    obs.obs_source_release(current_scene)
    return scene_name

def get_state_for_scene(scene_name):
    """Determine if state should be 'live' or 'next' based on active scene"""
    if LIVE_SCENE and scene_name == LIVE_SCENE:
        return "live"
    else:
        return "next"

def check_sources_status():
    """Polling function to check source visibility status across listening scenes"""
    global active_sources
    
    listening_scenes_list = [s.strip() for s in LISTENING_SCENES.split(",") if s.strip()]
    
    if not listening_scenes_list:
        return
    
    # Get current active scene
    current_scene = get_current_scene()
    state = get_state_for_scene(current_scene) if current_scene else "next"
    
    # Check all listening scenes for active sources
    current_sources = set()
    
    for scene_name in listening_scenes_list:
        scene_source = obs.obs_get_source_by_name(scene_name)
        if scene_source is None:
            continue
        
        scene = obs.obs_scene_from_source(scene_source)
        if scene is None:
            obs.obs_source_release(scene_source)
            continue
        
        # Get all sources in the scene
        scene_items = obs.obs_scene_enum_items(scene)
        
        for item in scene_items:
            source = obs.obs_sceneitem_get_source(item)
            source_name = obs.obs_source_get_name(source)
            
            # Check if source is visible (active)
            is_visible = obs.obs_sceneitem_visible(item)
            if is_visible:
                cam_number = extract_cam_number(source_name)
                if cam_number:
                    current_sources.add(cam_number)
        
        obs.obs_source_release(scene_source)
    
    # Find newly active sources
    new_active = current_sources - active_sources
    if new_active:
        for cam_num in new_active:
            send_mqtt_message(cam_num, state)
    
    # Find deactivated sources
    newly_inactive = active_sources - current_sources
    if newly_inactive:
        for cam_num in newly_inactive:
            send_mqtt_message(cam_num, "off")
    
    # Update active sources only if there were changes
    if new_active or newly_inactive:
        active_sources = current_sources

def update_all_active_sources(state):
    """Update all currently active sources with new state"""
    if active_sources:
        obs.script_log(obs.LOG_INFO, f"[SCENE] Updating all {len(active_sources)} active cameras to state: {state}")
        for cam_num in active_sources:
            send_mqtt_message(cam_num, state)

def scene_event_callback(event):
    """Handle scene change events and stream/recording state changes"""
    global last_active_scene, stream_finished, record_finished
    
    if event == obs.OBS_FRONTEND_EVENT_SCENE_CHANGED:
        current_scene = get_current_scene()
        
        if current_scene != last_active_scene:
            last_active_scene = current_scene
            
            # Determine new state based on scene
            state = get_state_for_scene(current_scene) if current_scene else "next"
            
            # Update all active sources with new state
            update_all_active_sources(state)
    
    elif event == obs.OBS_FRONTEND_EVENT_STREAMING_STOPPED:
        obs.script_log(obs.LOG_INFO, "[EVENT] Stream stopped - marking stream as finished")
        stream_finished = True
    
    elif event == obs.OBS_FRONTEND_EVENT_RECORDING_STOPPED:
        obs.script_log(obs.LOG_INFO, "[EVENT] Recording stopped - marking recording as finished")
        record_finished = True
    
    if stream_finished and record_finished:
        obs.script_log(obs.LOG_INFO, "[EVENT] Stream and recording stopped - sending 'finished' state to all active cameras")
        for cam_num in active_sources:
            send_mqtt_message(cam_num, "finished")

def script_load(settings):
    global timer_enabled, last_active_scene
    script_update(settings)
    last_active_scene = get_current_scene()
    
    # Register scene change event
    obs.obs_frontend_add_event_callback(scene_event_callback)
    obs.script_log(obs.LOG_INFO, "[INIT] Scene change event listener registered")
    
    if not timer_enabled:
        obs.timer_add(check_sources_status, 500)  # Check every 500ms
        timer_enabled = True
        obs.script_log(obs.LOG_INFO, "[INIT] Polling timer started (500ms interval)")

def script_unload():
    global mqtt_client, timer_enabled
    obs.obs_frontend_remove_event_callback(scene_event_callback)
    if timer_enabled:
        obs.timer_remove(check_sources_status)
        timer_enabled = False
    if mqtt_client:
        mqtt_client.loop_stop()
        mqtt_client.disconnect()
