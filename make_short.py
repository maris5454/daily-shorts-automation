
from datetime import date
from pathlib import Path
import subprocess
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont

FACTS = [
    ("OCTOPUSES HAVE THREE HEARTS", "Two hearts pump blood to the gills. The third pumps it to the rest of the body."),
    ("A DAY ON VENUS IS LONGER THAN ITS YEAR", "Venus takes about 243 Earth days to rotate once, but about 225 Earth days to orbit the Sun."),
    ("SHARKS ARE OLDER THAN TREES", "Shark ancestors appeared hundreds of millions of years ago, before the first trees evolved."),
    ("BANANAS ARE BOTANICALLY BERRIES", "In botanical terms, bananas are berries, while strawberries are not true berries."),
    ("LIGHTNING IS HOTTER THAN THE SUN'S SURFACE", "A lightning channel can reach roughly 30,000 kelvin.")
]

def main():
    title, body = FACTS[(date.today() - date(2026, 1, 1)).days % len(FACTS)]
    out = Path("output")
    out.mkdir(exist_ok=True)

    audio = out / "voice.mp3"
    image = out / "cover.png"
    video = out / "short.mp4"

    gTTS(text=f"{title}. {body} Follow for more amazing facts!", lang="en").save(str(audio))

    im = Image.new("RGB", (1080, 1920), (12, 22, 42))
    draw = ImageDraw.Draw(im)

    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    title_font = ImageFont.truetype(font_path, 76)
    body_font = ImageFont.truetype(font_path, 43)

    draw.text((90, 300), "DAILY WOW", font=body_font, fill=(100, 210, 255))
    draw.multiline_text((90, 650), title, font=title_font, fill="white", spacing=25)
    draw.multiline_text((90, 1050), body, font=body_font, fill=(220, 232, 245), spacing=20)
    draw.text((90, 1650), "FOLLOW FOR MORE #SHORTS", font=body_font, fill=(100, 210, 255))

    im.save(image)

    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-i", str(image),
        "-i", str(audio), "-c:v", "libx264", "-tune", "stillimage",
        "-c:a", "aac", "-pix_fmt", "yuv420p", "-shortest",
        "-vf", "scale=1080:1920", "-r", "30", str(video)
    ], check=True)

    (out / "metadata.txt").write_text(
        f"{title.title()} #Shorts\n{body}\n#shorts #facts #science",
        encoding="utf-8"
    )

    print("Video created:", video)

if __name__ == "__main__":
    main()
