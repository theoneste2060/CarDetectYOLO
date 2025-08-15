import json
import os
CAMERA_FILE = 'cameras.json'

def get_cameras():
    if not os.path.exists(CAMERA_FILE):
        return []
    with open(CAMERA_FILE, 'r') as f:
        return json.load(f)

def add_camera(name, link):
    cameras = get_cameras()
    cameras.append({'name': name, 'link': link})
    with open(CAMERA_FILE, 'w') as f:
        json.dump(cameras, f)

def remove_camera(cam_id):
    cameras = get_cameras()
    if 0 <= cam_id < len(cameras):
        cameras.pop(cam_id)
        with open(CAMERA_FILE, 'w') as f:
            json.dump(cameras, f)

def edit_camera(cam_id, name, link):
    cameras = get_cameras()
    if 0 <= cam_id < len(cameras):
        cameras[cam_id] = {'name': name, 'link': link}
        with open(CAMERA_FILE, 'w') as f:
            json.dump(cameras, f)
