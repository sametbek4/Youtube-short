#!/usr/bin/env python3
"""Tek bir YouTube Shorts videosu üretir.

Kullanım: python3 scripts/make_short.py configs/01_ask_not.json
(src/transcript yolları proje köküne göredir; "batch" alanı çıktıyı out/<batch>/ altına koyar)

Config alanları:
  id, src, transcript, start, end      kaynak ve kesit (saniye, kaynak zamanı)
  hook                                 üstteki kanca başlık ("\\n" ile satır)
  credit                               alttaki kaynak/lisans satırı
  handle                               kanal adı (filigran)
  tr                                   [[bas, bit, "Türkçe metin"], ...] kaynak zamanıyla
  word_time_fix  {"844.26": 851.55}    yanlış zamanlanan kelimeyi kaydır
  override       [{"start","end","text"}]  hatalı transkript parçasını değiştir
  replace        {"yanlış": "doğru"}  kelime düzeltmeleri
"""
import json, re, subprocess, sys, os

W, H = 1080, 1920
FONT_DIR = "/usr/share/fonts/opentype/inter"
YELLOW = "&H0000D7FF&"   # ASS renkleri BGR: FFD700
WHITE = "&H00FFFFFF&"

def ts(t):
    t = max(0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def load_words(cfg):
    if not cfg.get("transcript"):
        return []
    segs = json.load(open(cfg["transcript"]))
    a, b = cfg["start"], cfg["end"]
    fixes = {float(k): v for k, v in cfg.get("word_time_fix", {}).items()}
    repl = cfg.get("replace", {})
    ovr = cfg.get("override", [])
    words = []
    for s in segs:
        if any(o["start"] - 0.5 <= s["start"] <= o["end"] for o in ovr):
            continue
        for w in s["words"]:
            st, en = w["s"], w["e"]
            for k, v in fixes.items():
                if abs(st - k) < 0.02:
                    en = v + (en - st); st = v
            if a <= st < b:
                txt = repl.get(w["w"], w["w"])
                words.append({"s": st, "e": min(en, b), "w": txt})
    for o in ovr:  # elle düzeltilmiş parça: kelimeleri eşit dağıt
        toks = o["text"].split()
        d = (o["end"] - o["start"]) / len(toks)
        for i, t in enumerate(toks):
            words.append({"s": o["start"] + i * d, "e": o["start"] + (i + 1) * d, "w": t})
    words.sort(key=lambda w: w["s"])
    return words

def group_words(words, max_words=3, gap=0.45, max_chars=15):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or len(" ".join(clean(x["w"]) for x in cur + [w])) > max_chars or w["s"] - cur[-1]["e"] > gap
                    or re.search(r"[.,!?;:]$", cur[-1]["w"])):
            groups.append(cur); cur = []
        cur.append(w)
    if cur: groups.append(cur)
    return groups

def clean(w):
    return re.sub(r"[.,!?;:\"]", "", w).upper()

def esc(t):
    return t.replace("{", "(").replace("}", ")")

def build_ass(cfg, path):
    a, b = cfg["start"], cfg["end"]
    dur = b - a
    words = load_words(cfg)
    ev = []
    # Kelime kelime altyazı: aktif kelime sarı + hafif büyüme
    groups = group_words(words)
    for gi, g in enumerate(groups):
        nxt = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else b
        for i, w in enumerate(g):
            st = w["s"] - a
            en = (g[i + 1]["s"] if i + 1 < len(g) else min(g[-1]["e"] + 0.25, nxt)) - a
            parts = []
            for j, x in enumerate(g):
                if j == i:
                    parts.append(r"{\c%s\fscx112\fscy112}%s{\c%s\fscx100\fscy100}" % (YELLOW, esc(clean(x["w"])), WHITE))
                else:
                    parts.append(esc(clean(x["w"])))
            ev.append(("Word", st, en, r"{\pos(540,1450)\q2}" + " ".join(parts)))
    # Türkçe çeviri satırları
    for s, e, txt in cfg.get("tr", []):
        ev.append(("TR", s - a, e - a, r"{\pos(540,1620)\fad(120,120)}" + esc(txt)))
    # Kanca başlık (tüm süre), kaynak satırı, kanal adı
    hook = esc(cfg["hook"]).replace("\n", r"\N")
    ev.append(("Hook", 0, dur, r"{\pos(540,330)\fad(150,0)}" + hook))
    ev.append(("Credit", 0, dur, r"{\pos(540,1790)}" + esc(cfg.get("credit", ""))))
    ev.append(("Handle", 0, dur, r"{\pos(540,1845)}" + esc(cfg.get("handle", "@kanal"))))

    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Word,Inter Black,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,1,0,1,7,4,5,60,60,0,1
Style: TR,Inter ExtraBold,52,&H00FFFFFF,&H00FFFFFF,&H64000000,&H64000000,1,0,0,0,100,100,0,0,3,14,0,5,90,90,0,1
Style: Hook,Inter Black,74,&H00111111,&H00111111,&H00FFFFFF,&H00FFFFFF,1,0,0,0,100,100,0,0,3,22,0,5,70,70,0,1
Style: Credit,Inter,30,&H00C8C8C8,&H00C8C8C8,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,0,5,40,40,0,1
Style: Handle,Inter ExtraBold,36,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,3,0,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(head)
        for style, s, e, t in ev:
            f.write(f"Dialogue: 0,{ts(s)},{ts(e)},{style},,0,0,0,,{t}\n")

def render(cfg_path):
    cfg = json.load(open(cfg_path))
    base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # proje kökü
    for k in ("src", "transcript"):
        if cfg.get(k):
            cfg[k] = os.path.normpath(os.path.join(base, cfg[k]))
    out_dir = os.path.join(base, "out", cfg.get("batch", ""))
    os.makedirs(out_dir, exist_ok=True)
    if cfg.get("cuts"):
        # Birden fazla sahneyi tek klipte birleştir (sahneler arası hızlı geçiş)
        tmp = os.path.join(out_dir, cfg["id"] + "_cuts.mp4")
        fc, labels, ins = [], "", []
        for i, (a, b) in enumerate(cfg["cuts"]):
            ins += ["-ss", str(a), "-t", str(b - a), "-i", cfg["src"]]
            fc.append(f"[{i}:v]setpts=PTS-STARTPTS,fps=30,scale=1920:1080,setsar=1[v{i}];"
                      f"[{i}:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.05,"
                      f"afade=t=out:st={b-a-0.08:.3f}:d=0.08[a{i}]")
            labels += f"[v{i}][a{i}]"
        fc.append(f"{labels}concat=n={len(cfg['cuts'])}:v=1:a=1[v][a]")
        subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc),
                        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
                        "-c:a", "aac", "-b:a", "256k", tmp], check=True)
        cfg["src"], cfg["start"] = tmp, 0
        cfg["end"] = sum(b - a for a, b in cfg["cuts"])
    ass = os.path.join(out_dir, cfg["id"] + ".ass")
    build_ass(cfg, ass)
    dur = cfg["end"] - cfg["start"]
    fg_y = cfg.get("fg_y", 520)
    pre = cfg.get("pre", "")                 # örn. "transpose=1" (yan çekilmiş videoyu döndür)
    pre = pre + "," if pre else ""
    crop = f"crop={cfg['fg_crop']}," if cfg.get("fg_crop") else ""
    if cfg.get("layout") == "full":          # tam ekran dikey
        vf = (f"[0:v]{pre}fps=30,{crop}scale=1080:1920:force_original_aspect_ratio=increase,"
              "crop=1080:1920,unsharp=5:5:0.5[v1];")
    else:
        vf = (
            f"[0:v]{pre}fps=30,split[a][b];"
            "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            "boxblur=28:4,eq=brightness=-0.22:saturation=0.8[bg];"
            f"[b]{crop}scale=1080:-2:flags=lanczos,unsharp=5:5:0.7[fg];"
            f"[bg][fg]overlay=0:{fg_y}[v1];"
        )
    vf += (
        f"color=c=0xFFD700:s=1080x12:r=30[bar];"
        f"[v1][bar]overlay=x='-w+w*t/{dur:.3f}':y=H-12:shortest=1[v2];"
        f"[v2]ass={ass}:fontsdir={FONT_DIR},fade=t=in:st=0:d=0.25,"
        f"fade=t=out:st={dur-0.35:.3f}:d=0.35,format=yuv420p[v]"
    )
    out = os.path.join(out_dir, cfg["id"] + ".mp4")
    inputs = ["-ss", str(cfg["start"]), "-t", f"{dur:.3f}", "-i", cfg["src"]]
    ov = cfg.get("orig_vol", 1.0)
    voice = (f"[0:a]volume={ov},afade=t=in:d=0.15,afade=t=out:st={dur-0.4:.3f}:d=0.4,"
             "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000")
    mus = cfg.get("music")
    if mus:
        # Özgün müziği üret; drop anı videodaki 'drop_at' saniyesine hizalanır
        bpm = {"epic": 140, "hype": 150, "ambient": 80}[mus["style"]]
        intro = 0 if mus["style"] == "ambient" else 8 * 60 / bpm
        shift = mus.get("drop_at", intro) - intro      # >0: müziği geciktir, <0: başını kırp
        wav = os.path.join(out_dir, cfg["id"] + "_music.wav")
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "musicgen.py"),
                        mus["style"], f"{dur - shift + 1:.2f}", wav, str(mus.get("seed", 7))],
                       check=True, capture_output=True)
        inputs += ["-i", wav]
        pos = (f"adelay={int(shift*1000)}|{int(shift*1000)}," if shift > 0
               else f"atrim=start={-shift:.3f},asetpts=PTS-STARTPTS,")
        if ov == 0:   # sessiz kaynak: sadece müzik
            af = (f"[1:a]{pos}afade=t=out:st={dur-1.2:.3f}:d=1.2,"
                  "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
        else:
          af = (voice + ",asplit[voice][sc];"
              f"[1:a]{pos}volume={mus.get('vol', 0.22)},afade=t=out:st={dur-1.2:.3f}:d=1.2[m0];"
              "[m0][sc]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=450:makeup=1[m1];"
              "[voice][m1]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[aout]")
    else:
        af = voice + "[aout]"
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", vf + ";" + af,
           "-map", "[v]", "-map", "[aout]", "-t", f"{dur:.3f}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("OK", out)

if __name__ == "__main__":
    for p in sys.argv[1:]:
        render(p)
