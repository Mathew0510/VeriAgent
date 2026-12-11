#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|_app| {
            tauri::async_runtime::spawn(async {
                veriagent_core::start_embedded_proxy().await;
            });
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running VeriAgent desktop application");
}
