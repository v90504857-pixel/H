# Map-short template (720x1280, 30 fps)

Topic-free engine for vertical map-explainer videos: satellite-style terrain, tilting + rotating camera,
route line, hexagon icons, pop-in labels, speech bubbles, counters, country/water highlights, globe finale,
captions synced to a voiceover. Only `story.py` changes from video to video.

## Quick start
```
pip install -r requirements.txt        # also needs ffmpeg
python prep_texture.py                  # once (~10 s) -> tex/
python render.py --test 0.3 2 5 8       # contact sheet of single frames -> output/test.png
python render.py --end 6                # 6-second preview video
python render.py                        # full render (all cores) -> output/video.mp4
```
Put the voiceover at `assets/voiceover.mp3` (if it is missing the video is rendered silent).

## Files
* `story.py`   – phrases/captions, route, camera path, events, finale. **Read the comments at the top, they document every option.**
* `engine.py`  – the renderer (don't edit unless you are improving the engine).
* `prep_texture.py` – builds the terrain texture from NASA Blue Marble + shaded relief (free, inside the `basemap-data` pip package).
* `tools/audio_pauses.py` – lists the pauses in the audio and proposes phrase start/end times from a transcript.
* `.github/workflows/render.yml` – renders on GitHub Actions (Actions -> Render video -> Run workflow; type seconds for a quick preview).
* `assets/` – Montserrat font (SIL OFL), country outlines (`countries.geo.json`).

## Render on GitHub
Upload this whole folder (keep `.github`) to a new repo -> Actions -> *Render video* -> Run workflow -> download the artifact.

## This video: Longewala, December 1971
* `transcript.txt` = exact narration. `story.py` word times (`_WT/_WE`) were forced-aligned to `assets/voiceover.mp3` (82.0 s).
* Route line, Longewala and Ramgarh positions are approximate / illustrative (no exact route data exists).
* Quick check on GitHub: run the workflow with `seconds` = 20 first, then empty for the full video (~8-10 min on a 2-4 core runner).
