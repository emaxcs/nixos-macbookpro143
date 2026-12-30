// SPDX-License-Identifier: MIT
fn french() -> bool {
    static FR: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *FR.get_or_init(|| {
        let locale = ["LC_ALL", "LC_MESSAGES", "LANG"].iter()
            .filter_map(|name| std::env::var(name).ok())
            .map(|s| s.to_ascii_lowercase())
            .find(|s| !matches!(s.as_str(), "" | "c.utf-8" | "c.utf8"))
            .unwrap_or_else(|| "c".to_owned());
        if matches!(locale.as_str(), "c" | "posix") {
            return false;
        }
        let preferences = std::env::var("LANGUAGE").unwrap_or_default();
        let selected = preferences.split(':').find(|s| !s.is_empty()).unwrap_or(&locale);
        selected.split(['_', '-', '.', '@']).next()
            .is_some_and(|lang| lang.eq_ignore_ascii_case("fr"))
    })
}
