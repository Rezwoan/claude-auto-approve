from pynput import mouse

coordinates = []

def on_click(x, y, button, pressed):
    # We only care when the left mouse button is pressed down
    if pressed and button == mouse.Button.left:
        print(f"Recorded click at: ({int(x)}, {int(y)})")
        coordinates.append((int(x), int(y)))
        
        if len(coordinates) == 1:
            print("Great. Now click the BOTTOM-RIGHT corner of the Claude window...")
            
        elif len(coordinates) == 2:
            # Calculate the region coordinates
            x1, y1 = coordinates[0]
            x2, y2 = coordinates[1]
            
            left = min(x1, x2)
            top = min(y1, y2)
            width = abs(x2 - x1)
            height = abs(y2 - y1)
            
            print("\n--- Region Calculated ---")
            print(f"Top-Left:     ({left}, {top})")
            print(f"Bottom-Right: ({max(x1, x2)}, {max(y1, y2)})")
            print("-" * 25)
            print("Copy this tuple for your main script's 'region' parameter:")
            print(f"({left}, {top}, {width}, {height})")
            print("-" * 25)
            
            # Returning False stops the mouse listener
            return False

print("Helper Script Started!")
print("Click the TOP-LEFT corner of the Claude window...")

# Start listening to global mouse events
with mouse.Listener(on_click=on_click) as listener:
    listener.join()