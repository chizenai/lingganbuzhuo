import keyboard
from typing import Callable, Optional


class HotkeyManager:
    def __init__(self):
        self._callback: Optional[Callable] = None
        self._registered = False
    
    def register_toggle_hotkey(self, callback: Callable):
        self._callback = callback
        
        try:
            keyboard.add_hotkey('ctrl+shift+space', self._on_hotkey, suppress=False)
            self._registered = True
            print("全局快捷键已注册: Ctrl+Shift+Space")
        except Exception as e:
            print(f"注册全局快捷键失败: {e}")
            self._registered = False
    
    def _on_hotkey(self):
        if self._callback:
            self._callback()
    
    def unregister_all(self):
        try:
            keyboard.unhook_all()
            self._registered = False
        except Exception as e:
            print(f"注销全局快捷键失败: {e}")
    
    @property
    def is_registered(self) -> bool:
        return self._registered
