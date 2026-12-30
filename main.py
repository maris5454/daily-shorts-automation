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
    },
    {
        "tr": "Deniz samurları uyurken birbirlerinden uzaklaşmamak için bazen el ele tutuşur. Böylece akıntının onları ayırma ihtimali azalır. Yosunlara sarıldıkları da görülür. Küçük bir davranış gibi görünse de yavrularını korumalarına ve dinlenmelerine yardımcı olur. Doğada dayanışmanın çok sevimli bir örneği!",
        "en": "Sea otters sometimes hold hands while resting so they don't drift apart. They may also wrap themselves in kelp. This small behavior can help them stay together while floating. It's a charming example of cooperation in nature!",
        "title": "Deniz Samurları Neden El Ele Tutuşuyor?",
        "tags": ["deniz samuru", "hayvanlar", "okyanus", "doğa", "shorts"],
        "queries": ["sea otters holding hands", "sea otter floating kelp", "sea otter close up", "sea otter family", "sea otter ocean"]
    },
    {
        "tr": "Zürafaların dili yaklaşık yarım metre uzunluğa ulaşabilir. Koyu renkli dilleri, ağaçların dikenli dalları arasından yaprak toplarken işlerine yarar. Kalın ve dayanıklı yapısı sayesinde dikenlerden daha az etkilenirler. Yani zürafaların uzun boyunları kadar dilleri de oldukça şaşırtıcı!",
        "en": "A giraffe's tongue can reach around half a meter long. It helps the animal grasp leaves between thorny branches. Its tough surface offers protection while feeding. A giraffe's tongue is almost as remarkable as its long neck!",
        "title": "Zürafaların Dili Yarım Metreye Ulaşabiliyor!",
        "tags": ["zürafa", "hayvanlar", "doğa", "şaşırtıcı bilgiler", "shorts"],
        "queries": ["giraffe long tongue", "giraffe eating leaves", "giraffe close up", "giraffe acacia tree", "giraffe wildlife"]
    },
    {
        "tr": "Ağaçkakanların dilleri bazı türlerde kafataslarının çevresine kadar uzanan özel bir yapıyla desteklenir. Bu yapı, dili hızla uzatıp böcekleri yakalamalarına yardımcı olur. Ayrıca güçlü gagalarıyla ağaç kabuğunu delerken başlarını koruyan uyumları vardır. Ağaçkakanlar adeta doğanın özel tasarım ustaları!",
        "en": "In some woodpecker species, the tongue is supported by a structure that wraps around the skull. This helps the bird extend its tongue to catch insects. Their bodies are remarkably adapted for pecking into wood!",
        "title": "Ağaçkakanların Dili Kafataslarının Çevresine Uzanıyor!",
        "tags": ["ağaçkakan", "kuşlar", "hayvanlar", "bilim", "shorts"],
        "queries": ["woodpecker close up", "woodpecker tongue", "woodpecker tree trunk", "woodpecker feeding", "woodpecker bird"]
    },
    {
        "tr": "Satürn'ün yoğunluğu sudan daha düşüktür. Yeterince büyük bir su okyanusu hayal edebilseydik, Satürn ortalama olarak yüzebilirdi. Elbette böyle bir okyanus gerçekte yok; bu yalnızca gezegenin ortalama yoğunluğunu anlatan eğlenceli bir karşılaştırma. Halkalı gezegenin özellikleri gerçekten şaşırtıcı!",
        "en": "Saturn is less dense than water on average. In a hypothetical ocean large enough, the planet would float. No such ocean exists, of course; it's a fun way to understand Saturn's average density. The ringed planet is full of surprises!",
        "title": "Satürn Dev Bir Okyanusta Yüzebilir miydi?",
        "tags": ["satürn", "uzay", "gezegenler", "bilim", "shorts"],
        "queries": ["Saturn planet NASA", "Saturn rings close up", "Saturn from space", "Saturn planet illustration", "Saturn solar system"]
    },
    {
        "tr": "Karıncalar kendi ağırlıklarının birçok katını taşıyabilir. Bunun nedeni yalnızca güçlü kasları değil, küçük vücutlarının fiziksel ölçüleridir. Boyutları küçüldükçe vücut ağırlıklarına oranla daha fazla yük kaldırabilirler. Minik olmaları, onları inanılmaz güçlü gösteren sırlardan biri!",
        "en": "Ants can carry many times their own body weight. Their impressive strength is partly related to their tiny size and body structure. Compared with their weight, they can move surprisingly heavy loads. Small really can be mighty!",
        "title": "Karıncalar Kendi Ağırlıklarının Kaç Katını Taşır?",
        "tags": ["karınca", "böcekler", "doğa", "bilim", "shorts"],
        "queries": ["ant carrying leaf macro", "ants carrying food", "ant close up macro", "ant colony", "ants on forest floor"]
    },
    {
        "tr": "Muzlar botanik açıdan birer meyvedir ve bitkinin otsu gövdesi her sezon yeniden büyür. Muz ağacı diye bilinen bitki aslında gerçek bir ağaç değil, dev bir otsu bitkidir. Üstelik muz salkımları yukarı doğru kıvrılarak gelişir. Marketten aldığın muzun arkasında ilginç bir bitki dünyası var!",
        "en": "The banana plant is not technically a tree. It is a giant herb, and its soft stem grows from an underground structure. Banana fruits also curve upward as they develop. The everyday banana has a surprisingly unusual biology!",
        "title": "Muz Ağacı Aslında Ağaç Değil!",
        "tags": ["muz", "bitkiler", "doğa", "bilgi", "shorts"],
        "queries": ["banana plant bunch", "banana flower close up", "banana plantation", "banana plant leaves", "banana fruit growing"]
    },
    {
        "tr": "Ahtapotların aksine, bazı mürekkep balıkları derilerindeki özel hücrelerle renk ve desen değiştirebilir. Bu yetenek saklanmalarına, iletişim kurmalarına ve avcıların dikkatini dağıtmalarına yardım eder. Derileri adeta canlı bir ekrana dönüşür. Denizlerin kamuflaj ustaları gerçekten büyüleyici!",
        "en": "Cuttlefish can change color and patterns using specialized cells in their skin. This helps them camouflage, communicate, and distract predators. Their skin works almost like a living display. They are masters of disguise beneath the sea!",
        "title": "Mürekkep Balıkları Derilerini Ekran Gibi Değiştirebiliyor!",
        "tags": ["mürekkep balığı", "deniz", "hayvanlar", "bilim", "shorts"],
        "queries": ["cuttlefish changing color", "cuttlefish underwater", "cuttlefish close up", "cuttlefish camouflage", "cuttlefish on reef"]
    },
    {
        "tr": "Şimşek, çevresindeki havayı Güneş'in yüzeyinden bile daha sıcak hale getirebilir. Bu aşırı ısınan hava çok hızlı genleşir ve gök gürültüsü dediğimiz ses dalgasını oluşturur. Yani gök gürültüsü, yıldırımın çevresindeki havayı aniden ısıtmasının sonucudur. Fırtınalar muazzam bir enerji taşır!",
        "en": "Lightning can heat the air around it to temperatures hotter than the surface of the Sun. The superheated air expands rapidly, creating the sound wave we hear as thunder. Thunder is the result of lightning heating the air very suddenly!",
        "title": "Şimşek, Güneş'in Yüzeyinden Daha Sıcak Olabilir!",
        "tags": ["şimşek", "hava durumu", "bilim", "doğa", "shorts"],
        "queries": ["lightning storm photograph", "lightning bolt night", "thunderstorm clouds", "lightning over landscape", "lightning sky"]
    },
    {
        "tr": "İnsan burnu çok sayıda farklı kokuyu ayırt edebilir. Koku duyusu, hafıza ve duygularla yakından bağlantılı beyin bölgelerine ulaşır. Bu yüzden yıllar önce duyduğun bir koku, seni bir anda eski bir anıya götürebilir. Bazen tek bir koku, koca bir geçmişi hatırlatır!",
        "en": "Your sense of smell is closely connected to brain regions involved in memory and emotion. That's why a familiar scent can suddenly bring back a vivid memory from years ago. Sometimes one smell can unlock an entire moment!",
        "title": "Bir Koku Seni Yıllar Öncesine Nasıl Götürüyor?",
        "tags": ["insan vücudu", "beyin", "hafıza", "bilim", "shorts"],
        "queries": ["human nose smell concept", "scent flowers close up", "brain scientific illustration", "perfume bottle flowers", "person smelling flower"]
    },
    {
        "tr": "Dünyadaki en büyük canlılardan biri tek bir mantar organizması olabilir. ABD'nin Oregon bölgesinde yer altında kilometrelerce yayılan dev bir bal mantarı ağı keşfedildi. Yüzeyde gördüğümüz mantarlar, çok daha geniş bir yer altı ağının yalnızca küçük parçaları olabilir. Ormanların gizli dünyası şaşırtıcı!",
        "en": "One of the world's largest living organisms may be a single fungus. A giant honey fungus network in Oregon spreads across a huge area underground. The mushrooms we see can be only small visible parts of a much larger hidden network!",
        "title": "Dünyanın En Büyük Canlılarından Biri Yer Altında!",
        "tags": ["mantar", "doğa", "orman", "bilim", "shorts"],
        "queries": ["giant honey fungus mushrooms", "Armillaria fungus forest", "mushroom forest floor", "fungal mycelium close up", "Oregon forest mushrooms"]
    }
    ,
    {
        "media": "sports_video",
        "tr": "Futbolda röveşata, oyuncunun havadayken geriye doğru yaptığı vuruşla topa temas ettiği en zor hareketlerden biridir. Zamanlama, denge ve cesaret ister. Her denemede gol olmaz ama başarılı olduğunda tribünleri ayağa kaldırabilir. İşte futbolun en akrobatik anlarından biri!",
        "en": "A bicycle kick is one of football's most acrobatic moves. The player jumps backward and strikes the ball while airborne. It takes timing, balance, and courage. Not every attempt scores, but a successful one can electrify a stadium!",
        "title": "Futbolun En Akrobatik Hareketlerinden: Röveşata",
        "tags": ["futbol", "röveşata", "spor", "football", "shorts"],
        "queries": ["association football bicycle kick", "soccer bicycle kick", "football match action", "football player overhead kick", "soccer stadium match"]
    },
    {
        "media": "sports_video",
        "tr": "Basketbolda smaç yalnızca topu potaya sertçe bırakmak değildir. Oyuncunun sıçrama gücü, havadaki kontrolü ve doğru zamanlaması gerekir. Savunmanın üzerinden gelen güçlü bir smaç, maçın enerjisini bir anda değiştirebilir. Basketbolun en heyecan verici anlarından biri budur!",
        "en": "A basketball dunk is more than putting the ball through the hoop. It takes explosive jumping power, control in the air, and precise timing. A powerful dunk can instantly change the energy of a game!",
        "title": "Basketbolda Smaç Neden Bu Kadar Etkileyici?",
        "tags": ["basketbol", "smaç", "spor", "basketball", "shorts"],
        "queries": ["basketball slam dunk", "basketball game action", "basketball player dunking", "basketball hoop match", "basketball court competition"]
    },
    {
        "media": "sports_video",
        "tr": "Teniste servis, her puanın başlangıcıdır ve profesyonel oyuncular topa çok yüksek hızlarda vurabilir. Ancak güçlü servis tek başına yetmez; açı, yerleşim ve rakibin pozisyonunu okumak da önemlidir. Birkaç santimetrelik fark, sayı ile hata arasındaki çizgiyi belirleyebilir!",
        "en": "The tennis serve starts every point, and professional players can strike the ball at remarkable speeds. But power is not everything: placement, angle, and reading the opponent matter too. A few centimeters can separate an ace from a fault!",
        "title": "Teniste Servis: Güçten Fazlası",
        "tags": ["tenis", "servis", "spor", "tennis", "shorts"],
        "queries": ["tennis serve action", "tennis match court", "tennis player serving", "professional tennis competition", "tennis racket ball action"]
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

def make_fallback_art(query, destination, sports=False):
    """Create an original local visual when every free image/video source is unavailable."""
    from PIL import ImageFilter
    canvas = Image.new("RGB", (W, H), (12, 20, 42))
    draw = ImageDraw.Draw(canvas, "RGBA")
    # Layered geometric shapes create a distinct, royalty-free background without external APIs.
    palette = ([(12, 75, 105), (20, 125, 115)] if sports else [(36, 48, 105), (105, 55, 125)])
    draw.ellipse((-260, 180, 780, 1220), fill=(*palette[0], 150))
    draw.ellipse((420, 720, 1450, 1750), fill=(*palette[1], 125))
    draw.ellipse((560, -300, 1320, 460), outline=(255, 255, 255, 55), width=18)
    for i in range(7):
        y = 280 + i * 190
        draw.arc((80, y, 1000, y + 360), start=190, end=350,
                 fill=(255, 255, 255, 35), width=8)
    label = "SPOR" if sports else "VAY BE!"
    draw.rounded_rectangle((70, 100, 430, 205), radius=32,
                           fill=(0, 0, 0, 115), outline=(255, 255, 255, 100), width=3)
    draw.text((105, 128), label, font=font(48), fill=(255, 255, 255, 255))
    words = " ".join(str(query).split()[:5]).upper()
    lines = wrap(draw, words, font(58), 850)
    y = 720
    for line in lines[:3]:
        draw.text((90, y), line, font=font(58), fill=(255, 226, 110, 255),
                  stroke_width=2, stroke_fill=(0, 0, 0, 180))
        y += 86
    draw.text((90, 1010), "ÖZGÜN GÖRSEL", font=font(30), fill=(220, 235, 255, 220))
    canvas = canvas.filter(ImageFilter.GaussianBlur(0.3))
    canvas.save(destination, "JPEG", quality=92)
    return {"title": "Original locally generated graphic",
            "artist": "Daily Shorts Automation",
            "license": "Original generated graphic",
            "url": "https://github.com/maris5454/daily-shorts-automation",
            "provider": "Local fallback"}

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


def commons_video(query, destination):
    """Download only Commons video files with permissive reuse/adaptation licenses."""
    from html import unescape
    from io import BytesIO
    params = {
        "action": "query", "generator": "search", "gsrsearch": "filetype:video " + query,
        "gsrnamespace": 6, "gsrlimit": 35, "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime|size", "format": "json"
    }
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "DailyShortsBot/1.0 (licensed sports footage)"})
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    pages = list(data.get("query", {}).get("pages", {}).values())
    random.shuffle(pages)
    allowed = ("cc0", "public domain", "cc by ")
    for page in pages:
        info = (page.get("imageinfo") or [{}])[0]
        mime = (info.get("mime") or "").lower()
        meta = info.get("extmetadata", {})
        raw_license = unescape(meta.get("LicenseShortName", {}).get("value", "")).lower()
        license_name = " ".join(raw_license.replace("<", " ").replace(">", " ").split())
        if not mime.startswith("video/") or not any(x in license_name for x in allowed):
            continue
        # Exclude non-commercial, no-derivatives, and unknown license variants.
        if any(x in license_name for x in ("nc", "nd", "unknown", "fair use")):
            continue
        video_url = info.get("url")
        if not video_url:
            continue
        try:
            request = urllib.request.Request(video_url, headers={"User-Agent": "DailyShortsBot/1.0"})
            with urllib.request.urlopen(request, timeout=60) as response:
                raw = response.read()
            if len(raw) < 10000:
                continue
            Path(destination).write_bytes(raw)
            # Confirm ffmpeg can read the file and it has a usable duration.
            duration = probe_duration(destination)
            if duration < 3:
                continue
            title = page.get("title", "")
            page_url = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
            artist = unescape(meta.get("Artist", {}).get("value", "Wikimedia Commons contributor"))
            artist = " ".join(artist.replace("<", " ").replace(">", " ").split())
            return {"title": title, "artist": artist, "license": license_name, "url": page_url}
        except Exception as exc:
            print("Sports video candidate skipped:", str(exc)[:140])
    raise RuntimeError("Commons üzerinde uygun lisanslı spor videosu bulunamadı: " + query)

def cached_api_json(provider, query, fetch_url, headers=None):
    import hashlib, time
    cache_dir = Path(".cache") / provider
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(query.lower().encode("utf-8")).hexdigest()
    cache_file = cache_dir / (key + ".json")
    if cache_file.exists() and time.time() - cache_file.stat().st_mtime < 86400:
        return json.loads(cache_file.read_text(encoding="utf-8"))
    req = urllib.request.Request(fetch_url, headers=headers or {"User-Agent": "DailyShortsBot/1.0"})
    with urllib.request.urlopen(req, timeout=35) as response:
        data = json.loads(response.read().decode("utf-8"))
    cache_file.write_text(json.dumps(data), encoding="utf-8")
    return data

def stock_video(query, destination, provider):
    """Fetch a reusable stock sports clip and retain source attribution."""
    if provider == "pexels":
        api_key = os.getenv("PEXELS_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("PEXELS_API_KEY is not configured")
        params = urllib.parse.urlencode({"query": query, "orientation": "portrait", "size": "medium", "per_page": 20})
        data = cached_api_json("pexels", query, "https://api.pexels.com/v1/videos/search?" + params,
                               {"Authorization": api_key, "User-Agent": "DailyShortsBot/1.0"})
        candidates = data.get("videos", [])
        random.shuffle(candidates)
        for item in candidates:
            files = sorted(item.get("video_files", []),
                           key=lambda x: (x.get("file_type") != "video/mp4", abs((x.get("width") or 0) - 1080)))
            for vf in files:
                link = vf.get("link")
                if not link or vf.get("file_type") != "video/mp4":
                    continue
                try:
                    req = urllib.request.Request(link, headers={"User-Agent": "DailyShortsBot/1.0"})
                    with urllib.request.urlopen(req, timeout=60) as response:
                        Path(destination).write_bytes(response.read())
                    if probe_duration(destination) < 3:
                        continue
                    return {"title": "Pexels video " + str(item.get("id")),
                            "artist": item.get("user", {}).get("name", "Pexels creator"),
                            "license": "Pexels License", "url": item.get("url", "https://www.pexels.com"),
                            "provider": "Pexels"}
                except Exception as exc:
                    print("Pexels video candidate skipped:", str(exc)[:140])
        raise RuntimeError("Pexels uygun video bulamadı: " + query)

    api_key = os.getenv("PIXABAY_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("PIXABAY_API_KEY is not configured")
    params = urllib.parse.urlencode({"key": api_key, "q": query, "video_type": "film",
                                     "category": "sports", "safesearch": "true",
                                     "order": "popular", "per_page": 20})
    data = cached_api_json("pixabay", query, "https://pixabay.com/api/videos/?" + params)
    candidates = data.get("hits", [])
    random.shuffle(candidates)
    for item in candidates:
        videos = item.get("videos", {})
        variants = sorted(videos.values(), key=lambda x: (x.get("width", 0) < 720, -x.get("width", 0)))
        for vf in variants:
            link = vf.get("url")
            if not link:
                continue
            try:
                req = urllib.request.Request(link, headers={"User-Agent": "DailyShortsBot/1.0"})
                with urllib.request.urlopen(req, timeout=60) as response:
                    Path(destination).write_bytes(response.read())
                if probe_duration(destination) < 3:
                    continue
                return {"title": "Pixabay video " + str(item.get("id")),
                        "artist": "Pixabay contributor " + str(item.get("user", "")),
                        "license": "Pixabay Content License",
                        "url": item.get("pageURL", "https://pixabay.com/videos/"),
                        "provider": "Pixabay"}
            except Exception as exc:
                print("Pixabay video candidate skipped:", str(exc)[:140])
    raise RuntimeError("Pixabay uygun video bulamadı: " + query)

def find_sports_video(query, destination):
    errors = []
    for provider in ("pexels", "pixabay"):
        if (provider == "pexels" and not os.getenv("PEXELS_API_KEY")) or (provider == "pixabay" and not os.getenv("PIXABAY_API_KEY")):
            continue
        try:
            return stock_video(query, destination, provider)
        except Exception as exc:
            errors.append(provider + ": " + str(exc)[:180])
    try:
        return commons_video(query, destination)
    except Exception as exc:
        errors.append("Wikimedia: " + str(exc)[:180])
    raise RuntimeError("Hiçbir kaynakta uygun lisanslı spor videosu bulunamadı. " + " | ".join(errors))

def make_video_overlay(tr_caption, en_caption, index, out_path):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.rounded_rectangle((48, 1110, 1032, 1500), radius=38, fill=(0, 0, 0, 205))
    y = 1160
    for line in wrap(draw, tr_caption, font(43), 870)[:4]:
        draw.text((95, y), line, font=font(43), fill=(255,255,255,255), stroke_width=1, stroke_fill=(0,0,0,255))
        y += 66
    draw.rounded_rectangle((48, 1530, 1032, 1840), radius=34, fill=(0, 0, 0, 190))
    y = 1580
    for line in wrap(draw, en_caption, font(32), 870)[:4]:
        draw.text((95, y), line, font=font(32), fill=(190,235,255,255))
        y += 52
    draw.rounded_rectangle((54, 72, 300, 150), radius=28, fill=(0,0,0,165), outline=(255,255,255,100), width=2)
    draw.text((82, 91), f"SPOR  •  {index+1}/5", font=font(28), fill=(255,255,255,255))
    canvas.save(out_path)

def make_sports_clip(source_path, overlay_path, duration, output_path):
    # Loop short source clips if needed; mute original broadcast audio and use original narration.
    vf = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,fps=30,setsar=1[bg];"
        "[1:v]format=rgba[ov];[bg][ov]overlay=0:0:shortest=0,"
        "format=yuv420p[outv]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", source_path, "-i", overlay_path,
        "-t", str(duration), "-filter_complex", vf, "-map", "[outv]", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", str(FPS),
        output_path
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def make_scene(photo_path, tr_caption, en_caption, index, out_path, title):
    photo = Image.open(photo_path).convert("RGB")
    # Fill a vertical frame without stretching the source.
    scale = max(W / photo.width, H / photo.height)
    photo = photo.resize((int(photo.width * scale), int(photo.height * scale)), Image.Resampling.LANCZOS)
    left = (photo.width - W) // 2
    top = (photo.height - H) // 2
    photo = photo.crop((left, top, left + W, top + H))
    photo = ImageEnhance.Brightness(photo).enhance(0.62)
    draw = ImageDraw.Draw(photo, "RGBA")
    draw.rounded_rectangle((48, 190, 1032, 500), radius=38, fill=(0, 0, 0, 205), outline=(255,255,255,120), width=3)
    title_font = font(54)
    title_lines = wrap(draw, title, title_font, 860)
    title_y = 245 if len(title_lines) <= 3 else 215
    for line in title_lines[:4]:
        draw.text((95, title_y), line, font=title_font, fill=(255, 230, 90, 255), stroke_width=2, stroke_fill=(0,0,0,255))
        title_y += 68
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
        await edge_tts.Communicate(script, "tr-TR-AhmetNeural", rate="+12%", volume="+0%").save(path)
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
            [executable, "-v", "tr", "-s", "165", "-w", fallback, script],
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
    intro = ("Spor hikâyesi: gerçek, lisanslı görüntüler. Türkçe anlatım, İngilizce altyazı.\n\n"
             if story.get("media") == "sports_video"
             else "Kısa ve şaşırtıcı bilgiler! Türkçe anlatım, İngilizce altyazı.\n\n")
    # Topic-specific hashtags: match each upload instead of repeating generic tags.
    topic_tags = ["#" + "".join(ch for ch in tag.title() if ch.isalnum()) for tag in story["tags"][:4]]
    hashtag_line = " ".join(["#Shorts"] + topic_tags)
    description = intro + "Görsel kaynakları ve lisans bilgileri:\n" + "\n".join(credits) + "\n\n" + hashtag_line + "\n"
    result = yt.videos().insert(
        part="snippet,status",
        body={"snippet": {
            "title": story["title"][:100], "description": description[:4900],
            "tags": story["tags"] + ["shorts"], "categoryId": ("17" if story.get("media") == "sports_video" else "27")
        }, "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}},
        media_body=MediaFileUpload(path, mimetype="video/mp4", resumable=True)
    ).execute()
    print("Published:", result.get("id"))


def generate_story_with_gemini(category="all"):
    """Create one original Turkish Short using the paid Gemini Pro-class model."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("Gemini key missing; using built-in story library.")
        return None

    prompt = (
        "Create one original, family-friendly YouTube Shorts script in Turkish. "
        "Return ONLY valid JSON with keys tr, en, title, tags, queries, and media. "
        "tr: natural spoken Turkish narration, about 75-115 words, strong first-sentence hook, "
        "accurate and engaging, no unsupported claims. en: concise English subtitle translation. "
        "title: compelling Turkish title under 90 characters. tags: exactly 4 short relevant tags, "
        "without #. queries: exactly 5 specific English visual-search phrases. "
        "media must be 'sports_video' for a sports topic and 'images' otherwise. "
        "Choose a varied topic from science, history, animals, technology, space, nature, "
        "general knowledge, riddles, mini stories, football or other sports, or cautious "
        "general health education. Health content must be non-diagnostic, evidence-based, "
        "and must not give treatment instructions. Do not choose gardening or agriculture. "
        "For sports, rotate across football, basketball, tennis, volleyball, athletics, swimming, "
        "gymnastics, cycling and motorsports; avoid repeating the same sport in consecutive uploads. "
        + ("The topic MUST be sports." if category == "sports" else
           "Avoid sports this time; choose a non-sports topic." if category == "non_sports" else
           "Choose any allowed topic.")
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "maxOutputTokens": 1200,
            "thinkingConfig": {"thinkingLevel": "MEDIUM"}
        }
    }

    # Gemini 4 Carbon is the current public successor in Google's Pro-class line.
    # Do not silently fall back to Flash; the user explicitly requested Pro.
    model = os.getenv("GEMINI_MODEL", "gemini-4-carbon").strip()
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + urllib.parse.quote(model) + ":generateContent"
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
            "User-Agent": "DailyShortsBot/1.0"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
        raw = data["candidates"][0]["content"]["parts"][0]["text"]
        story = json.loads(raw)

        required = ("tr", "en", "title", "tags", "queries", "media")
        if any(key not in story for key in required):
            raise ValueError("Gemini response missing required fields")
        if not all(isinstance(story[k], str) and story[k].strip()
                   for k in ("tr", "en", "title")):
            raise ValueError("Gemini returned empty script fields")
        if not isinstance(story["tags"], list) or len(story["tags"]) != 4:
            raise ValueError("Gemini returned invalid tags")
        if not isinstance(story["queries"], list) or len(story["queries"]) != 5:
            raise ValueError("Gemini returned invalid visual queries")
        if story["media"] not in ("images", "sports_video"):
            raise ValueError("Gemini returned invalid media type")
        if category == "sports" and story["media"] != "sports_video":
            raise ValueError("Gemini did not return a sports video story")
        if category == "non_sports" and story["media"] == "sports_video":
            raise ValueError("Gemini returned sports when non-sports was requested")

        story["tags"] = [str(tag).strip().lstrip("#") for tag in story["tags"]]
        story["queries"] = [str(q).strip() for q in story["queries"]]
        print("Gemini model used:", model)
        print("Story provider: Google Gemini Pro-class")
        return story
    except Exception as exc:
        detail = ""
        if hasattr(exc, "read"):
            try:
                detail = exc.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
        print(
            "Gemini Pro request or response failed; using built-in stories:",
            str(exc)[:240], detail
        )
        return None

def story_fingerprint(story):
    # Normalize title and narration so small punctuation changes cannot cause a duplicate upload.
    import re, unicodedata
    text = (str(story.get("title", "")) + " " + str(story.get("tr", ""))).casefold()
    text = unicodedata.normalize("NFKD", text)
    return re.sub(r"[^a-z0-9ğüşöçıİ]", "", text)

def load_story_history():
    path = Path(".cache/shorts_history.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []

def save_story_history(history, story):
    path = Path(".cache/shorts_history.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    history.append({"fingerprint": story_fingerprint(story), "title": story.get("title", "")})
    path.write_text(json.dumps(history[-60:], ensure_ascii=False, indent=2), encoding="utf-8")

def main():
    category = os.getenv("SHORTS_CATEGORY", "all").strip().lower()
    candidates = [
        item for item in STORIES
        if category != "sports" or item.get("media") == "sports_video"
    ]
    history = load_story_history()
    used = {item.get("fingerprint") for item in history if isinstance(item, dict)}
    # Ask Gemini for a fresh script, retrying if it repeats a previously published one.
    gemini_category = "sports" if category == "sports" else "non_sports" if category == "all" else "all"
    story = None
    for attempt in range(4):
        candidate = generate_story_with_gemini(gemini_category)
        if candidate is None:
            break
        if story_fingerprint(candidate) not in used:
            story = candidate
            break
        print("Duplicate Gemini story rejected; requesting a new script:", candidate.get("title", ""))
    if story is None:
        fresh = [item for item in (candidates or STORIES) if story_fingerprint(item) not in used]
        if not fresh:
            # If all curated stories were recently used, allow rotation only after history expires.
            fresh = candidates or STORIES
            print("All fallback stories have been used; rotating oldest history.")
            history = []
            used = set()
        story = random.choice(fresh)
    print("Selected story:", story["title"])
    with tempfile.TemporaryDirectory() as td:
        audio = os.path.join(td, "voice.mp3")
        final_video = os.path.join(td, "short.mp4")
        asyncio.run(voice(story["tr"], audio))
        total = probe_duration(audio)
        # Keep narration at its natural pace; Shorts do not need to be padded by slowing speech.
        scene_duration = total / 5
        credits, concat_lines = [], []
        if story.get("media") == "sports_video":
            # Prefer licensed stock footage; if every free provider fails, use original local motion graphics.
            for i, query in enumerate(story["queries"]):
                source_video = os.path.join(td, f"sports_source_{i}.webm")
                overlay = os.path.join(td, f"sports_overlay_{i}.png")
                clip = os.path.join(td, f"clip_{i}.mp4")
                make_video_overlay(story["tr"], story["en"], i, overlay)
                try:
                    source = find_sports_video(query, source_video)
                    credits.append(f'{source["title"]} — {source["artist"]} — {source["license"]} — {source["url"]}')
                    if source.get("provider") in ("Pexels", "Pixabay"):
                        credits.append(f'Video provided by {source["provider"]} — https://www.{source["provider"].lower()}.com')
                    make_sports_clip(source_video, overlay, scene_duration, clip)
                except Exception as exc:
                    print("All free sports footage sources failed; using original motion graphic:", query, str(exc)[:180])
                    still = os.path.join(td, f"sports_fallback_{i}.jpg")
                    make_fallback_art(query, still, sports=True)
                    subprocess.run([
                        "ffmpeg", "-y", "-loop", "1", "-i", still, "-i", overlay,
                        "-t", str(scene_duration),
                        "-filter_complex", "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='min(zoom+0.0007,1.08)':d=300:s=1080x1920:fps=30[bg];[1:v]format=rgba[ov];[bg][ov]overlay=0:0,format=yuv420p[outv]",
                        "-map", "[outv]", "-an", "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "23", "-r", str(FPS), clip
                    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                    credits.append("Original locally generated sports graphic — no external footage used.")
                concat_lines.append(f"file '{clip}'")
        else:
            last_good_photo = None
            last_good_source = None
            for i, query in enumerate(story["queries"]):
                photo = os.path.join(td, f"photo_{i}.jpg")
                scene = os.path.join(td, f"scene_{i}.jpg")
                clip = os.path.join(td, f"clip_{i}.mp4")
                try:
                    source = commons_image(query, photo)
                    last_good_photo = photo
                    last_good_source = source
                except Exception as exc:
                    print("Wikimedia image search failed; creating original local fallback art:", query, str(exc)[:180])
                    make_fallback_art(query, photo, sports=False)
                    source = {"title": "Original locally generated graphic",
                              "artist": "Daily Shorts Automation",
                              "license": "Original generated graphic",
                              "url": "https://github.com/maris5454/daily-shorts-automation"}
                    last_good_photo = photo
                    last_good_source = source
                safe_title = str(source["title"]).replace("<", "").replace(">", "").strip()
                safe_license = str(source["license"]).replace("<", "").replace(">", "").strip()
                credits.append(f'{safe_title} — {safe_license} — {source["url"]}')
                make_scene(photo, story["tr"], story["en"], i, scene, story["title"])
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
        if final_duration < 10 or final_duration > 60:
            raise RuntimeError(f"Video süresi hedef dışında (10–60 saniye): {final_duration:.1f} saniye. Yayın iptal edildi.")
        print(f"Video hazır: {final_duration:.1f} saniye, 5 farklı görsel sahne, Türkçe ses ve İngilizce altyazı.")
        upload(final_video, story, credits)
        # Persist successful uploads in the Actions cache so scheduled runs avoid repeats.
        save_story_history(history, story)

if __name__ == "__main__":
    main()