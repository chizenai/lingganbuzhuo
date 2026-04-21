use global_hotkey::{GlobalHotKeyManager, hotkey::HotKey};
use tauri::AppHandle;
use std::sync::Arc;
use tokio::sync::Mutex;

pub struct HotkeyManager {
    manager: GlobalHotKeyManager,
    window_handle: Arc<Mutex<Option<AppHandle>>>,
}

impl HotkeyManager {
    pub fn new() -> Self {
        let manager = GlobalHotKeyManager::new()
            .expect("Failed to create global hotkey manager");

        HotkeyManager {
            manager,
            window_handle: Arc::new(Mutex::new(None)),
        }
    }

    pub async fn set_app_handle(&self, app: AppHandle) {
        let mut handle = self.window_handle.lock().await;
        *handle = Some(app);
    }

    pub fn register_toggle_hotkey(&self) {
        let hotkey = HotKey::from_str("Ctrl+Shift+Space")
            .expect("Failed to parse hotkey");

        self.manager.register(hotkey)
            .expect("Failed to register hotkey");

        let window_handle = self.window_handle.clone();
        
        tokio::spawn(async move {
            loop {
                let manager = GlobalHotKeyManager::new()
                    .expect("Failed to create hotkey manager in event loop");
                
                let hotkey = HotKey::from_str("Ctrl+Shift+Space")
                    .expect("Failed to parse hotkey in event loop");
                
                manager.register(hotkey)
                    .expect("Failed to register hotkey in event loop");

                if let Some(event) = manager.try_recv() {
                    if event.state == global_hotkey::hotkey::HotKeyState::Pressed {
                        let handle = window_handle.lock().await;
                        if let Some(app) = handle.as_ref() {
                            if let Some(window) = app.get_window("main") {
                                if window.is_visible().unwrap_or(false) {
                                    let _ = window.hide();
                                } else {
                                    let _ = window.show();
                                    let _ = window.set_focus();
                                }
                            }
                        }
                    }
                }

                tokio::time::sleep(tokio::time::Duration::from_millis(50)).await;
            }
        });
    }
}

pub async fn setup_hotkeys(app: &mut tauri::App) {
    let hotkey_manager = HotkeyManager::new();
    hotkey_manager.set_app_handle(app.handle()).await;
    hotkey_manager.register_toggle_hotkey();

    app.manage(hotkey_manager);
}
