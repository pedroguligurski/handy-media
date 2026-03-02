import time
from enum import Enum, auto
from dataclasses import dataclass, field
from .hand_detector import HandResult, HandLandmark

class GestureType(Enum):
    """
    Todos os gestos que o sistema conhece.
    NONE significa "nenhum geste reconhecido nesse frame"
    auto() gera um valor inteiro único automaticamente para cada membro.
    """
    NONE = auto()
    PINCH = auto()
    OPEN_HAND = auto()
    POINT_RIGHT = auto()
    POINT_LEFT = auto()
    
class Action(Enum):
    """
    Ações do sistema - separadas dos gestos porque um mesmo gesto pode não virar ação
    (se ainda estiver no cooldown por exemplo),
    """
    NONE = auto()
    VOLUME_CHANGE = auto()
    PLAY_PAUSE = auto()
    NEXT_TRACK = auto()
    PREV_TRACK = auto()
    
@dataclass
class GestureResult:
    """
    O que o GestureRecognizer devolve a cada frame
    gesture:     o gesto detectado (pode ser NONE)
    action:      a ação disparada (só preenchida quando o debounce confirma)
    pinch_value: distância normalizada entre polegar e indicador (0.0 a 1.0)
                 util pra mapear direto para volume, só válido se gesture=PINCH   
    """
    gesture: GestureType = GestureType.NONE
    action: Action = Action.NONE
    pinch_value: float = 0.0
    
@dataclass
class _GestureState():
    """
    Estado interno do debounce para um único movimento
    consecutive_frames: quantos frames seguidos esse gesto foi detectado
    last_action_time:   timestamp da última vez que a ação foi disparada
    """
    consecutive_frames: int = 0
    last_action_time: float = field(default_factory=lambda: 0.0)
    
def _distance(lm_a, lm_b) -> float:
    """ 
    Distância euclidiana entre dois landmarks usando coordenadas normalizadas.
    Pitágoras: d = raiz((x2 - x1)² + (y2 - y1)²)
    
    Usamos norm_x/norm_y para que o resultado seja independete da resolução.
    O resultado varia de 0.0 (pontos sobrepostos) a ~1.4 (cantos opostos).
    Na prática, distâncias entre dedos ficam entre 0.03 e 0.40.
    """
    dx = lm_a.norm_x - lm_b.norm_x
    dy = lm_a.norm_y - lm_b.norm_y
    return (dx ** 2 + dy ** 2) ** 0.5

def _finger_expanded(landmarks) -> list[bool]:
    """
    Retorna uma lista de 5 booleans: [polegar, indicador, medio, anela, mínimo]
    True = dedo estendido, False = dobrado.
    
    Para indicador, médio, anelar e mínimo:
        A lógica é simples - comparamos a ponta (tip) com a JUNTA DO MEIO (pip)
        Se tip.norm_y < pip.norm_y, a ponta está acima da junta -> dedo estendido
        
    Para o polegar:
        Ele dobra lateralmente, não para cima/baixo.
        Comparamos a ponta (tip) com a junta CMC na coordenada X.
        Para mão direita (do ponto de vista da câmera):
            tip.norm_x < cmc.norm_x -> polegar extendido
        Usamos uma margem pequena (0.02) para evitar falsos positivos
        quando o polegar está levemente inclinado.
    """
    lm = landmarks
    
    thumb_extended = (
        lm[HandLandmark.THUMB_TIP].norm_x < lm[HandLandmark.THUMB_CMC].norm_x - 0.02
    )
    
    index_extended  = lm[HandLandmark.INDEX_TIP].norm_y  < lm[HandLandmark.INDEX_PIP].norm_y
    middle_extended = lm[HandLandmark.MIDDLE_TIP].norm_y < lm[HandLandmark.MIDDLE_PIP].norm_y
    ring_extended   = lm[HandLandmark.RING_TIP].norm_y   < lm[HandLandmark.RING_PIP].norm_y
    pinky_extended  = lm[HandLandmark.PINKY_TIP].norm_y  < lm[HandLandmark.PINKY_PIP].norm_y
    
    return [thumb_extended, index_extended, middle_extended, ring_extended, pinky_extended]

_PINCH_THRESHOLD = 0.07

def _classify(landmarks) -> tuple[GestureType, float]:
    """
    Recebe os 21 landmarksde uma mão é retorna:
        (GestureType, pinch_value)
    pinch_value só é significativo quando GestureType == PINCH 
    """
    fingers = _finger_expanded(landmarks)
    
    thumb_tip = landmarks[HandLandmark.THUMB_TIP]
    index_tip = landmarks[HandLandmark.INDEX_TIP]
    pinch_dist = _distance(thumb_tip, index_tip)
    
    if pinch_dist < _PINCH_THRESHOLD:
        return GestureType.PINCH, pinch_dist
    
    if all(fingers):
        return GestureType.OPEN_HAND, 0.0
    
    only_index = (
        fingers[1] == True and
        fingers[2] == False and
        fingers[3] == False and
        fingers[4] == False
    )
    
    if only_index:
        wrist = landmarks[HandLandmark.WRIST]
        delta_x = index_tip.norm_x - wrist.norm_x
        
        if delta_x > 0.08:
            return GestureType.POINT_RIGHT, 0.0
        elif delta_x < -0.08:
            return GestureType.POINT_LEFT, 0.0
        
    return GestureType.NONE, 0.0

_DEBOUNCE_FRAMES = 5

_COOLDOWNS = {
    GestureType.PINCH: 0.0,
    GestureType.OPEN_HAND: 1.0,
    GestureType.POINT_RIGHT: 0.8,
    GestureType.POINT_LEFT: 0.8,
}

_GESTURE_TO_ACTION = {
    GestureType.PINCH: Action.VOLUME_CHANGE,
    GestureType.OPEN_HAND: Action.PLAY_PAUSE,
    GestureType.POINT_RIGHT: Action.NEXT_TRACK,
    GestureType.POINT_LEFT: Action.PREV_TRACK,
}    

class GestureRecognizer:
    """
    Recebe HandResult frma a frame e devolve GestureResult.
    
    Mantém estado interno (_states) para o debounce a cada gesto.
    Uso: 
        recognizer = GestureRecognizer()
        result = recognizer.process(hand_result)
        if result.action == Action.PLAY_PAUSE:
            ...
    """
    def __init__(self):
        self._states: dict[GestureType, _GestureState] = {
            g: _GestureState() for g in GestureType
        }
        self._last_gesture = GestureType.NONE
        
    def process(self, hand: HandResult | None) -> GestureResult:
        """ 
        Processa um HandResult e retorna o GestureResult do frma atual.
        
        Aceita None (nenhuma mão detectada) - nesse caso resta contadores
        e retorna NONE, evitando que gestos "fantasma" se acumulem.
        """
        if hand is None:
            self._reset_all_counters()
            return GestureResult()

        gesture, pinch_value = _classify(hand.landmarks)
        
        if gesture != self._last_gesture:
            if self._last_gesture != GestureType.NONE:
                self._states[self._last_gesture].consecutive_frames = 0
            self._last_gesture = gesture
        
        state = self._states[gesture]
        state.consecutive_frames += 1
        
        if state.consecutive_frames < _DEBOUNCE_FRAMES:
            return GestureResult(gesture=gesture, pinch_value=pinch_value)
        
        now = time.monotonic()
        cooldown = _COOLDOWNS.get(gesture, 1.0)
        
        if now -state.last_action_time < cooldown:
            return GestureResult(gesture=gesture, pinch_value=pinch_value)
        
        state.last_action_time = now
        action = _GESTURE_TO_ACTION.get(gesture, Action.NONE)
        
        return GestureResult(
            gesture=gesture,
            action=action,
            pinch_value=pinch_value,
        )
    
    def _reset_all_counters(self):
        """ Zera todos os contadores de frames. Chamado quando a mão não some."""
        for state in self._states.values():
            state.consecutive_frames = 0
        self._last_gesture = GestureType.NONE
        
        