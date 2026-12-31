""" "Hey JARVIS" on the Mac: Apple's speech recognition on the Mac itself (word.swift, its own small app), off until he says yes. Only the words after "Hey JARVIS" come here.
A voice in the room is not a yes: whatever waits for his OK keeps waiting for his tap. The answer comes as a notice, and aloud when it is one of the ready-made lines."""
import pathlib, re, threading, time
from .. import store, tools_mac as m
from ..tools import Refused
from . import ears

PART = {"source": pathlib.Path(__file__).with_name("word.swift"), "bundle": "io.github.dcondax1-wq.olympus-ear", "name": "Olympus Ear", "resets": ("Microphone", "SpeechRecognition"), "why": {
    "NSMicrophoneUsageDescription": "To hear Hey JARVIS. The sound stays on this Mac and is never stored.", "NSSpeechRecognitionUsageDescription": "To understand what you say after Hey JARVIS, on this Mac only."}}
WHY = {"speech": "Allow speech recognition: System Settings, Privacy & Security, Speech Recognition, Olympus Ear.", "ondevice": "This Mac cannot understand speech by itself yet. System Settings, Keyboard, Dictation: turn it on in English, let it load, then say it again. I do not send your voice to anybody.",
       "permission": "Allow the microphone: System Settings, Privacy & Security, Microphone, Olympus Ear.", "microphone": "I found no working microphone. Trying again every minute."}
YES = re.compile(r"(?:(?:hey |ok |okay )?(?:jarvis|friday|edith)[ ,.!]*)?(?:(?:yes|yeah|yep|yup|confirm(?:ed)?|approved?|allow)\b.*|(?:(?:yes|yeah|yep|yup|sure|ok|okay|go ahead|do it|confirm(?:ed)?|approved?|allow(?: it)?|i agree|send it|absolutely|please)\b[ ,.!]*)+)", re.I)
STATE = {"on": False, "why": "", "heard": 0}
_stop, _thread, _guard, _last = threading.Event(), None, threading.Lock(), {"t": -99.0}


def ready(): return "Hey JARVIS in the room works on a Mac. On this one say two claps, or tap the microphone." if m.WIN else ears.ready()
def status(): return STATE["why"] or (f"Listening for Hey JARVIS. Heard {STATE['heard']} time{'s' * (STATE['heard'] != 1)} since the start. The sound stays on this Mac." if STATE["on"] else "Opening the microphone.")


def heard(text):
    """the words after "Hey JARVIS" -> what he answered"""
    t = " ".join(str(text).split())[:300]; STATE["heard"] += 1
    if not t:
        if time.monotonic() - _last["t"] < 10: return ""
        _last["t"] = time.monotonic(); return ears.wake()
    if YES.fullmatch(t): say = "For a yes I need your tap on the screen. Any voice in the room could say it."
    else:
        from .. import server
        say = server.say("jarvis", t).get("say") or "Done."
    m.notify("JARVIS", say[:240]); ears.aloud(say); return say


def listen(sound, stop):
    for b in sound(stop):
        if stop.is_set(): return
        threading.Thread(target=safe, args=(b.decode("utf-8", "replace"),), daemon=True).start()
def safe(t):
    try: heard(t)
    except Exception as e: store.log("jarvis", f"Hey JARVIS hit a fault: {type(e).__name__}", level="error")


def loop(stop):
    def sound(s):
        STATE.update(on=True, why=""); yield from ears.mac_sound(s, PART)
    while not stop.is_set():
        wait = 60
        try: listen(sound, stop); wait = 3
        except ears.Off: store.meta("word", None); store.log("jarvis", "You turned Hey JARVIS off."); return
        except Refused as e:
            STATE["why"] = WHY.get(str(e), str(e))
            if str(e) in ("ondevice", "speech"): store.meta("word", None); store.log("jarvis", STATE["why"], level="warn"); m.notify("JARVIS", STATE["why"]); return          # asking again every minute would not help
        except Exception as e: STATE["why"] = "The listener stopped. Trying again in a minute."; store.log("jarvis", f"Hey JARVIS stopped: {type(e).__name__}: {e}", level="warn")
        finally: STATE["on"] = False
        stop.wait(wait)


def tend():
    """once a second, from tools_mac.start(): the microphone is open exactly while he wants it and nothing is stopped"""
    global _thread
    with _guard:
        want = bool(m.MAC and store.meta("word") and not store.meta("stop"))
        if want and not (_thread and _thread.is_alive()): _stop.clear(); _thread = threading.Thread(target=loop, args=(_stop,), daemon=True); _thread.start()
        elif not want and _thread and _thread.is_alive(): _stop.set(); _thread.join(5)
def close(): _stop.set(); _thread and _thread.join(3)
