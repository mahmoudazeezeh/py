import cv2
import numpy as np
from cvzone.HandTrackingModule import HandDetector
from time import sleep, time
import cvzone
from pynput.keyboard import Controller
import pyautogui
import webbrowser
import urllib.parse

cap = cv2.VideoCapture(0)
cap.set(3, 1280)
cap.set(4, 720)

detector = HandDetector(detectionCon=0.9, maxHands=1)

keys = [
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "<"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";", "'"],
    ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "/", "↑"],
    ["Space", "←", "→", "Enter", "Search", "Clear"]
]

final_text = ""
keyboard = Controller()
last_click_time = 0
click_delay = 0.3
caps_lock = False
shift_active = False
search_mode = False

class Button:
    def __init__(self, pos, text, size=[85, 85], color=(255, 0, 255), text_color=(255, 255, 255)):
        self.pos = pos
        self.size = size
        self.text = text
        self.color = color
        self.text_color = text_color
        self.highlight_color = (175, 0, 175)
        self.click_color = (0, 255, 0)
        self.active = False

button_list = []
for i, row in enumerate(keys):
    for j, key in enumerate(row):
        if key == "Space":
            button_list.append(Button([100 * j + 50, 100 * i + 50], key, [300, 85]))
        elif key in ["←", "→", "Enter", "Clear", "Search"]:
            button_list.append(Button([100 * j + 50, 100 * i + 50], key, [150, 85], (0, 165, 255) if key == "Search" else (255, 0, 255)))
        elif key == "↑":
            button_list.append(Button([100 * j + 50, 100 * i + 50], key, [85, 85], (0, 255, 255)))
        else:
            button_list.append(Button([100 * j + 50, 100 * i + 50], key))

def draw_all(img, buttons):
    overlay = img.copy()
    
    for button in buttons:
        x, y = button.pos
        w, h = button.size
        
        if button.active:
            color = button.click_color
        elif is_button_hovered(button, lmList):
            color = button.highlight_color
        else:
            color = button.color
            
        cv2.rectangle(overlay, (x, y), (x + w, y + h), color, cv2.FILLED)
        cvzone.cornerRect(overlay, (x, y, w, h), 15, rt=0)
        
        text_size = cv2.getTextSize(button.text, cv2.FONT_HERSHEY_PLAIN, 3, 3)[0]
        text_x = x + (w - text_size[0]) // 2
        text_y = y + (h + text_size[1]) // 2
        
        cv2.putText(overlay, button.text, (text_x + 2, text_y + 2), 
                    cv2.FONT_HERSHEY_PLAIN, 3, (0, 0, 0), 3)
        cv2.putText(overlay, button.text, (text_x, text_y), 
                    cv2.FONT_HERSHEY_PLAIN, 3, button.text_color, 3)
    
    alpha = 0.7
    img = cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0)
    return img

def is_button_hovered(button, landmarks):
    if landmarks:
        x, y = button.pos
        w, h = button.size
        if x < landmarks[8][0] < x + w and y < landmarks[8][1] < y + h:
            return True
    return False

def perform_web_search(query):
    try:
        encoded_query = urllib.parse.quote_plus(query)
        search_url = f"https://www.google.com/search?q={encoded_query}"
        webbrowser.open_new_tab(search_url)
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def handle_button_click(button):
    global final_text, last_click_time, caps_lock, shift_active, search_mode
    
    current_time = time()
    if current_time - last_click_time < click_delay:
        return False
    
    last_click_time = current_time
    button.active = True
    
    if button.text == "<":
        if len(final_text) > 0:
            final_text = final_text[:-1]
            keyboard.press('\b')
    elif button.text == "Space":
        final_text += " "
        keyboard.press(' ')
    elif button.text == "Clear":
        final_text = ""
        pyautogui.hotkey('ctrl', 'a')
        pyautogui.press('backspace')
    elif button.text == "Enter":
        final_text += "\n"
        keyboard.press('\n')
    elif button.text == "Search":
        if final_text.strip():
            search_mode = True
            if perform_web_search(final_text):
                final_text = ""
            search_mode = False
    elif button.text == "↑":
        if shift_active:
            shift_active = False
            caps_lock = not caps_lock
        else:
            shift_active = True
    elif button.text in ["←", "→"]:
        if button.text == "←":
            pyautogui.press('left')
        else:
            pyautogui.press('right')
    else:
        char = button.text.lower() if not (shift_active or caps_lock) else button.text
        final_text += char
        keyboard.press(char)
    
    return True

while True:
    success, img = cap.read()
    if not success:
        print("Error: Failed to capture image.")
        break
    
    img = cv2.flip(img, 1)
    img = detector.findHands(img)
    lmList, bboxInfo = detector.findPosition(img, draw=False)
    img = draw_all(img, button_list)
    
    for button in button_list:
        button.active = False
    
    if lmList:
        for button in button_list:
            if is_button_hovered(button, lmList):
                length, _, _ = detector.findDistance(8, 12, img, draw=False)
                
                if length < 30:
                    if handle_button_click(button):
                        x, y = button.pos
                        w, h = button.size
                        cv2.rectangle(img, (x-5, y-5), (x+w+5, y+h+5), button.click_color, 2)
    
    box_color = (0, 100, 255) if search_mode else (50, 50, 50)
    cv2.rectangle(img, (50, 350), (1200, 450), box_color, cv2.FILLED)
    cv2.rectangle(img, (50, 350), (1200, 450), (255, 255, 255), 2)
    
    if search_mode:
        search_text = "Searching on Google..."
        text_size = cv2.getTextSize(search_text, cv2.FONT_HERSHEY_SIMPLEX, 1, 2)[0]
        cv2.putText(img, search_text, (60, 400), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    else:
        text_y = 430
        max_line_width = 1100
        font_scale = 1.5
        thickness = 2
        
        words = final_text.split(' ')
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + word + " "
            (width, _), _ = cv2.getTextSize(test_line, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)
            
            if width <= max_line_width:
                current_line = test_line
            else:
                lines.append(current_line)
                current_line = word + " "
        
        if current_line:
            lines.append(current_line)
        
        display_lines = lines[-3:] if len(lines) > 3 else lines
        for i, line in enumerate(display_lines):
            y_position = text_y - (len(display_lines) - i - 1) * 40
            cv2.putText(img, line.strip(), (60, y_position), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
    
    status_text = f"Caps: {'ON' if caps_lock else 'OFF'} | Shift: {'ON' if shift_active else 'OFF'} | Mode: {'SEARCH' if search_mode else 'TEXT'}"
    cv2.putText(img, status_text, (50, 500), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
    
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    cv2.putText(img, f"FPS: {fps}", (1100, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.putText(img, "Press 'Search' button to search on Google", (50, 550), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 255), 1)
    
    cv2.imshow("Advanced Virtual Keyboard with Google Search", img)
    
    key = cv2.waitKey(1)
    if key in [ord('q'), 27]:
        break

cap.release()
cv2.destroyAllWindows()
