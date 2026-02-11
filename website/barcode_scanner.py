import cv2
import numpy as np
from pyzbar.pyzbar import decode
import requests
import time

# Configuration
FLASK_URL = "http://127.0.0.1:5001"
USERNAME = "admin"
PASSWORD = "password123"

# Login
session = requests.Session()
login_response = session.post(f"{FLASK_URL}/login", data={'username': USERNAME, 'password': PASSWORD})

if login_response.status_code != 200:
    print("❌ Login failed!")
    exit()

print("✅ Login successful!")

# Start camera
cap = cv2.VideoCapture(0)
last_scan_time = 0
last_code = None

print("Scanner ready. Press 'q' to quit.")

while True:
    success, frame = cap.read()
    if not success:
        break
    
    # Status text
    current_time = time.time()
    if current_time - last_scan_time < 3:
        remaining = 3 - (current_time - last_scan_time)
        status = f"Cooldown: {remaining:.1f}s"
        color = (0, 165, 255)
    else:
        status = "READY"
        color = (0, 255, 0)
    
    cv2.putText(frame, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
    
    for code in decode(frame):
        barcode_data = code.data.decode('utf-8')
        points = code.polygon
        
        if points:
            pts = np.array([[point.x, point.y] for point in points], np.int32)
            pts = pts.reshape((-1, 1, 2))
            cv2.polylines(frame, [pts], True, (0, 255, 0), 3)
        
        # Only scan if cooldown passed
        if barcode_data != last_code or current_time - last_scan_time >= 3:
            print(f"\n📷 Scanned: {barcode_data}")
            
            try:
                response = session.post(
                    f"{FLASK_URL}/scan",
                    json={'qr_data': barcode_data},
                    timeout=5
                )
                
                result = response.json()
                
                if response.status_code == 200:
                    print(f"✅ {result.get('message')}")
                else:
                    print(f"❌ {result.get('message')}")
                
                last_code = barcode_data
                last_scan_time = current_time
                
            except Exception as e:
                print(f"❌ Error: {e}")
    
    cv2.imshow("Scanner - Press 'q' to quit", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()