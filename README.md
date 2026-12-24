# AI Digital Twin (Online / Offline / Hybrid)

## Run (do the first run with internet)
1. Install Python 3.10 to 3.12.
2. Online mode: put your API key after `API_KEY=` in `.env` (hidden file).
3. Offline mode: install Ollama, then run `ollama pull llama3.2:3b`.
4. Windows: double-click `run.bat`. Mac/Linux: `sh run.sh`.
5. Open http://127.0.0.1:5000

The first run downloads packages and the embedding model (about 80 MB).
After that, offline mode works without internet.

## Modes
- Offline: answers only from your uploaded documents (Ollama).
- Online: uses your documents plus the cloud model.
- Hybrid: checks your documents first; if not found, asks the cloud model.

Upload .txt, .md or .pdf files with the Upload button. Edit `data/profile.txt` to set the twin's style.
<img width="1905" height="912" alt="image" src="https://github.com/user-attachments/assets/504d02d5-c491-4c9d-82dd-b4c68ee2f044" />
