import cv2
import time
from core.gesture_recognizer import GestureResult, GestureType, Action
from core.hand_detector import HandResult, HandLandmark

COLOR_WHITE   = (255, 255, 255)
COLOR_GREEN   = (0, 255, 120)
COLOR_BLUE    = (255, 180, 0)
COLOR_YELLOW  = (0, 220, 255)
COLOR_RED     = (0, 60, 255)
COLOR_GRAY    = (160, 160, 160)
COLOR_BLACK   = (0, 0, 0)

_HAND_CONNECTIONS = [
    # Pulso → base de cada dedo
    (HandLandmark.WRIST, HandLandmark.THUMB_CMC),
    (HandLandmark.WRIST, HandLandmark.INDEX_MCP),
    (HandLandmark.WRIST, HandLandmark.MIDDLE_MCP),
    (HandLandmark.WRIST, HandLandmark.RING_MCP),
    (HandLandmark.WRIST, HandLandmark.PINKY_MCP),
    # Palma (MCPs entre si)
    (HandLandmark.INDEX_MCP,  HandLandmark.MIDDLE_MCP),
    (HandLandmark.MIDDLE_MCP, HandLandmark.RING_MCP),
    (HandLandmark.RING_MCP,   HandLandmark.PINKY_MCP),
    # Polegar
    (HandLandmark.THUMB_CMC, HandLandmark.THUMB_MCP),
    (HandLandmark.THUMB_MCP, HandLandmark.THUMB_IP),
    (HandLandmark.THUMB_IP,  HandLandmark.THUMB_TIP),
    # Indicador
    (HandLandmark.INDEX_MCP, HandLandmark.INDEX_PIP),
    (HandLandmark.INDEX_PIP, HandLandmark.INDEX_DIP),
    (HandLandmark.INDEX_DIP, HandLandmark.INDEX_TIP),
    # Médio
    (HandLandmark.MIDDLE_MCP, HandLandmark.MIDDLE_PIP),
    (HandLandmark.MIDDLE_PIP, HandLandmark.MIDDLE_DIP),
    (HandLandmark.MIDDLE_DIP, HandLandmark.MIDDLE_TIP),
    # Anelar
    (HandLandmark.RING_MCP, HandLandmark.RING_PIP),
    (HandLandmark.RING_PIP, HandLandmark.RING_DIP),
    (HandLandmark.RING_DIP, HandLandmark.RING_TIP),
    # Mínimo
    (HandLandmark.PINKY_MCP, HandLandmark.PINKY_PIP),
    (HandLandmark.PINKY_PIP, HandLandmark.PINKY_DIP),
    (HandLandmark.PINKY_DIP, HandLandmark.PINKY_TIP),
]

class Overlay:
    _ACTION_DISPLAY_DURATION = 1.0
    _ACTION_LABELS = {
        Action.PLAY_PAUSE:    "Play / Pause",
        Action.NEXT_TRACK:    "Next track",
        Action.PREV_TRACK:    "Previous track",
        Action.VOLUME_CHANGE: "",
    }
    
    def __init__(self):
        self._action_display_until = 0.0
        self._last_action = Action.NONE
        self._current_volume = 0.0
        
    def draw(
        self,
        frame,
        hand: HandResult | None,
        gesture_result: GestureResult,
        volume: float,
    ):
        self._current_volume = volume
        
        if gesture_result.action != Action.NONE:
            self._last_action = gesture_result.action
            self._action_display_until = time.monotonic() + self._ACTION_DISPLAY_DURATION
            
        if hand:
            self._draw_skeleton(frame, hand)
            self._draw_landmarks(frame, hand, gesture_result.gesture)
            
        self._draw_gesture_label(frame, gesture_result.gesture)
        self._draw_action_icon(frame)
        
        if gesture_result.gesture == GestureType.PINCH:
            self._draw_volume_bar(frame, volume)
        
        self._draw_fps_hint(frame)
        
        return frame

    def _draw_skeleton(self, frame, hand: HandResult):
        lm = hand.landmarks
        for a, b in _HAND_CONNECTIONS:
            pt_a = (lm[a].px_x, lm[a].px_y)
            pt_b = (lm[b].px_x, lm[b].px_y)
            cv2.line(frame, pt_a, pt_b, COLOR_GRAY, 1, cv2.LINE_AA)
            
    def _draw_landmarks(self, frame, hand: HandResult, gesture: GestureType):
        TIPS = {
            HandLandmark.THUMB_TIP, HandLandmark.INDEX_TIP,
            HandLandmark.MIDDLE_TIP, HandLandmark.RING_TIP,
            HandLandmark.PINKY_TIP,
        }
        
        color = {
            GestureType.PINCH:       COLOR_YELLOW,
            GestureType.OPEN_HAND:   COLOR_GREEN,
            GestureType.POINT_RIGHT: COLOR_BLUE,
            GestureType.POINT_LEFT:  COLOR_BLUE,
        }.get(gesture, COLOR_WHITE)
        
        for i, lm in enumerate(hand.landmarks):
            pt = (lm.px_x, lm.px_y)
            if i in TIPS:
                cv2.circle(frame, pt, 8, color, -1, cv2.LINE_AA)
                cv2.circle(frame, pt, 8, COLOR_BLACK, 1, cv2.LINE_AA)
            else:
                cv2.circle(frame, pt, 4, COLOR_WHITE, -1, cv2.LINE_AA)
            
    def _draw_gesture_label(self, frame, gesture: GestureType):
        if gesture == GestureType.NONE:
            return
        
        labels = {
            GestureType.PINCH:       "PINCH - Volume",
            GestureType.OPEN_HAND:   "OPEN HAND - Play/Pause",
            GestureType.POINT_RIGHT: "POINT RIGHT - Next",
            GestureType.POINT_LEFT:  "POINT LEFT - Previous",
        }
        text = labels.get(gesture, "")
        cv2.putText(frame, text, (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, COLOR_BLACK, 3, cv2.LINE_AA)
        cv2.putText(frame, text, (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, COLOR_GREEN, 1, cv2.LINE_AA)
        
    def _draw_action_icon(self, frame):
        if time.monotonic() > self._action_display_until:
            return
        
        text = self._ACTION_LABELS.get(self._last_action, "")
        if not text:
            return
        
        h, w = frame.shape[:2]
        (text_w, text_h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 1.2, 2)
        x = (w - text_w) // 2
        y = h // 2
        
        overlay_copy = frame.copy()
        cv2.rectangle(overlay_copy, (x - 20, y - text_h - 20),
                      (x + text_w + 20, y+ 20), COLOR_BLACK, -1)
        cv2.addWeighted(overlay_copy, 0.5, frame, 0.5, 0, frame)
        
        cv2.putText(frame, text, (x, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2,COLOR_WHITE, 2, cv2.LINE_AA)
        
    def _draw_volume_bar(self, frame, volume: float):
        h, w = frame.shape[:2]
        bar_h = int(h * 0.6)
        bar_w = 20
        x_right = w - 50
        y_top = (h - bar_h) // 2
        
        cv2.rectangle(frame,
                      (x_right, y_top),
                      (x_right + bar_w, y_top + bar_h),
                      COLOR_GRAY, -1)
        
        filled_h = int(bar_h * volume)
        y_filled = y_top + bar_h - filled_h
        
        color = COLOR_GREEN if volume < 0.8 else COLOR_RED
        cv2.rectangle(frame,
                      (x_right, y_filled),
                      (x_right + bar_w, y_top + bar_h),
                      color, -1)
        
        cv2.rectangle(frame,
                      (x_right, y_top),
                      (x_right + bar_w, y_top + bar_h),
                      COLOR_WHITE, 1)
        
        pct_text = f"{int(volume * 100)}%"
        cv2.putText(frame, pct_text, (x_right - 5, y_top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_WHITE, 1, cv2.LINE_AA)
        
    def _draw_fps_hint(self, frame):
        h = frame.shape[0]
        cv2.putText(frame, "Q: exit", (20, h -20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_GRAY, 1, cv2.LINE_AA)

