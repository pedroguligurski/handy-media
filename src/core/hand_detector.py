import cv2
import mediapipe as mp
import urllib.request 
from pathlib import Path
from dataclasses import dataclass
import sys

# Tipos de dados

@dataclass
class Landmark:
    """
    Representa um único ponto da mão.
    norm_x e norm_y: coordenadas normalizadas (0.0 a 1.0)
    px_x e px_y:     coordenadas em pixels (depende da resolução do frame)
    z:               profundidade normalizada (negativo = mais próximo da câmera)
    """
    norm_x: float
    norm_y: float
    z: float
    px_x: float
    px_y: float
    
@dataclass
class HandResult:
    """ 
    Resultado de uma detecção - tudo que você precisa saber sobre uma mão.
    landmarks:  lista de 21 landmarsk, indexados pelo ID do MediaPipe
    handedness: "Left" ou "Right" (do ponto de vista da câmera, espelhado)
    """
    landmarks: list[Landmark]
    handedness: str
    
class HandLandmark:
    WRIST           = 0
    THUMB_CMC       = 1
    THUMB_MCP       = 2
    THUMB_IP        = 3
    THUMB_TIP       = 4
    INDEX_MCP       = 5
    INDEX_PIP       = 6
    INDEX_DIP       = 7
    INDEX_TIP       = 8
    MIDDLE_MCP      = 9
    MIDDLE_PIP      = 10
    MIDDLE_DIP      = 11
    MIDDLE_TIP      = 12
    RING_MCP        = 13
    RING_PIP        = 14
    RING_DIP        = 15
    RING_TIP        = 16
    PINKY_MCP       = 17
    PINKY_PIP       = 18
    PINKY_DIP       = 19
    PINKY_TIP       = 20

def _resource_path(relative: str) -> Path:
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).parent.parent))
    return base / relative

MODEL_URL  = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task"
MODEL_PATH = _resource_path("models/hand_landmarker.task")

class HandDetector:
    """
    Wrapper sobre o MediaPipe HandLandmarker (Tasks API)
    Uso báisco:
        detector = HandDetector()
        results = detector.detect(fram_bgr)
        for hand in results:
            tip = hand.landmarks[HandLandmark.INDEX_TIP]
            print(tip.px_x, tip.px_y)
    """
    
    def __init__(self, max_hands: int=1, min_detection_confidence: float=0.7):
        self._ensure_model_exists()
        
        BaseOptions = mp.tasks.BaseOptions
        HandLandmarker = mp.tasks.vision.HandLandmarker
        HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
        VisionRunningMode = mp.tasks.vision.RunningMode
        
        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
            running_mode=VisionRunningMode.IMAGE,
            num_hands=max_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_detection_confidence,
            min_tracking_confidence=0.5,
        )
        self._landmarker = HandLandmarker.create_from_options(options)
        
    def detect(self, frame_bgr) -> list[HandResult]:
        """
        Recebe um frame BRG do OpenCV, devolve lista de HandResult.
        Retorna lista vazia se nenhuma mão for detectada.
        """
        h, w = frame_bgr.shape[:2]
        
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        
        detection = self._landmarker.detect(mp_image)
        
        results = []
        for i, hand_landmarks in enumerate(detection.hand_landmarks):
            # Handedness: "Left" ou "Right"
            handedness = detection.handedness[i][0].display_name
            
            landmarks = []
            for lm in hand_landmarks:
                landmarks.append(Landmark(
                    norm_x = lm.x,
                    norm_y = lm.y,
                    z = lm.z,
                    px_x = int(lm.x * w),
                    px_y = int(lm.y * h),
                ))
                
            results.append(HandResult(landmarks=landmarks, handedness=handedness))
        
        return results
    
    def close(self):
        self._landmarker.close()
        
        
    # Donwload do modelo
    @staticmethod
    def _ensure_model_exists():
        if MODEL_PATH.exists():
            return

        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        print(f"[HandDetector] Baixando modelo em {MODEL_PATH}...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("[HandDetector] Modelo baixado com sucesso.")