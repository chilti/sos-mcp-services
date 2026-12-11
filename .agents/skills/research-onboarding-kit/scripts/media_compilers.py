#!/usr/bin/env python3
"""Media compilers for `research-onboarding-kit`.

Provides standalone, cross-platform generation for:
  1. Conversational dual-voice audio (`edge-tts` multilingual with cross-process
     rate-limiting lock + `ffmpeg` / pure-MP3 / local TTS / Web Speech fallbacks).
  2. Light 16:9 Intro PPTX deck (<= 8 slides, >= 13 pt bullets, zero collisions).
  3. 2-page interactive Role Briefs (.md, .docx, and PDF via LibreOffice or Word COM).
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any

# Curated female/male neural voice pairs by language tag prefix
CURATED_VOICE_PAIRS: dict[str, tuple[str, str, str]] = {
    "es-mx": ("es-MX-DaliaNeural", "es-MX-JorgeNeural", "es-MX"),
    "es-es": ("es-ES-ElviraNeural", "es-ES-AlvaroNeural", "es-ES"),
    "es-ar": ("es-AR-ElenaNeural", "es-AR-TomasNeural", "es-AR"),
    "es-co": ("es-CO-SalomeNeural", "es-CO-GonzaloNeural", "es-CO"),
    "es": ("es-MX-DaliaNeural", "es-MX-JorgeNeural", "es-MX"),
    "en-us": ("en-US-JennyNeural", "en-US-AndrewNeural", "en-US"),
    "en-gb": ("en-GB-SoniaNeural", "en-GB-RyanNeural", "en-GB"),
    "en": ("en-US-JennyNeural", "en-US-AndrewNeural", "en-US"),
    "pt-br": ("pt-BR-FranciscaNeural", "pt-BR-AntonioNeural", "pt-BR"),
    "pt": ("pt-BR-FranciscaNeural", "pt-BR-AntonioNeural", "pt-BR"),
    "fr": ("fr-FR-DeniseNeural", "fr-FR-HenriNeural", "fr-FR"),
    "de": ("de-DE-KatjaNeural", "de-DE-ConradNeural", "de-DE"),
    "it": ("it-IT-ElsaNeural", "it-IT-DiegoNeural", "it-IT"),
}

TTS_MIN_INTERVAL_SEC = 1.0


class RateLimitError(Exception):
    """Raised when the external TTS service rate limit is hit after retries."""


def _acquire_tts_slot(min_interval: float = TTS_MIN_INTERVAL_SEC) -> None:
    """Enforce >= 1.0 s pacing across concurrent processes via atomic temp lock."""
    lock_dir = Path(tempfile.gettempdir())
    lock_file = lock_dir / "sos_onboarding_edge_tts.lock"
    stamp_file = lock_dir / "sos_onboarding_edge_tts.stamp"

    acquired = False
    deadline = time.monotonic() + 20.0
    while time.monotonic() < deadline:
        try:
            fd = os.open(str(lock_file), os.O_CREAT | os.O_EXCL | os.O_RDWR)
            os.close(fd)
            acquired = True
            break
        except FileExistsError:
            # Break stale lock older than 15s
            try:
                if time.time() - lock_file.stat().st_mtime > 15.0:
                    lock_file.unlink(missing_ok=True)
            except OSError:
                pass
            time.sleep(0.08)

    try:
        now = time.monotonic()
        last_ts = 0.0
        if stamp_file.exists():
            try:
                last_ts = float(stamp_file.read_text(encoding="utf-8").strip() or "0")
            except (OSError, ValueError):
                last_ts = 0.0
        # time.monotonic() is per-boot; use wall time fallback if process restarts differ
        wall_now = time.time()
        elapsed = wall_now - last_ts if last_ts > 1_000_000 else min_interval
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        try:
            stamp_file.write_text(f"{time.time():.6f}", encoding="utf-8")
        except OSError:
            pass
    finally:
        if acquired:
            lock_file.unlink(missing_ok=True)


def prepare_tts_text(text: str, lang: str) -> str:
    """Apply lightweight spoken-prosody cleanup without altering displayed transcripts."""
    s = text.replace("—", ", ")
    lang_l = lang.lower()
    if lang_l.startswith("es"):
        replacements = [
            (r"\bJNCI\b", "jota ene ce i"),
            (r"\bJCR\b", "jota ce erre"),
            (r"\bFPI\b", "efe pe i"),
            (r"\bEPI\b", "e pe i"),
        ]
        for pat, rep in replacements:
            s = re.sub(pat, rep, s)
    return re.sub(r"\s+,", ",", s).strip()


def resolve_voice_pair(
    lang: str,
    voice_a: str | None = None,
    voice_b: str | None = None,
) -> tuple[str, str, str]:
    """Return (female_voice, male_voice, web_speech_lang) for any language code."""
    key = lang.strip().lower().replace("_", "-")
    base = key.split("-")[0] if "-" in key else key
    if key in CURATED_VOICE_PAIRS:
        va, vb, ws = CURATED_VOICE_PAIRS[key]
    elif base in CURATED_VOICE_PAIRS:
        va, vb, ws = CURATED_VOICE_PAIRS[base]
    else:
        va, vb, ws = ("en-US-JennyNeural", "en-US-AndrewNeural", lang)
        try:
            import edge_tts  # type: ignore

            voices = asyncio.run(edge_tts.list_voices())
            matched = [v for v in voices if v["Locale"].lower().startswith(key)]
            if not matched:
                matched = [v for v in voices if v["Locale"].lower().startswith(base)]
            females = [v for v in matched if v.get("Gender") == "Female"]
            males = [v for v in matched if v.get("Gender") == "Male"]
            if matched:
                va = (females[0] if females else matched[0])["ShortName"]
                vb = (males[0] if males else matched[-1])["ShortName"]
                ws = matched[0]["Locale"]
        except Exception as exc:
            print(f"WARN: Dynamic edge-tts voice lookup failed ({exc}); using defaults.", file=sys.stderr)

    return (voice_a or va, voice_b or vb, ws)


def find_ffmpeg() -> str | None:
    """Locate ffmpeg across PATH or common Windows WinGet package directories."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    winget = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    if winget.exists():
        for cand in winget.rglob("ffmpeg.exe"):
            return str(cand)
    return None


def _synthesize_edge_turns(
    turns: list[dict[str, str]],
    lang: str,
    voice_a: str,
    voice_b: str,
    tmp_dir: Path,
) -> list[Path]:
    """Generate per-turn MP3 clips via edge-tts enforcing <=1 req/s and backoff."""
    import edge_tts  # type: ignore

    async def _save_turn(spoken: str, voice: str, out_mp3: Path) -> None:
        comm = edge_tts.Communicate(spoken, voice=voice, rate="+4%")
        await comm.save(str(out_mp3))

    mp3_paths: list[Path] = []
    first_speaker = turns[0].get("speaker", "") if turns else ""
    for idx, turn in enumerate(turns):
        speaker = turn.get("speaker", "")
        text = turn.get("text", "").strip()
        if not text:
            continue
        use_a = (speaker == first_speaker) or (idx % 2 == 0 and speaker == "")
        voice = voice_a if use_a else voice_b
        spoken = prepare_tts_text(text, lang)
        seg_mp3 = tmp_dir / f"turn_{idx:02d}.mp3"

        last_exc: Exception | None = None
        for attempt in range(3):
            _acquire_tts_slot()
            try:
                asyncio.run(_save_turn(spoken, voice, seg_mp3))
                last_exc = None
                break
            except Exception as exc:
                last_exc = exc
                msg = str(exc)
                wait = 1.5 * (2**attempt)
                print(
                    f"edge-tts attempt {attempt + 1}/3 failed for turn {idx} ({voice}): {msg}; retrying in {wait:.1f}s",
                    file=sys.stderr,
                )
                time.sleep(wait)
        if last_exc is not None:
            if "429" in str(last_exc):
                raise RateLimitError(f"edge-tts rate limited (<= 1 req/s): {last_exc}") from last_exc
            raise RuntimeError(f"edge-tts failed after 3 attempts: {last_exc}") from last_exc
        mp3_paths.append(seg_mp3)
    return mp3_paths


def _concatenate_with_ffmpeg(
    ffmpeg_exe: str,
    seg_mp3s: list[Path],
    tmp_dir: Path,
    out_wav: Path,
    out_mp3: Path,
) -> float:
    """Decode turn MP3s to 24kHz mono WAV with 0.28s gaps, then encode 128k MP3."""
    frames_list: list[bytes] = []
    params = (1, 2, 24000)
    silence_bytes = b"\x00" * (int(0.28 * params[2]) * params[0] * params[1])

    for idx, seg_mp3 in enumerate(seg_mp3s):
        seg_wav = tmp_dir / f"turn_{idx:02d}.wav"
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-loglevel", "error",
                "-i", str(seg_mp3),
                "-ar", str(params[2]), "-ac", "1", "-c:a", "pcm_s16le",
                str(seg_wav),
            ],
            check=True,
        )
        with wave.open(str(seg_wav), "rb") as w:
            cur_params = (w.getnchannels(), w.getsampwidth(), w.getframerate())
            if cur_params != params:
                raise RuntimeError(f"Mismatched WAV stream params: {cur_params} vs {params}")
            frames_list.append(w.readframes(w.getnframes()))
            if idx < len(seg_mp3s) - 1:
                frames_list.append(silence_bytes)

    with wave.open(str(out_wav), "wb") as out_w:
        out_w.setnchannels(params[0])
        out_w.setsampwidth(params[1])
        out_w.setframerate(params[2])
        out_w.writeframes(b"".join(frames_list))

    subprocess.run(
        [
            ffmpeg_exe, "-y", "-loglevel", "error",
            "-i", str(out_wav),
            "-c:a", "libmp3lame", "-b:a", "128k",
            str(out_mp3),
        ],
        check=True,
    )
    with wave.open(str(out_wav), "rb") as wf:
        return round(wf.getnframes() / float(wf.getframerate()), 1)


def _offline_local_tts_fallback(
    turns: list[dict[str, str]],
    lang: str,
    tmp_dir: Path,
    out_wav: Path,
) -> tuple[bool, str, float]:
    """Cross-platform offline fallback: Windows SAPI, then espeak-ng/piper if present."""
    if sys.platform == "win32":
        try:
            import win32com.client  # type: ignore

            sp = win32com.client.Dispatch("SAPI.SpVoice")
            voices = list(sp.GetVoices())
            lang_prefix = lang.split("-")[0].lower()
            matched = [
                v for v in voices
                if (lang_prefix == "es" and ("Spanish" in v.GetDescription() or v.GetAttribute("Language") in ("80A", "C0A", "100A", "2C0A")))
                or (lang_prefix == "en" and ("English" in v.GetDescription() or v.GetAttribute("Language") in ("409", "809")))
            ] or voices
            if matched:
                v_a, v_b = matched[0], matched[-1]
                frames_list: list[bytes] = []
                params = None
                silence_bytes = b""
                first_speaker = turns[0].get("speaker", "") if turns else ""
                for idx, turn in enumerate(turns):
                    seg_path = tmp_dir / f"sapi_{idx:02d}.wav"
                    vo = win32com.client.Dispatch("SAPI.SpVoice")
                    fs = win32com.client.Dispatch("SAPI.SpFileStream")
                    fs.Open(str(seg_path), 3, False)
                    vo.AudioOutputStream = fs
                    vo.Voice = v_a if turn.get("speaker") == first_speaker else v_b
                    vo.Rate = 1
                    vo.Speak(prepare_tts_text(turn.get("text", ""), lang))
                    fs.Close()
                    with wave.open(str(seg_path), "rb") as w:
                        cur_p = (w.getnchannels(), w.getsampwidth(), w.getframerate())
                        if params is None:
                            params = cur_p
                            silence_bytes = b"\x00" * (int(0.28 * params[2]) * params[0] * params[1])
                        if cur_p == params:
                            frames_list.append(w.readframes(w.getnframes()))
                            frames_list.append(silence_bytes)
                if params is not None and frames_list:
                    with wave.open(str(out_wav), "wb") as ow:
                        ow.setnchannels(params[0])
                        ow.setsampwidth(params[1])
                        ow.setframerate(params[2])
                        ow.writeframes(b"".join(frames_list))
                    with wave.open(str(out_wav), "rb") as wf:
                        sec = round(wf.getnframes() / float(wf.getframerate()), 1)
                    return True, "windows-sapi-fallback", sec
        except Exception as exc:
            print(f"WARN: Windows SAPI fallback failed: {exc}", file=sys.stderr)

    # Linux / macOS optional espeak-ng fallback
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if espeak:
        try:
            full_text = "\n".join(f"{t.get('speaker', '')}: {prepare_tts_text(t.get('text', ''), lang)}" for t in turns)
            txt_file = tmp_dir / "dialogue.txt"
            txt_file.write_text(full_text, encoding="utf-8")
            v_arg = lang.split("-")[0].lower()
            subprocess.run([espeak, "-v", v_arg, "-f", str(txt_file), "-w", str(out_wav)], check=True)
            if out_wav.exists() and out_wav.stat().st_size > 1000:
                with wave.open(str(out_wav), "rb") as wf:
                    sec = round(wf.getnframes() / float(wf.getframerate()), 1)
                return True, f"{Path(espeak).name}-fallback", sec
        except Exception as exc:
            print(f"WARN: espeak fallback failed: {exc}", file=sys.stderr)

    return False, "web-speech-only", 0.0


def synthesize_dialogue_audio(
    turns: list[dict[str, str]],
    lang: str,
    out_wav: Path,
    out_mp3: Path,
    voice_a: str | None = None,
    voice_b: str | None = None,
    reuse_existing: bool = False,
) -> dict[str, Any]:
    """Synthesize conversational audio with graceful degradation."""
    va, vb, ws_lang = resolve_voice_pair(lang, voice_a, voice_b)
    if not turns:
        return {"ok": False, "engine": "skipped-empty", "web_speech_lang": ws_lang, "wav": None, "mp3": None, "seconds": 0.0}

    if reuse_existing and (out_mp3.exists() or out_wav.exists()):
        sec = 0.0
        if out_wav.exists():
            with wave.open(str(out_wav), "rb") as wf:
                sec = round(wf.getnframes() / float(wf.getframerate()), 1)
        return {
            "ok": True,
            "engine": "reused-existing",
            "voices": [va, vb],
            "web_speech_lang": ws_lang,
            "wav": str(out_wav) if out_wav.exists() else None,
            "mp3": str(out_mp3) if out_mp3.exists() else None,
            "seconds": sec,
        }

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="rok_tts_"))
    ffmpeg_exe = find_ffmpeg()

    try:
        try:
            seg_mp3s = _synthesize_edge_turns(turns, lang, va, vb, tmp_dir)
            if seg_mp3s and ffmpeg_exe:
                sec = _concatenate_with_ffmpeg(ffmpeg_exe, seg_mp3s, tmp_dir, out_wav, out_mp3)
                return {
                    "ok": True,
                    "engine": f"edge-tts ({va} + {vb}) + ffmpeg",
                    "voices": [va, vb],
                    "web_speech_lang": ws_lang,
                    "wav": str(out_wav),
                    "mp3": str(out_mp3),
                    "seconds": sec,
                }
            if seg_mp3s:
                # Concatenate MP3 frames directly when ffmpeg is absent
                out_mp3.write_bytes(b"".join(p.read_bytes() for p in seg_mp3s))
                return {
                    "ok": True,
                    "engine": f"edge-tts ({va} + {vb}) mp3-only (no ffmpeg)",
                    "voices": [va, vb],
                    "web_speech_lang": ws_lang,
                    "wav": None,
                    "mp3": str(out_mp3),
                    "seconds": None,
                }
        except Exception as exc:
            print(f"WARN: Primary edge-tts unavailable ({exc}); trying offline TTS fallback.", file=sys.stderr)

        ok, engine, sec = _offline_local_tts_fallback(turns, lang, tmp_dir, out_wav)
        return {
            "ok": ok,
            "engine": engine,
            "voices": [va, vb],
            "web_speech_lang": ws_lang,
            "wav": str(out_wav) if ok and out_wav.exists() else None,
            "mp3": None,
            "seconds": sec,
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# 16:9 Light Intro PPTX Compiler (Standalone)
# ---------------------------------------------------------------------------

def _ppt_add_header(slide: Any, tag: str, title: str, subtitle: str, page_num: int, total_pages: int, footer_text: str) -> None:
    from pptx.dml.color import RGBColor as PptRGB
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches as PptIn, Pt as PptPt

    # Top navy banner + subtle teal rule
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptIn(0), PptIn(0), PptIn(13.333), PptIn(1.22))
    bg.fill.solid()
    bg.fill.fore_color.rgb = PptRGB(15, 23, 42)
    bg.line.fill.background()

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptIn(0), PptIn(1.22), PptIn(13.333), PptIn(0.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = PptRGB(20, 184, 166)
    bar.line.fill.background()

    tb_tag = slide.shapes.add_textbox(PptIn(0.45), PptIn(0.10), PptIn(12.4), PptIn(0.24))
    p_tag = tb_tag.text_frame.paragraphs[0]
    r_tag = p_tag.add_run()
    r_tag.text = tag.upper()
    r_tag.font.size = PptPt(10)
    r_tag.font.bold = True
    r_tag.font.color.rgb = PptRGB(94, 234, 212)

    tb_tit = slide.shapes.add_textbox(PptIn(0.45), PptIn(0.32), PptIn(12.4), PptIn(0.46))
    tf_tit = tb_tit.text_frame
    tf_tit.word_wrap = True
    p_tit = tf_tit.paragraphs[0]
    r_tit = p_tit.add_run()
    r_tit.text = title
    r_tit.font.size = PptPt(19)
    r_tit.font.bold = True
    r_tit.font.color.rgb = PptRGB(255, 255, 255)

    tb_sub = slide.shapes.add_textbox(PptIn(0.45), PptIn(0.80), PptIn(12.4), PptIn(0.34))
    tf_sub = tb_sub.text_frame
    tf_sub.word_wrap = True
    p_sub = tf_sub.paragraphs[0]
    r_sub = p_sub.add_run()
    r_sub.text = subtitle
    r_sub.font.size = PptPt(11.5)
    r_sub.font.color.rgb = PptRGB(203, 213, 225)

    # Bottom footer
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptIn(0.45), PptIn(7.06), PptIn(12.43), PptIn(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = PptRGB(203, 213, 225)
    line.line.fill.background()

    tb_f = slide.shapes.add_textbox(PptIn(0.45), PptIn(7.12), PptIn(10.8), PptIn(0.25))
    rf = tb_f.text_frame.paragraphs[0].add_run()
    rf.text = footer_text
    rf.font.size = PptPt(9.5)
    rf.font.color.rgb = PptRGB(100, 116, 139)

    tb_p = slide.shapes.add_textbox(PptIn(11.5), PptIn(7.12), PptIn(1.38), PptIn(0.25))
    pp = tb_p.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    rp = pp.add_run()
    rp.text = f"{page_num} / {total_pages}"
    rp.font.size = PptPt(9.5)
    rp.font.bold = True
    rp.font.color.rgb = PptRGB(51, 65, 85)


def _ppt_add_fitted_image(slide: Any, img_path: Path, left: float, top: float, box_w: float, box_h: float) -> None:
    from PIL import Image
    from pptx.util import Inches as PptIn

    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio_img = iw / max(1, ih)
    ratio_box = box_w / max(0.01, box_h)
    if ratio_img >= ratio_box:
        w = box_w
        h = w / ratio_img
    else:
        h = box_h
        w = h * ratio_img
    x = left + (box_w - w) / 2.0
    y = top + (box_h - h) / 2.0
    slide.shapes.add_picture(str(img_path), PptIn(x), PptIn(y), width=PptIn(w), height=PptIn(h))


def _ppt_add_card(
    slide: Any,
    left: float,
    top: float,
    width: float,
    height: float,
    card_title: str,
    bullets: list[dict[str, str]],
    bg_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    body_pt: float = 13.0,
) -> None:
    from pptx.dml.color import RGBColor as PptRGB
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches as PptIn, Pt as PptPt

    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, PptIn(left), PptIn(top), PptIn(width), PptIn(height))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = PptRGB(*bg_rgb)
    card.line.color.rgb = PptRGB(203, 213, 225)
    card.line.width = PptPt(1.0)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptIn(left), PptIn(top + 0.08), PptIn(0.08), PptIn(height - 0.16))
    bar.fill.solid()
    bar.fill.fore_color.rgb = PptRGB(*accent_rgb)
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(PptIn(left + 0.20), PptIn(top + 0.12), PptIn(width - 0.34), PptIn(height - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.space_after = PptPt(6)
    r0 = p0.add_run()
    r0.text = card_title
    r0.font.size = PptPt(14.5)
    r0.font.bold = True
    r0.font.color.rgb = PptRGB(*accent_rgb)

    for b in bullets[:3]:
        p = tf.add_paragraph()
        p.space_before = PptPt(3)
        p.space_after = PptPt(5)
        lead = (b.get("lead") or "").strip()
        txt = (b.get("text") or "").strip()
        if lead:
            rl = p.add_run()
            rl.text = f"• {lead} "
            rl.font.size = PptPt(body_pt)
            rl.font.bold = True
            rl.font.color.rgb = PptRGB(15, 23, 42)
            rt = p.add_run()
            rt.text = txt
            rt.font.size = PptPt(body_pt)
            rt.font.color.rgb = PptRGB(51, 65, 85)
        else:
            rt = p.add_run()
            rt.text = txt
            rt.font.size = PptPt(body_pt)
            rt.font.color.rgb = PptRGB(51, 65, 85)


def build_intro_pptx(spec: dict[str, Any], workdir: Path, out_pptx: Path, footer_text: str, lang: str) -> dict[str, Any]:
    """Build light 16:9 intro PPTX deck (<=8 slides) and audit geometry + speaker notes."""
    from pptx import Presentation
    from pptx.util import Inches as PptIn

    slides_spec = spec.get("slides", [])[:8]
    if not slides_spec:
        return {"skipped": True, "reason": "no slides in spec"}

    prs = Presentation()
    prs.slide_width = PptIn(13.333)
    prs.slide_height = PptIn(7.5)
    blank = prs.slide_layouts[6]

    tones = {
        "teal": ((240, 253, 250), (15, 118, 110)),
        "blue": ((239, 246, 255), (29, 78, 216)),
        "amber": ((255, 251, 235), (180, 83, 9)),
        "light": ((248, 250, 252), (51, 65, 85)),
    }
    card_title_default = "Puntos clave para comentar" if lang.lower().startswith("es") else "Key points for discussion"
    total = len(slides_spec)

    for idx, sl_spec in enumerate(slides_spec, 1):
        sl = prs.slides.add_slide(blank)
        _ppt_add_header(
            sl,
            sl_spec.get("tag", f"Slide {idx}"),
            sl_spec.get("title", ""),
            sl_spec.get("subtitle", ""),
            idx,
            total,
            footer_text,
        )

        img_rel = sl_spec.get("img_path")
        img_file = (workdir / img_rel).resolve() if img_rel else None
        cards_list = sl_spec.get("cards")

        if cards_list:
            if len(cards_list) == 2:
                coords = [(0.45, 1.44, 6.10, 5.46), (6.78, 1.44, 6.10, 5.46)]
                b_pt = 14.0
            else:
                coords = [
                    (0.45, 1.44, 6.10, 2.65),
                    (6.78, 1.44, 6.10, 2.65),
                    (0.45, 4.25, 6.10, 2.68),
                    (6.78, 4.25, 6.10, 2.68),
                ]
                b_pt = 13.0
            for c_spec, (lx, ty, wd, ht) in zip(cards_list, coords):
                bg_c, ac_c = tones.get(c_spec.get("tone", "teal"), tones["teal"])
                _ppt_add_card(sl, lx, ty, wd, ht, c_spec.get("title", ""), c_spec.get("bullets", []), bg_c, ac_c, body_pt=b_pt)
        elif idx == 1 and img_file and img_file.exists():
            _ppt_add_fitted_image(sl, img_file, 0.45, 1.38, 12.43, 3.35)
            tone_keys = ["teal", "blue", "amber"]
            for c_i, b in enumerate(sl_spec.get("bullets", [])[:3]):
                bg_c, ac_c = tones[tone_keys[c_i % 3]]
                _ppt_add_card(
                    sl,
                    0.45 + c_i * 4.20,
                    4.88,
                    4.03,
                    2.05,
                    (b.get("lead") or "").rstrip(":"),
                    [{"lead": "", "text": b.get("text", "")}],
                    bg_c,
                    ac_c,
                    body_pt=13.0,
                )
        elif img_file and img_file.exists():
            _ppt_add_fitted_image(sl, img_file, 0.45, 1.42, 7.60, 5.48)
            _ppt_add_card(
                sl,
                8.22,
                1.42,
                4.66,
                5.48,
                sl_spec.get("card_title") or card_title_default,
                sl_spec.get("bullets", [])[:3],
                tones["light"][0],
                tones["blue"][1],
                body_pt=13.0,
            )
        else:
            _ppt_add_card(
                sl,
                0.45,
                1.45,
                12.43,
                5.42,
                sl_spec.get("card_title") or card_title_default,
                sl_spec.get("bullets", [])[:3],
                tones["light"][0],
                tones["blue"][1],
                body_pt=15.0,
            )

        notes_txt = (sl_spec.get("notes") or "").strip()
        if notes_txt:
            sl.notes_slide.notes_text_frame.text = notes_txt

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))

    prs_chk = None
    for attempt in range(8):
        try:
            prs_chk = Presentation(str(out_pptx))
            break
        except Exception:
            if attempt == 7:
                raise
            time.sleep(0.4)
    assert prs_chk is not None
    return audit_pptx_geometry(prs_chk)


def audit_pptx_geometry(prs_chk: Any) -> dict[str, Any]:
    """Audit slide bounds, card/image overlaps, and speaker notes completeness."""
    layout_issues, peer_overlaps, note_errs = [], [], []
    pics = 0
    for s_idx, sl in enumerate(prs_chk.slides, 1):
        peers = []
        for sh in sl.shapes:
            l, t, w, h = sh.left / 914400, sh.top / 914400, sh.width / 914400, sh.height / 914400
            if l < -0.05 or t < -0.05 or (l + w) > 13.38 or (t + h) > 7.55:
                layout_issues.append((s_idx, sh.name))
            if sh.shape_type == 13:
                pics += 1
            if t >= 1.3 and w > 0.8 and h > 0.8 and (sh.shape_type == 13 or "Rounded Rectangle" in sh.name):
                peers.append((l, t, l + w, t + h, sh.name))
        for a_i in range(len(peers)):
            for b_i in range(a_i + 1, len(peers)):
                a, b = peers[a_i], peers[b_i]
                ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
                iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
                if ix > 0.02 and iy > 0.02:
                    peer_overlaps.append((s_idx, a[4], b[4]))
        nt = sl.notes_slide.notes_text_frame.text if sl.has_notes_slide else ""
        if len(nt.strip()) < 25:
            note_errs.append(s_idx)

    return {
        "slides": len(prs_chk.slides),
        "pics": pics,
        "layout_issues": layout_issues,
        "peer_overlaps": peer_overlaps,
        "note_errs": note_errs,
    }


# ---------------------------------------------------------------------------
# 2-Page Interactive Role Briefs (.md, .docx, .pdf)
# ---------------------------------------------------------------------------

def _add_inline_formatted_runs(p: Any, text: str, base_pt: float, rgb: tuple[int, int, int] = (15, 23, 42)) -> None:
    from docx.shared import Pt, RGBColor

    tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = p.add_run(tok[2:-2])
            r.bold = True
            r.font.color.rgb = RGBColor(*rgb)
        elif tok.startswith("*") and tok.endswith("*"):
            r = p.add_run(tok[1:-1])
            r.italic = True
            r.font.color.rgb = RGBColor(*rgb)
        elif tok.startswith("`") and tok.endswith("`"):
            r = p.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.color.rgb = RGBColor(30, 58, 138)
        else:
            r = p.add_run(tok)
            r.font.color.rgb = RGBColor(*rgb)
        r.font.size = Pt(base_pt)
        if not (tok.startswith("`") and tok.endswith("`")):
            r.font.name = "Calibri"


def _add_page_number_footer(section: Any) -> None:
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r._r.append(fld_begin)
    r._r.append(instr)
    r._r.append(fld_end)


def _add_response_box(doc: Any, placeholder: str, min_height_in: float = 0.65) -> None:
    from docx.enum.table import WD_ROW_HEIGHT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt

    tbl = doc.add_table(rows=1, cols=1)
    tbl.autofit = False
    tbl.columns[0].width = Inches(7.2)
    row = tbl.rows[0]
    row.height_rule = WD_ROW_HEIGHT.AT_LEAST
    row.height = Inches(min_height_in)
    cell = row.cells[0]
    cell.width = Inches(7.2)
    tcPr = cell._tc.get_or_add_tcPr()

    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), "F8FAFC")
    tcPr.append(shd)

    borders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "6")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), "CBD5E1")
        borders.append(b)
    tcPr.append(borders)

    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", "80"), ("bottom", "80"), ("left", "120"), ("right", "120")):
        m = OxmlElement(f"w:{side}")
        m.set(qn("w:w"), val)
        m.set(qn("w:type"), "dxa")
        tcMar.append(m)
    tcPr.append(tcMar)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    _add_inline_formatted_runs(p, f"*{placeholder}*", 8.7, (100, 116, 139))

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(2)


def export_docx_to_pdf(docx_path: Path) -> tuple[Path | None, str]:
    """Export .docx to .pdf via LibreOffice -> Word COM -> none."""
    pdf_path = docx_path.with_suffix(".pdf")
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        try:
            subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(docx_path.parent), str(docx_path)],
                check=True,
                capture_output=True,
                timeout=90,
            )
            if pdf_path.exists():
                return pdf_path, "libreoffice"
        except Exception as exc:
            print(f"WARN: LibreOffice PDF export failed ({exc}); trying Word COM.", file=sys.stderr)

    if sys.platform == "win32":
        try:
            import win32com.client  # type: ignore

            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            word.DisplayAlerts = 0
            doc = word.Documents.Open(str(docx_path.resolve()), ReadOnly=True)
            doc.SaveAs(str(pdf_path.resolve()), FileFormat=17)
            doc.Close(False)
            word.Quit()
            if pdf_path.exists():
                return pdf_path, "word-com"
        except Exception as exc:
            print(f"WARN: Word COM PDF export unavailable ({exc}).", file=sys.stderr)

    return None, "none"


def build_role_brief_files(role_spec: dict[str, Any], out_dir: Path, lang: str) -> dict[str, Any]:
    """Generate .md, 2-page interactive .docx, and .pdf (when engine available)."""
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.shared import Inches, Pt

    is_es = lang.lower().startswith("es")
    slug = role_spec["slug"]
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / f"{slug}.md"
    docx_path = out_dir / f"{slug}.docx"

    resp_prompt = "**Tu respuesta / observaciones:**" if is_es else "**Your response / notes:**"
    name_line = "**Nombre / institución:** _______________________________" if is_es else "**Name / affiliation:** _______________________________"
    deeper_hdr = "Dónde profundizar si lo necesitas" if is_es else "Where to go deeper if needed"
    box_hint = (
        "Escribe aquí tus comentarios, matices o sugerencias para el manuscrito..."
        if is_es
        else "Write your observations, clarifications, or suggested citations here..."
    )
    page2_tip = (
        "**Nombre y adscripción:** ___________________________________________   |   *Escribe tus respuestas directamente en los recuadros (o usa la pestaña interactiva Nivel 2 del Portal HTML para exportarlas en un clic).*"
        if is_es
        else "**Name & affiliation:** ___________________________________________   |   *Reply inside these boxes (or use the Portal HTML Role tab to autosave and export in one click).*"
    )

    lines = [
        f"# {role_spec['title']}",
        "",
        f"**{role_spec['subtitle']}**",
        "",
        role_spec["lead"],
        "",
        "---",
        "",
    ]
    for sec in role_spec.get("sections", []):
        lines.append(f"## {sec['heading']}")
        lines.append("")
        for b in sec.get("bullets", []):
            lines.append(f"- {b}")
        lines.append("")
    lines.append(f"## {role_spec['questions_title']}")
    lines.append("")
    lines.append(name_line)
    lines.append("")
    for q in role_spec.get("questions", []):
        lines.append(q)
        lines.append("")
        lines.append(f"> {resp_prompt} ")
        lines.append("")
    lines.append(f"## {deeper_hdr}")
    lines.append("")
    for lnk in role_spec.get("links", []):
        lines.append(f"- {lnk}")
    lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")

    # DOCX (Page 1 = findings; Page 2 = interactive response sheet)
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11.0)
    sec.left_margin = Inches(0.65)
    sec.right_margin = Inches(0.65)
    sec.top_margin = Inches(0.55)
    sec.bottom_margin = Inches(0.55)
    _add_page_number_footer(sec)

    p_t = doc.add_paragraph()
    p_t.paragraph_format.space_before = Pt(0)
    p_t.paragraph_format.space_after = Pt(2)
    _add_inline_formatted_runs(p_t, f"**{role_spec['title']}**", 13.5, (15, 23, 42))

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(5)
    _add_inline_formatted_runs(p_sub, f"*{role_spec['subtitle']}*", 9.5, (30, 58, 138))

    p_lead = doc.add_paragraph()
    p_lead.paragraph_format.space_before = Pt(1)
    p_lead.paragraph_format.space_after = Pt(6)
    p_lead.paragraph_format.line_spacing = 1.12
    _add_inline_formatted_runs(p_lead, role_spec["lead"], 9.5)

    for sec_obj in role_spec.get("sections", []):
        p_h = doc.add_paragraph()
        p_h.paragraph_format.space_before = Pt(7)
        p_h.paragraph_format.space_after = Pt(3)
        _add_inline_formatted_runs(p_h, f"**{sec_obj['heading']}**", 11.0, (30, 58, 138))
        for b in sec_obj.get("bullets", []):
            pb = doc.add_paragraph(style="List Bullet")
            pb.paragraph_format.space_before = Pt(1.5)
            pb.paragraph_format.space_after = Pt(3.2)
            pb.paragraph_format.line_spacing = 1.10
            _add_inline_formatted_runs(pb, b, 9.4)

    p_qh = doc.add_paragraph()
    p_qh.paragraph_format.page_break_before = True
    p_qh.paragraph_format.space_before = Pt(0)
    p_qh.paragraph_format.space_after = Pt(3)
    _add_inline_formatted_runs(p_qh, f"**{role_spec['questions_title']}**", 11.4, (15, 118, 110))

    p_tip = doc.add_paragraph()
    p_tip.paragraph_format.space_before = Pt(0)
    p_tip.paragraph_format.space_after = Pt(6)
    _add_inline_formatted_runs(p_tip, page2_tip, 8.7, (71, 85, 105))

    for q in role_spec.get("questions", []):
        pq = doc.add_paragraph()
        pq.paragraph_format.left_indent = Inches(0.16)
        pq.paragraph_format.first_line_indent = Inches(-0.16)
        pq.paragraph_format.space_before = Pt(2)
        pq.paragraph_format.space_after = Pt(2.5)
        pq.paragraph_format.line_spacing = 1.08
        _add_inline_formatted_runs(pq, q, 9.2)
        _add_response_box(doc, box_hint, min_height_in=0.66)

    p_lh = doc.add_paragraph()
    p_lh.paragraph_format.space_before = Pt(4)
    p_lh.paragraph_format.space_after = Pt(1.5)
    _add_inline_formatted_runs(p_lh, f"**{deeper_hdr}:**", 9.2, (100, 116, 139))
    for lnk in role_spec.get("links", []):
        pl = doc.add_paragraph()
        pl.paragraph_format.space_before = Pt(0)
        pl.paragraph_format.space_after = Pt(1.2)
        _add_inline_formatted_runs(pl, f"• {lnk}", 8.6, (71, 85, 105))

    doc.save(str(docx_path))
    pdf_path, pdf_engine = export_docx_to_pdf(docx_path)
    pdf_pages = None
    if pdf_path and pdf_path.exists():
        try:
            import pypdf  # type: ignore

            pdf_pages = len(pypdf.PdfReader(str(pdf_path)).pages)
        except Exception:
            pdf_pages = None

    return {
        "slug": slug,
        "md": str(md_path),
        "docx": str(docx_path),
        "pdf": str(pdf_path) if pdf_path else None,
        "pdf_engine": pdf_engine,
        "pdf_pages": pdf_pages,
    }
