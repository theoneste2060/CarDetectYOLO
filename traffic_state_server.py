from flask import Flask, jsonify
import threading, time
import random

app = Flask(__name__)
traffic_states = [2, 2, 2, 2]  # 0=Green, 1=Yellow, 2=Red
state_lock = threading.Lock()
car_counts = [0, 0, 0, 0]

def test_car_counts():
    return [random.randint(0, 5) for _ in range(4)]

def traffic_light_simulator():
    while True:
        with state_lock:
            car_counts[:] = test_car_counts()
            
        for green_idx in range(4):
            cars = car_counts[green_idx]
            green_time = cars * 3 if cars > 0 else 3
            next_idx = (green_idx + 1) % 4
            
            # Phase 1: Current light is GREEN, all others are RED
            with state_lock:
                # Set all to red first
                for i in range(4):
                    traffic_states[i] = 2
                # Only current light is green
                traffic_states[green_idx] = 0
                
                state_data = {
                    "traffic_states": traffic_states[:],
                    "car_counts": car_counts[:],
                    "green_camera": green_idx,
                    "green_time": green_time,
                    "phase": "GREEN"
                }
                print(f"Camera {green_idx}: GREEN for {green_time}s")
                print(f"Traffic states: {traffic_states}")
                print(f"Car counts: {car_counts}")
                print(f"JSON data: {state_data}")
                print("-" * 50)
            
            # Wait for green time minus 2 seconds (to allow for next light's yellow preparation)
            if green_time > 2:
                time.sleep(green_time - 2)
                
                # Phase 2: Current light still GREEN, next light becomes YELLOW (2 seconds before next green)
                with state_lock:
                    traffic_states[next_idx] = 1  # Next light shows yellow
                    
                    state_data = {
                        "traffic_states": traffic_states[:],
                        "car_counts": car_counts[:],
                        "green_camera": green_idx,
                        "yellow_camera": next_idx,
                        "phase": "GREEN_WITH_NEXT_YELLOW"
                    }
                    print(f"Camera {green_idx}: Still GREEN, Camera {next_idx}: YELLOW (preparing)")
                    print(f"Traffic states: {traffic_states}")
                    print(f"JSON data: {state_data}")
                    print("-" * 50)
                
                time.sleep(2)  # Yellow preparation time
            else:
                time.sleep(green_time)
            
            # Phase 3: Current light becomes YELLOW, next light stays YELLOW
            with state_lock:
                traffic_states[green_idx] = 1  # Current light becomes yellow
                traffic_states[next_idx] = 1   # Next light remains yellow
                
                state_data = {
                    "traffic_states": traffic_states[:],
                    "car_counts": car_counts[:],
                    "current_yellow": green_idx,
                    "next_yellow": next_idx,
                    "phase": "TRANSITION_YELLOW"
                }
                print(f"Camera {green_idx}: YELLOW (ending), Camera {next_idx}: YELLOW (preparing)")
                print(f"Traffic states: {traffic_states}")
                print(f"JSON data: {state_data}")
                print("-" * 50)
            
            time.sleep(2)  # Yellow transition time
            
            # Phase 4: Current light becomes RED, next light ready for next iteration
            with state_lock:
                traffic_states[green_idx] = 2  # Current light becomes red
                # Next light will become green in next iteration, so set to red for now
                traffic_states[next_idx] = 2
                
                state_data = {
                    "traffic_states": traffic_states[:],
                    "car_counts": car_counts[:],
                    "completed_camera": green_idx,
                    "phase": "ALL_RED_TRANSITION"
                }
                print(f"Camera {green_idx}: RED (completed cycle)")
                print(f"Traffic states: {traffic_states}")
                print(f"JSON data: {state_data}")
                print("-" * 50)
            
            time.sleep(1)  # Brief all-red safety period

@app.route('/traffic_states')
def get_traffic_states():
    with state_lock:
        data = {
            "traffic_states": traffic_states[:],
            "car_counts": car_counts[:],
            "timestamp": time.time()
        }
        print(f"API Request - Returning JSON: {data}")
        return jsonify(data)

@app.route('/status')
def get_status():
    with state_lock:
        status_data = {
            "traffic_states": traffic_states[:],
            "car_counts": car_counts[:],
            "state_meanings": {
                "0": "Green",
                "1": "Yellow", 
                "2": "Red"
            },
            "cameras": ["Camera 0", "Camera 1", "Camera 2", "Camera 3"],
            "timestamp": time.time()
        }
        print(f"Status Request - Returning JSON: {status_data}")
        return jsonify(status_data)

# API endpoint for NodeMCU (ESP8266) to fetch only the traffic_states
@app.route('/nodemcu_states')
def nodemcu_states():
    with state_lock:
        # Only send the traffic_states array for microcontroller simplicity
        data = {
            "traffic_states": traffic_states[:],
            "timestamp": time.time()
        }
        print(f"NodeMCU Request - Returning JSON: {data}")
        return jsonify(data)

if __name__ == '__main__':
    print("Starting Traffic Light Simulator...")
    print("Traffic Light Sequence:")
    print("1. Current light: GREEN, others: RED")
    print("2. Current light: GREEN, next light: YELLOW (2s before change)")
    print("3. Current light: YELLOW, next light: YELLOW (transition)")
    print("4. Current light: RED, preparing for next cycle")
    print("=" * 60)
    print("API Endpoints:")
    print("- GET /traffic_states - Returns current traffic states and car counts")
    print("- GET /status - Returns detailed status information")
    print("=" * 60)
    
    sim_thread = threading.Thread(target=traffic_light_simulator, daemon=True)
    sim_thread.start()
    
    app.run(host='0.0.0.0', port=5001, debug=False, threaded=True)