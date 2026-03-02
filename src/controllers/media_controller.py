import sys
from pynput.keyboard import Key, Controller as KeyBoardController

class MediaController:
    def __init__(self):
        self._keyboard = KeyBoardController()
        
    def play_pause(self) -> None:
        self._keyboard.tap(Key.media_play_pause)
        
    def next_track(self) -> None:
        self._keyboard.tap(Key.media_next)
        
    def prev_track(self) -> None:
        self._keyboard.tap(Key.media_previous)
        