## Decisions

- **Polling, not an event library.** Every 5 s, read the modification time and the size of the 9 files named in `TABLES`. One tuple = the signature. The size is there to catch a replacement that keeps the same modification time. Simplest option; no `watchdog` dependency. Ceiling: a delay of a few seconds, fine for a demo.
- **Wait until stable.** A signature counts only if it is the same 3 s later: a file being copied changes between the two reads, so nothing runs mid-copy.
- **Missing file = no signature.** If any of the 9 files is missing, there is no signature and nothing runs.
- **Never retry a failed run.** The last signature handled is kept even when the run fails, so a failing load or ETL is not looped; it reruns only when the files change again.
- **Input folder** from env `INPUT_DIR`, default `kaggle` (same default as `load_olist.py`). `INPUT_DIR` is read as a string and converted to a `Path` before `load_olist.main` is called. Demo and manual tests use a folder of 9 CSV files (the mock folder is provided by issue #176, not by this change).
- **Load as a Python call, ETL as a subprocess.** `load_olist.main(INPUT_DIR)` takes the folder as a parameter (the script has no CLI option for it, so nothing to change there). `python main.py` runs as a subprocess with the same Python, so its exit code and messages stay those of the normal command.
