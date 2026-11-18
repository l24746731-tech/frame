# AI Director — Editorial Engine

The primary editorial AI is installed as a separate Git checkout to preserve the existing Studio engine and original media.

Launch: ..\START_AI_DIRECTOR.bat
Web UI: http://127.0.0.1:8484
Project: ..\AI_Director

Configured local models: qwen3-vl:8b for vision and qwen3:8b for director. CPU-only speech/embeddings/CLAP. Qwen Omni audio-LLM is disabled to avoid a 22GB model and RAM pressure.

Use the UI to create a new project pointing at the desired source-media folder. Ask for a cinematic documentary, specify narrative order and target duration, preview/review, then export FCPXML/OTIO/EDL. Original camera media is intended to remain untouched.

The upstream project recommends 16GB VRAM. This machine has 8GB; validate model loading, analysis latency and memory use on a small sample before running the entire library.