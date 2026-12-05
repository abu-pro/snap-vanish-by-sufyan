"""
Snap Vanish by Sufyan — PC App (Windows)
=========================================
Virtual camera app: tumhari asal webcam ko beech mein process karke
aik VIRTUAL camera bana deti hai. Phir WhatsApp Desktop, Zoom, Teams,
Discord, Meet — jahan bhi camera select hota hai, wahan
"OBS Virtual Camera" chun lo, har jagah yehi effect chalega.

Effect wohi purana: Background Capture -> snap/taali -> dust ban kar
gayab (mic bhi band, agar VB-Cable laga ho) -> dobara snap -> wapas.

Zaroori cheezein:
  - EXE version mein sab andar hai — virtual camera (UnityCapture) pehli
    dafa khud register ho jata hai (aik UAC Yes lagega), OBS ki zaroorat nahi
  - Script se chalao to: Python packages requirements.txt mein (setup.bat)
  - Optional: VB-Cable (free) — is se mic bhi auto band ho jayega
"""

import time
import random
import numpy as np
import cv2

W, H = 640, 360          # process/output size
SW, SH = 320, 180        # mask ka chhota size
MAX_PARTICLES = 3500
VANISH_MS = 1500
APPEAR_MS = 1300


def _clamp01(v):
    return 0.0 if v < 0 else (1.0 if v > 1 else v)


def _ease(p):
    return 2 * p * p if p < 0.5 else 1 - ((-2 * p + 2) ** 2) / 2


class VanishEngine:
    """Camera-independent effect engine — frame do, processed frame lo."""

    def __init__(self):
        self.mode = 'live'           # live | vanishing | gone | appearing
        self.bg_small = None         # (SH, SW, 3) uint8
        self.bg_full = None          # (H, W, 3) uint8
        self.dissolve = None         # (SH, SW) float32
        self.prev_p = 0.0
        self.t0 = 0.0
        self.particles = []          # dicts: x,y,vx,vy,age,life,size,color(BGR)
        self.has_bg = False

    # ---------- controls ----------
    def capture_background(self, frame_bgr):
        self.bg_full = frame_bgr.copy()
        self.bg_small = cv2.resize(frame_bgr, (SW, SH))
        self.has_bg = True

    def start_vanish(self, now_ms):
        if not self.has_bg or self.mode != 'live':
            return False
        self.dissolve = np.random.rand(SH, SW).astype(np.float32)
        self.prev_p = 0.0
        self.particles = []
        self.mode = 'vanishing'
        self.t0 = now_ms
        return True

    def start_appear(self, now_ms):
        if self.mode != 'gone':
            return False
        if self.dissolve is None:
            self.dissolve = np.random.rand(SH, SW).astype(np.float32)
        self.prev_p = 0.0
        self.mode = 'appearing'
        self.t0 = now_ms
        return True

    def toggle(self, now_ms):
        if self.mode == 'live':
            return 'vanish' if self.start_vanish(now_ms) else None
        if self.mode == 'gone':
            return 'appear' if self.start_appear(now_ms) else None
        return None

    # ---------- Shadow Clone ----------
    def start_clones(self, now_ms):
        if not self.has_bg or self.mode != 'live':
            return False
        self.mode = 'clones'
        return True

    def stop_clones(self):
        if self.mode == 'clones':
            self.mode = 'live'
            return True
        return False

    def _person_alpha(self, frame_bgr):
        cur_small = cv2.resize(frame_bgr, (SW, SH))
        diff = cv2.absdiff(cur_small, self.bg_small)
        strength = diff.sum(axis=2).astype(np.float32)
        a = np.clip((strength - 55.0) / 90.0, 0.0, 1.0)
        return cur_small, a

    def _paste_shifted(self, base, layer, alpha, dx):
        """layer ko dx pixels side par alpha ke sath chipkao (wrap nahi hota)."""
        out = base.copy()
        h, w = base.shape[:2]
        if dx >= w or dx <= -w:
            return out
        if dx >= 0:
            dst = out[:, dx:]
            src_l, src_a = layer[:, :w - dx], alpha[:, :w - dx]
        else:
            dst = out[:, :w + dx]
            src_l, src_a = layer[:, -dx:], alpha[:, -dx:]
        a3 = src_a[..., None]
        dst[:] = (src_l.astype(np.float32) * a3 + dst.astype(np.float32) * (1.0 - a3)).astype(np.uint8)
        return out

    def _clones_frame(self, frame_bgr):
        cur_small, a = self._person_alpha(frame_bgr)
        person = a > 0.45
        if not person.any():
            return frame_bgr
        # clone sirf wahan jahan asal banda nahi — pehle background par rakho
        base = np.where(person[..., None], self.bg_small, cur_small).astype(np.uint8)
        base = self._paste_shifted(base, cur_small, a, -58)
        base = self._paste_shifted(base, cur_small, a, 58)
        out = cv2.resize(base, (W, H), interpolation=cv2.INTER_LINEAR)
        # asal banda sab se upar (taake clone us ke peeche lagay)
        full = cv2.resize(frame_bgr, (W, H))
        a_full = cv2.resize(a, (W, H))[..., None]
        out = (full.astype(np.float32) * a_full + out.astype(np.float32) * (1.0 - a_full)).astype(np.uint8)
        return out

    def poof(self, frame_bgr):
        """Clone wali jagah par safed dhuwan (poof) ke zarraat."""
        _, a = self._person_alpha(frame_bgr)
        ys, xs = np.nonzero(a > 0.45)
        if len(xs) == 0:
            return
        cx, cy = xs.mean() / SW * W, ys.mean() / SH * H
        for center_x in (cx - 185, cx + 185):
            for _ in range(70):
                self.particles.append({
                    'x': center_x + random.uniform(-35, 35),
                    'y': cy + random.uniform(-60, 60),
                    'vx': random.uniform(-0.9, 0.9), 'vy': random.uniform(-0.9, 0.4),
                    'age': 0, 'life': random.randint(20, 38),
                    'size': random.randint(4, 8), 'color': (215, 215, 215)})

    # ---------- per-frame ----------
    def process(self, frame_bgr, now_ms):
        if self.mode == 'live':
            if self.particles:                       # poof ke zarraat live par bhi dikhao
                out = frame_bgr.copy()
                self._draw_particles(out)
                return out
            return frame_bgr
        if self.mode == 'clones':
            out = self._clones_frame(frame_bgr)
            self._draw_particles(out)
            return out
        if self.mode == 'gone':
            out = self.bg_full.copy()
            self._draw_particles(out)
            return out

        dur = VANISH_MS if self.mode == 'vanishing' else APPEAR_MS
        p = _ease(_clamp01((now_ms - self.t0) / dur))
        out = self._composite(frame_bgr, p, reverse=(self.mode == 'appearing'))
        self._draw_particles(out)
        if p >= 1.0:
            if self.mode == 'vanishing':
                self.mode = 'gone'
            else:
                self.mode = 'live'
                self.particles = []
        return out

    def _composite(self, frame_bgr, p, reverse):
        cur_small = cv2.resize(frame_bgr, (SW, SH))
        diff = cv2.absdiff(cur_small, self.bg_small)
        strength = diff.sum(axis=2).astype(np.float32)          # 0..765
        a = np.clip((strength - 55.0) / 90.0, 0.0, 1.0)         # person-ness 0..1
        person = a > 0.45
        if not reverse:
            visible = person & (self.dissolve >= p)
            newly = person & (self.dissolve > self.prev_p) & (self.dissolve <= p)
        else:
            visible = person & ((1.0 - self.dissolve) <= p)
            newly = person & ((1.0 - self.dissolve) > self.prev_p) & ((1.0 - self.dissolve) <= p)
        self._spawn(cur_small, newly, reverse)

        alpha = np.where(visible, 1.0, np.where(a > 0.15, a / 0.45, 0.0)).astype(np.float32)
        comp = (cur_small.astype(np.float32) * alpha[..., None]
                + self.bg_small.astype(np.float32) * (1.0 - alpha[..., None]))
        self.prev_p = p
        return cv2.resize(comp.astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)

    def _spawn(self, cur_small, mask, reverse):
        ys, xs = np.nonzero(mask)
        if len(xs) == 0:
            return
        room = MAX_PARTICLES - len(self.particles)
        if room <= 0:
            return
        idx = np.random.permutation(len(xs))
        take = idx[:max(0, int(min(len(xs) * 0.35, room)))]
        for i in take:
            x, y = int(xs[i]), int(ys[i])
            b, g, r = (int(v) for v in cur_small[y, x])
            if reverse:
                self.particles.append({
                    'x': (x + 0.5) / SW * W + random.uniform(-15, 15),
                    'y': (y + 0.5) / SH * H - random.uniform(0, 25),
                    'vx': random.uniform(-0.15, 0.15), 'vy': random.uniform(0.3, 0.8),
                    'age': 0, 'life': random.randint(25, 50),
                    'size': random.randint(2, 3), 'color': (b, g, r)})
            else:
                self.particles.append({
                    'x': (x + 0.5) / SW * W, 'y': (y + 0.5) / SH * H,
                    'vx': random.uniform(-0.35, 0.35), 'vy': random.uniform(-1.8, -0.4),
                    'age': 0, 'life': random.randint(45, 90),
                    'size': random.randint(2, 3), 'color': (b, g, r)})

    def _draw_particles(self, out):
        alive = []
        for pt in self.particles:
            pt['age'] += 1
            if pt['age'] >= pt['life']:
                continue
            pt['x'] += pt['vx']
            pt['y'] += pt['vy']
            pt['vx'] += 0.004
            pt['vy'] -= 0.002
            fade = 1.0 - pt['age'] / pt['life']
            col = tuple(int(c * fade + 40 * (1 - fade)) for c in pt['color'])
            x, y, s = int(pt['x']), int(pt['y']), pt['size']
            cv2.rectangle(out, (x, y), (x + s, y + s), col, -1)
            alive.append(pt)
        self.particles = alive


# =====================================================================
#  Jutsu FX — Rasengan (khuli hatheli) + Chidori (band mutthi)
#  Tareeqa un projects se parh kar jo pehle ban chuke hain:
#   - camzymb/Rasengan: hatheli kholo to charge, band karo to release
#   - ceparadise168/motion-control: landmark 9 = haath ka center,
#     Chidori = center se nikli be-tarteeb bijli ki lines (har frame nayi)
#   - Gestura (Python): palm center + particles wala same khayal
# =====================================================================

def draw_rasengan(frame, center, radius, charge, t_ms):
    """Ghunti hui neeli chakra gend — additive glow ke sath."""
    overlay = np.zeros_like(frame)
    cx, cy = int(center[0]), int(center[1])
    R = max(12.0, radius * (0.55 + 0.75 * float(charge)))
    cv2.circle(overlay, (cx, cy), int(R * 1.6), (90, 40, 10), -1)        # bahri glow
    cv2.circle(overlay, (cx, cy), int(R * 1.15), (190, 130, 35), -1)     # neela hissa
    cv2.circle(overlay, (cx, cy), int(R * 0.72), (255, 205, 95), -1)     # andar ki teh
    cv2.circle(overlay, (cx, cy), int(R * 0.38), (255, 245, 225), -1)    # safed core
    # ghumtay hue spiral baazu
    for arm in range(4):
        pts = []
        for k in range(14):
            frac = k / 13.0
            ang = t_ms * 0.012 + arm * 1.571 + frac * 2.7
            r = R * (0.15 + 0.8 * frac)
            pts.append((int(cx + np.cos(ang) * r), int(cy + np.sin(ang) * r * 0.92)))
        cv2.polylines(overlay, [np.array(pts)], False, (255, 255, 205), 2)
    # gird ghumtay zarraat
    for i in range(6):
        ang = t_ms * 0.02 + i * 1.047
        x, y = int(cx + np.cos(ang) * R * 1.12), int(cy + np.sin(ang) * R * 1.12)
        cv2.circle(overlay, (x, y), 2, (255, 255, 255), -1)
    if charge < 1.0:
        overlay = cv2.convertScaleAbs(overlay, alpha=0.55 + 0.45 * float(charge))
    glow = cv2.GaussianBlur(overlay, (0, 0), 10)
    out = cv2.add(frame, glow)
    return cv2.add(out, overlay)


def draw_chidori(frame, center, radius, t_ms):
    """Haath ke gird karakti bijli — har frame nayi be-tarteeb lines."""
    overlay = np.zeros_like(frame)
    cx, cy = int(center[0]), int(center[1])
    R = max(18.0, radius * 1.5)
    cv2.circle(overlay, (cx, cy), int(radius * 0.55), (210, 130, 45), -1)
    for _ in range(16):
        ang = random.uniform(0, 6.283)
        length = R * random.uniform(0.7, 1.55)
        ex, ey = cx + np.cos(ang) * length, cy + np.sin(ang) * length
        pts = [(cx, cy)]
        for s in (0.33, 0.66):
            pts.append((int(cx + (ex - cx) * s + random.uniform(-9, 9)),
                        int(cy + (ey - cy) * s + random.uniform(-9, 9))))
        pts.append((int(ex), int(ey)))
        arr = np.array(pts)
        cv2.polylines(overlay, [arr], False, (255, 160, 70), 3)          # neeli chamak
        cv2.polylines(overlay, [arr], False, (255, 255, 255), 1)         # safed core
    glow = cv2.GaussianBlur(overlay, (0, 0), 8)
    out = cv2.add(frame, glow)
    return cv2.add(out, overlay)


class HandFX:
    """MediaPipe Hands: khuli hatheli = Rasengan, band mutthi = Chidori."""
    TIPS = (8, 12, 16, 20)
    PIPS = (6, 10, 14, 18)

    def __init__(self):
        self.ok = False
        self.hands = None
        self.charge = {}
        try:
            import mediapipe as mp
            self.hands = mp.solutions.hands.Hands(
                max_num_hands=2, model_complexity=0,
                min_detection_confidence=0.5, min_tracking_confidence=0.5)
            self.ok = True
        except Exception:
            self.ok = False

    @staticmethod
    def classify(lm):
        """lm: (21,2) pixel coordinates -> (gesture, center, scale)."""
        wrist = lm[0]
        extended = 0
        for t, p in zip(HandFX.TIPS, HandFX.PIPS):
            if np.linalg.norm(lm[t] - wrist) > np.linalg.norm(lm[p] - wrist) * 1.08:
                extended += 1
        center = lm[[0, 5, 9, 13, 17]].mean(axis=0)
        scale = float(np.linalg.norm(lm[9] - wrist))
        if extended >= 3:
            gesture = 'rasengan'
        elif extended == 0:
            gesture = 'chidori'
        else:
            gesture = None
        return gesture, center, scale

    def apply(self, frame, now_ms, hands_lm=None):
        if hands_lm is None:
            if not self.ok:
                return frame
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = self.hands.process(rgb)
            hands_lm = []
            if res.multi_hand_landmarks:
                for hl in res.multi_hand_landmarks:
                    hands_lm.append(np.array(
                        [[p.x * frame.shape[1], p.y * frame.shape[0]] for p in hl.landmark],
                        dtype=np.float32))
        out = frame
        for idx, lm in enumerate(hands_lm):
            gesture, center, scale = self.classify(lm)
            if gesture == 'rasengan':
                self.charge[idx] = min(1.0, self.charge.get(idx, 0.0) + 0.06)
                out = draw_rasengan(out, center, scale, self.charge[idx], now_ms)
            elif gesture == 'chidori':
                self.charge[idx] = 0.0
                out = draw_chidori(out, center, scale, now_ms)
            else:
                self.charge[idx] = max(0.0, self.charge.get(idx, 0.0) - 0.12)
        return out


# =====================================================================
#  Virtual camera khud setup karna (EXE ke liye)
#  OBS na ho to sath rakhi UnityCapture DLL ko register kar dete hain —
#  sirf pehli dafa aik UAC (Yes/No) ayega, us ke baad hamesha tayyar.
# =====================================================================

def _resource_path(rel):
    import os, sys
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def ensure_virtual_camera():
    """Virtual camera tayyar hai to True; pehle bundled DLL register karne ki koshish."""
    import os, shutil, time
    try:
        import pyvirtualcam
    except Exception:
        return False

    def probe():
        try:
            cam = pyvirtualcam.Camera(width=64, height=64, fps=5)
            cam.close()
            return True
        except Exception:
            return False

    if probe():
        return True
    try:
        dll_src = _resource_path(os.path.join('vcam', 'UnityCaptureFilter64.dll'))
        if not os.path.exists(dll_src):
            return False
        dest_dir = os.path.join(os.environ.get('LOCALAPPDATA', '.'), 'SnapVanish')
        os.makedirs(dest_dir, exist_ok=True)
        dll_dst = os.path.join(dest_dir, 'UnityCaptureFilter64.dll')
        if not os.path.exists(dll_dst):
            shutil.copy(dll_src, dll_dst)
        import ctypes
        ctypes.windll.shell32.ShellExecuteW(
            None, 'runas', 'regsvr32.exe', '/s "' + dll_dst + '"', None, 1)
        for _ in range(6):
            time.sleep(1.0)
            if probe():
                return True
        return False
    except Exception:
        return False


# =====================================================================
#  App hissa (camera + virtual camera + mic + window) — sirf chalane par
# =====================================================================

def run_app():
    import threading
    import queue
    import tkinter as tk
    from PIL import Image, ImageTk

    state = {
        'engine': VanishEngine(),
        'running': True,
        'want_capture': False,
        'want_toggle': False,
        'want_clones': False,
        'jutsu': True,
        'handfx': HandFX(),
        'mic_muted': False,
        'peak': 0.0,
        'vcam_ok': False,
        'cable_ok': False,
        'status': 'Camera khul raha hai…',
        'latest': None,
    }
    events = queue.Queue()

    # ---------- audio: snap detection + (optional) VB-Cable mic gate ----------
    def audio_worker():
        try:
            import sounddevice as sd
        except Exception:
            return
        # snap sunne ke liye default mic
        try:
            def cb(indata, frames, tinfo, status_):
                peak = float(np.abs(indata).max()) if indata.size else 0.0
                state['peak'] = peak
                now = time.time() * 1000
                if peak > 0.6 and getattr(cb, '_prev', 0) < 0.22 and now - getattr(cb, '_last', 0) > 1300:
                    cb._last = now
                    events.put('snap')
                cb._prev = peak
            stream = sd.InputStream(channels=1, callback=cb, blocksize=1024)
            stream.start()
            state['mic_ok'] = True
        except Exception:
            state['mic_ok'] = False

        # VB-Cable mila to mic ko us se guzaaro taake vanish par mic band ho
        try:
            devs = sd.query_devices()
            out_idx = next(i for i, d in enumerate(devs)
                           if 'cable input' in d['name'].lower() and d['max_output_channels'] > 0)
            def gate(indata, outdata, frames, tinfo, status_):
                if state['mic_muted']:
                    outdata[:] = 0
                else:
                    outdata[:] = indata
            # asal mic se parho, VB-Cable ko sunao — apps CABLE Output ko mic mante hain
            mic_to_cable = sd.Stream(device=(sd.default.device[0], out_idx), channels=1,
                                     callback=gate, blocksize=1024)
            mic_to_cable.start()
            state['cable_ok'] = True
            state['cable_note'] = 'VB-Cable mila ✓ Apps mein mic "CABLE Output" rakho'
        except Exception:
            state['cable_ok'] = False

    # ---------- camera + virtual camera worker ----------
    def camera_worker():
        eng = state['engine']
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, W)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
        if not cap.isOpened():
            state['status'] = 'Webcam nahi mili — camera check karo'
            return
        state['status'] = 'Camera tayyar ✓ Pehle frame se bahir ja kar Background Capture karo'

        cam = None
        try:
            import pyvirtualcam
            if ensure_virtual_camera():
                cam = pyvirtualcam.Camera(width=W, height=H, fps=30,
                                          fmt=pyvirtualcam.PixelFormat.RGB)
                state['vcam_ok'] = True
                state['vcam_name'] = cam.device
            else:
                state['vcam_ok'] = False
                state['vcam_name'] = 'Virtual camera setup nahi hua'
        except Exception:
            state['vcam_ok'] = False
            state['vcam_name'] = 'Virtual camera nahi mili'

        while state['running']:
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.03)
                continue
            frame = cv2.resize(frame, (W, H))
            now = time.time() * 1000

            while not events.empty():
                ev = events.get()
                if ev == 'snap':
                    act = eng.toggle(now)
                    if act == 'vanish':
                        state['mic_muted'] = True
                        state['status'] = 'Snap! Dust ban gaye — mic band 🔇 Dobara snap = wapas'
                    elif act == 'appear':
                        state['mic_muted'] = False
                        state['status'] = 'Wapas aa rahe ho — mic ON 🎙️'
                    elif not eng.has_bg:
                        state['status'] = 'Pehle Background Capture karo!'
            if state['want_capture']:
                state['want_capture'] = False
                eng.capture_background(frame)
                state['status'] = 'Background save ho gaya ✓ Ab frame mein aao aur snap karo'
            if state['want_toggle']:
                state['want_toggle'] = False
                act = eng.toggle(now)
                if act == 'vanish':
                    state['mic_muted'] = True
                    state['status'] = 'Dust ban rahe ho… mic band 🔇'
                elif act == 'appear':
                    state['mic_muted'] = False
                    state['status'] = 'Wapas ban rahe ho… mic ON 🎙️'
                elif not eng.has_bg:
                    state['status'] = 'Pehle Background Capture karo!'
            if state['want_clones']:
                state['want_clones'] = False
                if eng.mode == 'live':
                    if eng.start_clones(now):
                        eng.poof(frame)
                        state['status'] = 'Shadow Clone Jutsu! 👥 Dobara dabao to clone poof ho jayenge'
                    elif not eng.has_bg:
                        state['status'] = 'Pehle Background Capture karo!'
                elif eng.mode == 'clones':
                    eng.poof(frame)
                    eng.stop_clones()
                    state['status'] = 'Clone gayab — poof! 💨'

            out = eng.process(frame, now)
            if state['jutsu'] and state['handfx'].ok:
                try:
                    out = state['handfx'].apply(out, now)
                except Exception:
                    pass
            state['latest'] = out
            if cam is not None:
                cam.send(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
                cam.sleep_until_next_frame()
            else:
                time.sleep(1 / 30)

        cap.release()
        if cam is not None:
            cam.close()

    # ---------- UI ----------
    root = tk.Tk()
    root.title('Snap Vanish by Sufyan')
    root.configure(bg='#12121a')
    root.resizable(False, False)

    tk.Label(root, text='🫰 Snap Vanish — by Sufyan', bg='#12121a', fg='white',
             font=('Segoe UI', 15, 'bold')).pack(pady=(12, 2))
    preview = tk.Label(root, bg='black')
    preview.pack(padx=14, pady=6)
    status_lbl = tk.Label(root, text='', bg='#12121a', fg='#ffd34d',
                          font=('Segoe UI', 11, 'bold'), wraplength=620)
    status_lbl.pack(pady=(2, 4))
    meter = tk.Canvas(root, width=620, height=10, bg='#23232e', highlightthickness=0)
    meter.pack(pady=(0, 8))
    meter_bar = meter.create_rectangle(0, 0, 0, 10, fill='#57e389', width=0)

    btns = tk.Frame(root, bg='#12121a')
    btns.pack(pady=(0, 6))
    tk.Button(btns, text='📷  Background Capture', bg='#ffd34d', fg='#111',
              font=('Segoe UI', 11, 'bold'), relief='flat', padx=14, pady=7,
              command=lambda: state.update(want_capture=True)).pack(side='left', padx=5)
    tk.Button(btns, text='✨  Vanish / Wapas', bg='#c792ff', fg='#111',
              font=('Segoe UI', 11, 'bold'), relief='flat', padx=14, pady=7,
              command=lambda: state.update(want_toggle=True)).pack(side='left', padx=5)
    tk.Button(btns, text='👥  Shadow Clone', bg='#7dd87d', fg='#111',
              font=('Segoe UI', 11, 'bold'), relief='flat', padx=14, pady=7,
              command=lambda: state.update(want_clones=True)).pack(side='left', padx=5)
    tk.Button(btns, text='🌀  Jutsu FX On/Off', bg='#ffb84d', fg='#111',
              font=('Segoe UI', 11, 'bold'), relief='flat', padx=14, pady=7,
              command=lambda: state.update(jutsu=not state['jutsu'])).pack(side='left', padx=5)

    info = tk.Label(root, text='', bg='#12121a', fg='#9a9aad',
                    font=('Segoe UI', 9), justify='center')
    info.pack(pady=(0, 12))

    threading.Thread(target=audio_worker, daemon=True).start()
    threading.Thread(target=camera_worker, daemon=True).start()

    def refresh():
        if state['latest'] is not None:
            img = Image.fromarray(cv2.cvtColor(state['latest'], cv2.COLOR_BGR2RGB))
            photo = ImageTk.PhotoImage(img)
            preview.configure(image=photo)
            preview.image = photo
        status_lbl.configure(text=state['status'])
        meter.coords(meter_bar, 0, 0, min(620, state['peak'] * 800), 10)
        vcam_line = ('📷 Virtual Camera: ' + state.get('vcam_name', '…')) if state['vcam_ok'] \
            else '📷 Virtual camera setup nahi hua — app dobara chalao, pehli dafa UAC par Yes dabana hoga'
        cable_line = state.get('cable_note', '🎤 Mic auto-band ke liye VB-Cable (free) lagao — warna mic app se band karna hoga')
        jutsu_line = '🌀 Jutsu FX tayyar: khuli hatheli = Rasengan, band mutthi = Chidori' if state['handfx'].ok \
            else '🌀 Jutsu FX band hai: mediapipe nahi mila — Python 3.12 par SETUP dobara chalao'
        info.configure(text=vcam_line + '\n' + cable_line + '\n' + jutsu_line +
                       '\nApps (WhatsApp/Zoom/Meet) mein camera "' +
                       (state.get('vcam_name', '—') if state['vcam_ok'] else '—') + '" select karo')
        if state['running']:
            root.after(33, refresh)

    def on_close():
        state['running'] = False
        root.destroy()

    root.protocol('WM_DELETE_WINDOW', on_close)
    refresh()
    root.mainloop()


if __name__ == '__main__':
    run_app()
