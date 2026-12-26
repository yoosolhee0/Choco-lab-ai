"""[가상] 시험용 바코드 이미지 생성(실제 제품 바코드 아님). python-barcode로 만든 가짜 번호를 깨끗한 그림 → 사진처럼 열화(기울임·흐림·노이즈·그림자·원근) 시킴.
실제 휴대폰 촬영본이 아니므로 '실제 기기 인식 검증'으로 쓰지 않는다."""
import os,io,random,sys
import numpy as np,cv2
from PIL import Image
import barcode
from barcode.writer import ImageWriter
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixtures','barcodes');os.makedirs(OUT,exist_ok=True)
def cd(d):
    s=sum(int(c)*(3 if i%2==0 else 1) for i,c in enumerate(reversed(d)));return (10-s%10)%10
def ean13(p12):return p12+str(cd(p12))
def render(kind,code,module_width=0.33):
    w=ImageWriter();b=barcode.get(kind,code,writer=w);buf=io.BytesIO();b.write(buf,options={'module_width':module_width,'module_height':18,'quiet_zone':6.5,'font_size':8,'text_distance':3,'dpi':300});buf.seek(0)
    return cv2.cvtColor(np.array(Image.open(buf).convert('RGB')),cv2.COLOR_RGB2BGR)
def on_pack(img,W=1600,H=1200,scale=.55,seed=1):
    rng=np.random.default_rng(seed);bg=np.zeros((H,W,3),np.uint8);bg[:]=(rng.integers(120,230),rng.integers(60,160),rng.integers(40,120))
    for _ in range(40):cv2.circle(bg,(int(rng.integers(0,W)),int(rng.integers(0,H))),int(rng.integers(20,120)),tuple(int(x) for x in rng.integers(0,255,3)),-1)
    bg=cv2.GaussianBlur(bg,(0,0),9);h,w=img.shape[:2];s=W*scale/w;im=cv2.resize(img,(int(w*s),int(h*s)),interpolation=cv2.INTER_AREA);hh,ww=im.shape[:2]
    y,x=(H-hh)//2,(W-ww)//2;bg[y:y+hh,x:x+ww]=im;return bg
def degrade(img,angle=7,blur=1.6,noise=10,shade=.35,persp=.04,seed=2,jpeg=55):
    rng=np.random.default_rng(seed);H,W=img.shape[:2]
    src=np.float32([[0,0],[W,0],[W,H],[0,H]]);d=persp*min(W,H);dst=src+rng.uniform(-d,d,src.shape).astype(np.float32)
    img=cv2.warpPerspective(img,cv2.getPerspectiveTransform(src,dst),(W,H),borderMode=cv2.BORDER_REPLICATE)
    M=cv2.getRotationMatrix2D((W/2,H/2),angle,1);img=cv2.warpAffine(img,M,(W,H),borderMode=cv2.BORDER_REPLICATE)
    img=cv2.GaussianBlur(img,(0,0),blur);g=np.linspace(1-shade,1,W)[None,:,None];img=(img*g).clip(0,255)
    img=(img+rng.normal(0,noise,img.shape)).clip(0,255).astype(np.uint8)
    ok,b=cv2.imencode('.jpg',img,[cv2.IMWRITE_JPEG_QUALITY,jpeg]);return cv2.imdecode(b,1)
def save(n,img,q=92):cv2.imwrite(os.path.join(OUT,n),img,[cv2.IMWRITE_JPEG_QUALITY,q] if n.endswith('.jpg') else [])
CODES={'A':ean13('880123456789'),'B':ean13('541234500011'),'C':ean13('690987650012'),'D':ean13('301234567890')}   # 가짜 번호
upc=barcode.get('upca','03600029145');UPC_A=upc.get_fullcode()
if __name__=='__main__':
    import json;json.dump({**CODES,'UPC_A':UPC_A,'EAN8':'96385074'},open(os.path.join(OUT,'codes.json'),'w'))
    save('A_clean.png',render('ean13',CODES['A'][:12]))
    save('A_pack.jpg',on_pack(render('ean13',CODES['A'][:12])))
    save('A_photo_mild.jpg',degrade(on_pack(render('ean13',CODES['A'][:12])),angle=5,blur=1.2,noise=6,shade=.2,persp=.02,seed=3,jpeg=70))
    save('B_photo_hard.jpg',degrade(on_pack(render('ean13',CODES['B'][:12],.30),seed=4),angle=14,blur=2.2,noise=14,shade=.45,persp=.06,seed=5,jpeg=45))
    save('C_upside_down.jpg',cv2.rotate(on_pack(render('ean13',CODES['C'][:12]),seed=6),cv2.ROTATE_180))
    save('D_rot90.jpg',cv2.rotate(on_pack(render('ean13',CODES['D'][:12]),seed=7),cv2.ROTATE_90_CLOCKWISE))
    save('UPCA.png',on_pack(render('upca',UPC_A[:11]),seed=8))
    save('EAN8.png',on_pack(render('ean8','9638507'),seed=9))
    save('A_small_in_big.jpg',on_pack(render('ean13',CODES['A'][:12]),W=3000,H=2200,scale=.22,seed=10))
    # 막대 일부를 지워 훼손(읽기 실패 또는 체크숫자 실패여야 함)
    bad=on_pack(render('ean13',CODES['A'][:12]));h,w=bad.shape[:2];bad[int(h*.20):int(h*.80),int(w*.42):int(w*.60)]=(200,200,200);save('A_damaged.jpg',bad)
    save('blank_noise.jpg',(np.random.default_rng(1).normal(128,40,(900,1200,3))).clip(0,255).astype(np.uint8))
