import os, random, subprocess, tempfile, asyncio
from pathlib import Path
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

FACTS = [
 ("Ahtapotların üç kalbi vardır.", "Octopuses have three hearts."),
 ("Venüs'te bir gün, bir yıldan daha uzundur.", "A day on Venus is longer than its year."),
 ("Arılar dans ederek diğer arılara yiyeceğin yerini anlatır.", "Bees dance to show where food is."),
 ("Yıldırım, Güneş'in yüzeyinden daha sıcak olabilir.", "Lightning can be hotter than the surface of the Sun."),
 ("Bazı bambu türleri bir günde çok hızlı uzayabilir.", "Some bamboo species can grow remarkably fast in a day."),
 ("Kleopatra, piramitlerin yapımından çok iPhone dönemine daha yakındır.", "Cleopatra lived closer to the iPhone era than to the building of the pyramids."),
 ("Köpeklerin burun izi, insan parmak izi gibi benzersizdir.", "A dog's nose print is as unique as a human fingerprint."),
 ("Satürn'ün yoğunluğu sudan düşüktür.", "Saturn is less dense than water."),
 ("Koalaların parmak izleri insanınkine çok benzer.", "Koalas have fingerprints remarkably similar to humans."),
 ("Muz botanik açıdan bir meyvedir ve çilek gerçek bir botanik yemiş değildir.", "Botanically, bananas are berries, while strawberries are not."),
 ("Dünya'daki oksijenin önemli bir bölümü okyanuslardaki planktonlardan gelir.", "A large share of Earth's oxygen comes from ocean plankton."),
 ("Zürafaların boyunlarında da insanlar gibi yedi omur vardır.", "Giraffes have seven neck vertebrae, just like humans."),
 ("Bal, uygun koşullarda çok uzun süre bozulmadan kalabilir.", "Honey can remain preserved for an exceptionally long time under suitable conditions."),
 ("Kargalar insan yüzlerini tanıyabilir.", "Crows can recognize human faces."),
 ("Ay her yıl Dünya'dan yaklaşık 3,8 santimetre uzaklaşır.", "The Moon moves about 3.8 centimeters away from Earth each year."),
 ("Kelebekler tat alma duyularını ayaklarıyla kullanır.", "Butterflies taste with their feet."),
 ("Deniz samurları uyurken sürüklenmemek için birbirlerinin elini tutabilir.", "Sea otters may hold hands while resting so they do not drift apart."),
 ("Bir bulutun ağırlığı yüzlerce ton olabilir.", "A cloud can weigh hundreds of tons."),
 ("Penguenlerin dizleri vardır; tüylerinin altında gizlidir.", "Penguins have knees, hidden beneath their feathers.")
]
def get_font(size):
    p="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(p,size) if Path(p).exists() else ImageFont.load_default()
def lines(draw,text,fnt,width):
    out=[]; cur=""
    for word in text.split():
        test=(cur+" "+word).strip()
        if draw.textbbox((0,0),test,font=fnt)[2] <= width: cur=test
        else:
            if cur: out.append(cur)
            cur=word
    if cur: out.append(cur)
    return out
def make_card(tr,en,path):
    im=Image.new("RGB",(1080,1920),(12,24,42)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((55,150,1025,1770),radius=45,fill=(23,48,72),outline=(80,170,190),width=5)
    d.text((105,270),"DID YOU KNOW?",font=get_font(52),fill=(110,220,220))
    y=610
    for s in lines(d,tr,get_font(78),850):
        d.text((105,y),s,font=get_font(78),fill="white"); y+=125
    d.line((105,1200,975,1200),fill=(80,170,190),width=4); y=1280
    for s in lines(d,en,get_font(40),850):
        d.text((105,y),s,font=get_font(40),fill=(190,220,230)); y+=65
    d.text((105,1640),"FOLLOW FOR MORE FACTS",font=get_font(42),fill=(110,220,220))
    im.save(path)
async def voice(text,path):
    await edge_tts.Communicate(text,"tr-TR-AhmetNeural",rate="-5%").save(path)
def upload(path):
    names=["YOUTUBE_CLIENT_ID","YOUTUBE_CLIENT_SECRET","YOUTUBE_REFRESH_TOKEN"]
    values={name: os.getenv(name, "").strip() for name in names}
    missing=[name for name,value in values.items() if not value]
    if missing: raise RuntimeError("GitHub Actions Secrets eksik veya boş: "+", ".join(missing))
    # Safe diagnostics: never print credential values.
    print("OAuth tanılama: client_id son 12 karakter =", values[names[0]][-12:])
    print("OAuth tanılama: client_secret karakter sayısı =", len(values[names[1]]))
    creds=Credentials(None,refresh_token=values[names[2]],token_uri="https://oauth2.googleapis.com/token",client_id=values[names[0]],client_secret=values[names[1]],scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt=build("youtube","v3",credentials=creds)
    result=yt.videos().insert(part="snippet,status",body={"snippet":{"title":"Did You Know? A surprising fact #Shorts","description":"An original quick fact. #Shorts #Facts","tags":["shorts","facts","didyouknow"],"categoryId":"27"},"status":{"privacyStatus":"public","selfDeclaredMadeForKids":False}},media_body=MediaFileUpload(path,mimetype="video/mp4",resumable=True)).execute()
    print("Published:",result.get("id"))
def main():
    tr,en=random.choice(FACTS)
    with tempfile.TemporaryDirectory() as td:
        img=os.path.join(td,"card.png"); aud=os.path.join(td,"voice.mp3"); vid=os.path.join(td,"short.mp4")
        make_card(tr,en,img); asyncio.run(voice(tr,aud))
        subprocess.run(["ffmpeg","-y","-loop","1","-i",img,"-i",aud,"-c:v","libx264","-tune","stillimage","-c:a","aac","-b:a","192k","-pix_fmt","yuv420p","-shortest","-r","30","-movflags","+faststart",vid],check=True)
        upload(vid)
if __name__=="__main__": main()
