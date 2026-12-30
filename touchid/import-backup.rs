// SPDX-License-Identifier: MIT
//! Explicit offline backup only. Never log paths, records or device identity.
use std::{env, path::PathBuf, process::ExitCode};

fn main() -> ExitCode {
    let mut args = env::args_os().skip(1);
    let Some(path) = args.next().map(PathBuf::from) else {
        eprintln!("T1 import: expected an accessible absolute backup directory");
        return ExitCode::from(2);
    };
    if args.next().is_some() || !path.is_absolute() || !path.is_dir() {
        eprintln!("T1 import: expected an accessible absolute backup directory");
        return ExitCode::from(2);
    }
    match t1_import::runtime::attempt_protected_import_from_backup(&path) {
        Ok(_) => ExitCode::SUCCESS,
        Err(error) => {
            // Pinned upstream Display uses redacted categories, never Debug or raw errors.
            eprintln!("T1 import: {error}");
            ExitCode::FAILURE
        }
    }
}
