import cv2
from core.hand_detector import HandDetector, HandResult
from core.gesture_recognizer import GestureRecognizer, Action
from controllers.volume_controller import VolumeController
from controllers.media_controller import MediaController
from ui.overlay import Overlay


def main():
    detector   = HandDetector(max_hands=1)
    recognizer = GestureRecognizer()
    volume     = VolumeController()
    media      = MediaController()
    overlay    = Overlay()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Câmera não encontrada. Verifique o índice (0, 1, 2...).")

    print("Touchless Media Controller iniciado. Pressione Q para sair.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Erro ao capturar frame.")
            break

        hands  = detector.detect(frame)
        hand   = hands[0] if hands else None

        result = recognizer.process(hand)
        
        if hand:
            from core.gesture_recognizer import _fingers_extended, _distance, _PINCH_THRESHOLD
            fingers = _fingers_extended(hand.landmarks)
            thumb_tip = hand.landmarks[4]
            index_tip = hand.landmarks[8]
            pinch_dist = _distance(thumb_tip, index_tip)
            
            print(
                f"Pinch: {pinch_dist:.3f} (lim:{_PINCH_THRESHOLD}) | "
                f"Dedos: {''.join(['1' if f else '0' for f in fingers])} | "  # 5 bits: polegar→mínimo
                f"Gesto: {result.gesture.name}"
            )

        current_volume = volume.get_volume()

        if result.action == Action.VOLUME_CHANGE:
            current_volume = volume.adjust_from_pinch(result.pinch_value)

        elif result.action == Action.PLAY_PAUSE:
            media.play_pause()

        elif result.action == Action.NEXT_TRACK:
            media.next_track()

        elif result.action == Action.PREV_TRACK:
            media.prev_track()

        frame_display = cv2.flip(frame, 1)

        w = frame.shape[1]
        hand_mirrored = _mirror_landmarks(hand, w) if hand else None
        frame_display = overlay.draw(frame_display, hand_mirrored, result, current_volume)

        cv2.imshow("Touchless Media Controller", frame_display)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    detector.close()
    cv2.destroyAllWindows()
    print("Encerrado.")

def _mirror_landmarks(hand: HandResult, frame_width: int) -> HandResult:

    from core.hand_detector import Landmark, HandResult
    mirrored = []
    for lm in hand.landmarks:
        mirrored.append(Landmark(
            norm_x=lm.norm_x,
            norm_y=lm.norm_y,
            z=lm.z,
            px_x=frame_width - lm.px_x,  
            px_y=lm.px_y,            
        ))
    return HandResult(landmarks=mirrored, handedness=hand.handedness)

if __name__ == "__main__":
    main()
