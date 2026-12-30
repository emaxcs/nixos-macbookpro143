fn french_label(state: OverlayState) -> AlphaMask {
    match state {
        OverlayState::Enrollment => AlphaMask { width: 482, height: 26, pixels: include_bytes!("Enrollment.gray") },
        OverlayState::Authenticate => AlphaMask { width: 210, height: 20, pixels: include_bytes!("Authenticate.gray") },
        OverlayState::Approve => AlphaMask { width: 319, height: 20, pixels: include_bytes!("Approve.gray") },
        OverlayState::Retry => AlphaMask { width: 134, height: 28, pixels: include_bytes!("Retry.gray") },
        OverlayState::Success => AlphaMask { width: 78, height: 22, pixels: include_bytes!("Success.gray") },
    }
}
