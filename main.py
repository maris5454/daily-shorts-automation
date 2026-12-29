import os, random, subprocess, tempfile, asyncio, json, textwrap, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import edge_tts
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# Original scripts and scene-search terms. Wikimedia Commons images are credited in the description.
STORIES = [
    {
        "tr": "Ahtapotların üç kalbi var. Üstelik iki kalbi kanı solungaçlara gönderirken, üçüncü kalp vücuda pompalar. Daha da şaşırtıcısı, yüzerken vücuda kan pompalayan kalp yavaşlar. Bu yüzden ahtapotlar yüzmek yerine deniz tabanında sürünmeyi tercih eder. Okyanusun bu zeki canlıları gerçekten sıra dışı!",
        "en": "An octopus has three hearts. Two pump blood to the gills, while the third sends it around the body. Even stranger, the heart serving the body slows down when the octopus swims. That's one reason octopuses often prefer crawling along the seafloor. These clever ocean animals are truly remarkable!",
        "title": "Ahtapotların 3 Kalbi Var! Peki Neden Yüzmeyi Sevmiyorlar?",
        "tags": ["ahtapot", "okyanus", "hayvanlar", "bilim", "shorts"],
        "queries": ["octopus underwater", "octopus close up", "octopus swimming", "octopus on seafloor", "octopus ocean"]
    },
    {
        "tr": "Venüs'te bir gün, bir yıldan daha uzun sürer. Çünkü Venüs kendi ekseni etrafında inanılmaz yavaş döner. Güneş'in etrafındaki turunu ise daha kısa sürede tamamlar. Yani Venüs'te bir doğum gününü kutlamak, bir günün bitmesini beklemekten daha kolay olabilir. Uzay gerçekten akıl almaz!",
        "en": "A single day on Venus lasts longer than its entire year. Venus spins incredibly slowly on its axis, but completes its orbit around the Sun sooner. So on Venus, a year passes before one full day is over. Space is full of astonishing surprises!",
        "title": "Venüs'te Bir Gün, Bir Yıldan Uzun! #Uzay",
        "tags": ["venüs", "uzay", "gezegenler", "astronomi", "shorts"],
        "queries": ["planet Venus NASA", "Venus planet surface", "Venus atmosphere", "Venus solar system", "Venus space"]
    },
    {
        "tr": "Arılar yiyecek bulduklarında bunu kovandaki diğer arılara dans ederek anlatabilir. Dansın yönü, Güneş'e göre hangi tarafa uçmaları gerektiğini gösterir. Dansın süresi ise yiyeceğin ne kadar uzakta olduğunu anlatmaya yardımcı olur. Yani bir arı, diğerlerine adeta küçük bir harita çizer. Doğanın iletişim sistemi inanılmaz!",
        "en": "When honeybees find food, they can tell other bees where it is by dancing. The direction of the dance indicates which way to fly relative to the Sun. Its duration helps communicate distance. A tiny bee can give its hive something like a map. Nature's communication systems are amazing!",
        "title": "Arılar Dans Ederek Birbirine Yol Tarifi Veriyor!",
        "tags": ["arılar", "doğa", "hayvanlar", "bilim", "shorts"],
        "queries": ["honey bee flower", "honeybee waggle dance", "bees inside beehive", "bee pollination", "honey bee closeup"]
    },
    {
        "tr": "Kargalar yalnızca sesleri taklit eden kuşlar değil. Araştırmalar, bazı kargaların insan yüzlerini tanıyabildiğini ve kendilerine kötü davranan kişileri uzun süre hatırlayabildiğini gösteriyor. Hatta öğrendiklerini başka kargalara da aktarabiliyorlar. Bir dahaki sefere bir kargayla karşılaşırsan, seni unutmayabileceğini düşün!",
        "en": "Crows are much more than birds that make noise. Research suggests some crows can recognize human faces and remember people they associate with danger. They can even pass information to other crows. The next time you meet a crow, remember: it might remember you!",
        "title": "Kargalar İnsan Yüzlerini Hatırlayabiliyor!",
        "tags": ["karga", "hayvanlar", "zeka", "doğa", "shorts"],
        "queries": ["crow bird close up", "crow perched tree", "crow flying", "crow flock", "crow wildlife"]
    },
    {
        "tr": "Ay, Dünya'dan her yıl yaklaşık üç virgül sekiz santimetre uzaklaşıyor. Bunun nedeni, Dünya ile Ay arasındaki gelgit etkileşimi. Bu değişim tek bir insan ömründe fark edilemeyecek kadar küçük. Ama milyonlarca yıl boyunca biriktiğinde Dünya'nın ve Ay'ın hareketlerini etkiliyor. Gökyüzü sandığımızdan daha hareketli!",
        "en": "The Moon moves about 3.8 centimeters farther from Earth every year. This happens because of the tidal interaction between Earth and the Moon. The change is tiny during a human lifetime, but over millions of years it affects how both worlds move. Our sky is always changing!",
        "title": "Ay, Dünya'dan Her Yıl Uzaklaşıyor! #Bilim",
        "tags": ["ay", "dünya", "uzay", "bilim", "shorts"],
        "queries": ["Moon Earth from space", "full Moon close up", "Earth Moon NASA", "lunar surface", "Moon in space"]
    }
]

W, H, FPS = 1080, 1920, 30
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def font(size):
    return ImageFont.truetype(FONT_PATH, size) if Path(FONT_PATH).exists() else ImageFont.load_default()

def wrap(draw, value, fnt, max_width):
    result, line = [], ""
    for word in value.split():
        candidate = (line + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=fnt)[2] <= max_width:
            line = candidate
        else:
            if line:
                result.append(line)
            line = word
    if line:
        result.append(line)
    return result

def commons_image(query, destination):
    # Retry progressively broader Commons searches; a single missing image must not stop the whole video.
    terms = [query, query.replace(" inside ", " "), query.split()[0], "honey bee" if "bee" in query else query.split()[0]]
    seen = set()
    from io import BytesIO
    for term in terms:
        term = term.strip()
        if not term or term.lower() in seen:
            continue
        seen.add(term.lower())
        params = {
            "action": "query", "generator": "search", "gsrsearch": term,
            "gsrnamespace": 6, "gsrlimit": 15, "prop": "imageinfo",
            "iiprop": "url|extmetadata", "iiurlwidth": 1200, "format": "json"
        }
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "DailyShortsBot/1.0 (educational video)"})
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                data = json.loads(response.read().decode("utf-8"))
            pages = list(data.get("query", {}).get("pages", {}).values())
            random.shuffle(pages)
            for page in pages:
                info = (page.get("imageinfo") or [{}])[0]
                image_url = info.get("thumburl") or info.get("url")
                if not image_url:
                    continue
                try:
                    request = urllib.request.Request(image_url, headers={"User-Agent": "DailyShortsBot/1.0"})
                    with urllib.request.urlopen(request, timeout=30) as response:
                        raw = response.read()
                    image = Image.open(BytesIO(raw)).convert("RGB")
                    image.save(destination, "JPEG", quality=92)
                    meta = info.get("extmetadata", {})
                    artist = meta.get("Artist", {}).get("value", "Wikimedia Commons contributor")
                    license_name = meta.get("LicenseShortName", {}).get("value", "license shown on Commons")
                    page_url = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(page.get("title", "").replace(" ", "_"))
                    print("Commons image found for:", term)
                    return {"title": page.get("title", ""), "artist": artist, "license": license_name, "url": page_url}
                except Exception as exc:
                    print("Image candidate skipped:", str(exc)[:120])
        except Exception as exc:
            print("Commons search retry:", term, str(exc)[:160])
    # Last-resort Commons API endpoint: list=search (the generator endpoint can return no pages).
    fallback_terms = [query, query.split()[0], "bird wildlife", "animal wildlife"]
    for term in fallback_terms:
        try:
            params = {"action":"query","list":"search","srsearch":"filetype:bitmap " + term,
                      "srnamespace":6,"srlimit":20,"format":"json"}
            url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
            req = urllib.request.Request(url, headers={"User-Agent":"DailyShortsBot/1.0 (educational video; contact: bot@example.com)"})
            with urllib.request.urlopen(req, timeout=25) as response:
                data = json.loads(response.read().decode("utf-8"))
            hits = data.get("query", {}).get("search", [])
            random.shuffle(hits)
            for hit in hits:
                title = hit.get("title", "")
                if not title:
                    continue
                file_url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(title.replace(" ", "_")) + "?width=1200"
                try:
                    req = urllib.request.Request(file_url, headers={"User-Agent":"DailyShortsBot/1.0"})
                    with urllib.request.urlopen(req, timeout=30) as response:
                        raw = response.read()
                    image = Image.open(BytesIO(raw)).convert("RGB")
                    image.save(destination, "JPEG", quality=92)
                    page_url = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
                    print("Commons fallback image found:", title)
                    return {"title":title,"artist":"Wikimedia Commons contributor","license":"See file page","url":page_url}
                except Exception as exc:
                    print("Fallback candidate skipped:", str(exc)[:100])
        except Exception as exc:
            print("Commons list-search retry:", term, str(exc)[:140])
    raise RuntimeError("Wikimedia Commons yedek aramaları da sonuç vermedi: " + query)

def make_scene(photo_path, tr_caption, en_caption, index, out_path):
    photo = Image.open(photo_path).convert("RGB")
    # Fill a vertical frame without stretching the source.
    scale = max(W / photo.width, H / photo.height)
    photo = photo.resize((int(photo.width * scale), int(photo.height * scale)), Image.Resampling.LANCZOS)
    left = (photo.width - W) // 2
    top = (photo.height - H) // 2
    photo = photo.crop((left, top, left + W, top + H))
    photo = ImageEnhance.Brightness(photo).enhance(0.62)
    draw = ImageDraw.Draw(photo, "RGBA")
    draw.rounded_rectangle((54, 72, 300, 150), radius=28, fill=(0, 0, 0, 150), outline=(255,255,255,100), width=2)
    draw.text((82, 91), f"GERÇEKLER  •  {index+1}/5", font=font(28), fill=(255,255,255,255))
    # Readable Turkish narration cue and English subtitle panels.
    draw.rounded_rectangle((48, 1110, 1032, 1500), radius=38, fill=(0, 0, 0, 190))
    y = 1160
    for line in wrap(draw, tr_caption, font(43), 870)[:4]:
        draw.text((95, y), line, font=font(43), fill=(255,255,255,255), stroke_width=1, stroke_fill=(0,0,0,255))
        y += 66
    draw.rounded_rectangle((48, 1530, 1032, 1840), radius=34, fill=(0, 0, 0, 175))
    y = 1580
    for line in wrap(draw, en_caption, font(32), 870)[:4]:
        draw.text((95, y), line, font=font(32), fill=(190,235,255,255))
        y += 52
    photo.save(out_path, "JPEG", quality=92)

async def voice(script, path):
    # Primary: free online Edge TTS. Fallback: local espeak-ng, with no credits or API key.
    try:
        await edge_tts.Communicate(script, "tr-TR-AhmetNeural", rate="-3%", volume="+0%").save(path)
        if Path(path).exists() and Path(path).stat().st_size > 1000:
            print("Voice provider: Edge TTS")
            return
        raise RuntimeError("Edge TTS returned an empty audio file")
    except Exception as exc:
        print("Edge TTS unavailable; switching to local espeak-ng:", str(exc)[:180])
        fallback = path.rsplit(".", 1)[0] + "_fallback.wav"
        executable = "espeak-ng"
        if subprocess.run(["bash", "-lc", "command -v espeak-ng >/dev/null 2>&1"], check=False).returncode != 0:
            executable = "espeak"
        subprocess.run(
            [executable, "-v", "tr", "-s", "145", "-w", fallback, script],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", fallback, "-codec:a", "libmp3lame", "-q:a", "3", path],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
        )
        if not Path(path).exists() or Path(path).stat().st_size < 1000:
            raise RuntimeError("Edge TTS ve yerel ses yedeği de başarısız oldu.")
        print("Voice provider: local espeak-ng fallback")

def probe_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path],
        check=True, capture_output=True, text=True
    )
    return float(result.stdout.strip())

def upload(path, story, credits):
    names = ["YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"]
    values = {name: os.getenv(name, "").strip() for name in names}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise RuntimeError("GitHub Actions Secrets eksik veya boş: " + ", ".join(missing))
    creds = Credentials(
        None, refresh_token=values[names[2]], token_uri="https://oauth2.googleapis.com/token",
        client_id=values[names[0]], client_secret=values[names[1]],
        scopes=["https://www.googleapis.com/auth/youtube.upload"]
    )
    yt = build("youtube", "v3", credentials=creds)
    description = (
        "Kısa ve şaşırtıcı bilgiler! Türkçe anlatım, İngilizce altyazı.\n\n"
        "Görsel kaynakları ve lisans bilgileri:\n" + "\n".join(credits) +
        "\n\n#Shorts #Bilim #Merak"
    )
    result = yt.videos().insert(
        part="snippet,status",
        body={"snippet": {
            "title": story["title"][:100], "description": description[:4900],
            "tags": story["tags"] + ["shorts", "bilgi", "facts"], "categoryId": "27"
        }, "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}},
        media_body=MediaFileUpload(path, mimetype="video/mp4", resumable=True)
    ).execute()
    print("Published:", result.get("id"))

def main():
    story = random.choice(STORIES)
    print("Selected story:", story["title"])
    with tempfile.TemporaryDirectory() as td:
        audio = os.path.join(td, "voice.mp3")
        final_video = os.path.join(td, "short.mp4")
        asyncio.run(voice(story["tr"], audio))
        total = probe_duration(audio)
        # Ensure the finished Short meets the 30-second minimum without cutting narration.
        if total < 31:
            stretched_audio = os.path.join(td, "voice_extended.mp3")
            tempo = max(0.75, total / 31.0)
            subprocess.run([
                "ffmpeg", "-y", "-i", audio, "-filter:a", f"atempo={tempo:.5f}",
                "-c:a", "libmp3lame", "-q:a", "3", stretched_audio
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            audio = stretched_audio
            total = probe_duration(audio)
        scene_duration = total / 5
        credits, concat_lines = [], []
        for i, query in enumerate(story["queries"]):
            photo = os.path.join(td, f"photo_{i}.jpg")
            scene = os.path.join(td, f"scene_{i}.jpg")
            clip = os.path.join(td, f"clip_{i}.mp4")
            source = commons_image(query, photo)
            # Keep YouTube metadata plain text: Commons Artist fields may contain HTML markup.\n            safe_title = str(source["title"]).replace("<", "").replace(">", "").replace("\\n", " ").strip()\n            safe_license = str(source["license"]).replace("<", "").replace(">", "").strip()\n            credits.append(f'{safe_title} — {safe_license} — {source["url"]}')
            make_scene(photo, story["tr"], story["en"], i, scene)
            # Slow zoom creates motion while each licensed photo remains on screen.
            frames = max(1, int(scene_duration * FPS))
            vf = f"scale=1200:2133:force_original_aspect_ratio=increase,crop=1200:2133,zoompan=z='min(zoom+0.0007,1.10)':d={frames}:s=1080x1920:fps={FPS},setsar=1,format=yuv420p"
            subprocess.run([
                "ffmpeg", "-y", "-loop", "1", "-i", scene, "-t", str(scene_duration),
                "-vf", vf, "-an", "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "23", "-r", str(FPS), clip
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            concat_lines.append(f"file '{clip}'")
        concat_file = os.path.join(td, "concat.txt")
        Path(concat_file).write_text("\n".join(concat_lines), encoding="utf-8")
        silent = os.path.join(td, "silent.mp4")
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_file,
            "-c", "copy", silent
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        subprocess.run([
            "ffmpeg", "-y", "-i", silent, "-i", audio, "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart", final_video
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        final_duration = probe_duration(final_video)
        if final_duration < 30 or final_duration > 60:
            raise RuntimeError(f"Video süresi hedef dışında: {final_duration:.1f} saniye. Yayın iptal edildi.")
        print(f"Video hazır: {final_duration:.1f} saniye, 5 farklı görsel sahne, Türkçe ses ve İngilizce altyazı.")
        upload(final_video, story, credits)

if __name__ == "__main__":
    main()
