#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod db;
mod commands;
mod hotkey;

use db::Database;
use commands::*;
use hotkey::setup_hotkeys;
use tauri::Manager;

fn main() {
    tauri::Builder::default()
        .setup(|app| {
            tauri::async_runtime::block_on(async {
                let db = Database::new().await;
                app.manage(db);
                setup_hotkeys(app).await;
            });
            
            if let Some(main_window) = app.get_window("main") {
                let _ = main_window.on_window_event(move |event| {
                    match event {
                        tauri::WindowEvent::CloseRequested { api, .. } => {
                            api.prevent_close();
                            let _ = main_window.hide();
                        }
                        _ => {}
                    }
                });
            }

            Ok(())
        })
        .system_tray(tauri::SystemTray::new())
        .on_system_tray_event(|app, event| match event {
            tauri::SystemTrayEvent::LeftClick { .. } => {
                if let Some(window) = app.get_window("main") {
                    if window.is_visible().unwrap_or(false) {
                        let _ = window.hide();
                    } else {
                        let _ = window.show();
                        let _ = window.set_focus();
                    }
                }
            }
            _ => {}
        })
        .invoke_handler(tauri::generate_handler![
            create_note,
            update_note,
            delete_note,
            get_note,
            get_all_notes,
            search_notes,
            get_all_tags
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
