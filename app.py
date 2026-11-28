# ============================ InkForge forensic engine ============================
from __future__ import annotations
import io, time, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H = 1000,1400; B = 16; GW,GH = W//B,H//B
_FONT_PATHS = {
 "sans":["arial.ttf","segoeui.ttf","DejaVuSans.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf","/opt/python/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf"],
 "sans_bold":["arialbd.ttf","segoeuib.ttf","DejaVuSans-Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","/opt/python/matplotlib/mpl-data/fonts/ttf/DejaVuSans-Bold.ttf"],
 "serif":["times.ttf","georgia.ttf","DejaVuSerif.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf","/opt/python/matplotlib/mpl-data/fonts/ttf/DejaVuSerif.ttf"],
 "serif_bold":["timesbd.ttf","georgiab.ttf","DejaVuSerif-Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf","/opt/python/matplotlib/mpl-data/fonts/ttf/DejaVuSerif-Bold.ttf"]}
_fc={}
def font(kind,size):
    k=(kind,size)
    if k in _fc: return _fc[k]
    f=None
    for p in _FONT_PATHS.get(kind,[]):
        try: f=ImageFont.truetype(p,size); break
        except Exception: continue
    if f is None: f=ImageFont.load_default()
    _fc[k]=f; return f
def tsize(d,t,f):
    l,tt,r,b=d.textbbox((0,0),t,font=f); return r-l,b-tt
def arr(img): return np.asarray(img).copy()
def pil(a): return Image.fromarray(np.clip(a,0,255).astype(np.uint8))
def gray_of(a): return (0.299*a[...,0]+0.587*a[...,1]+0.114*a[...,2]).astype(np.float32)
def gauss_gray(g,r): return arr(Image.fromarray(np.clip(g,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)
def jpeg(a,q):
    buf=io.BytesIO(); pil(a).save(buf,"JPEG",quality=q); buf.seek(0)
    return arr(Image.open(buf).convert("RGB"))
def blocks(x):
    h,w=x.shape[:2]; hh,ww=h//B*B,w//B*B
    return x[:hh,:ww].reshape(hh//B,B,ww//B,B).transpose(0,2,1,3)
def upsample(m,shape): return np.asarray(Image.fromarray(np.clip(m,0,1).astype(np.float32),mode="F").resize((shape[1],shape[0]),Image.BILINEAR))
def sha(a): return hashlib.sha256(a.tobytes()).hexdigest()[:16]
COMPANIES=[("Northwind Traders Ltd.","14 Harbor Lane, Bristol"),("Acme Industrial Supply","88 Foundry Road, Leeds"),("Bluepeak Consulting","3 Riverside Way, Reading")]
ITEMS=[("Widget assembly",12,45.00),("Steel bracket M8",200,2.35),("Calibration service",3,120.00),("Freight & handling",1,65.00),("Safety goggles",24,8.90),("Packing crate",6,31.50)]
def signature_img(rng,w=230,h=80,ink=(24,34,92),bg=(242,241,237)):
    im=Image.new("RGB",(w,h),bg); d=ImageDraw.Draw(im)
    t=np.linspace(0,4*math.pi,160); xs=12+(w-24)*t/(4*math.pi)
    ys=h/2+(h/3.2)*np.sin(t*1.7+rng.uniform(0,6))*np.exp(-0.06*t)+rng.normal(0,1.6,len(t))
    d.line(list(zip(xs.astype(int),ys.astype(int))),fill=ink,width=2)
    d.line([(10,h-14),(w-30,h-18)],fill=ink,width=1)
    return im
def draw_stamp(d,cx,cy,r,text,col=(178,40,40)):
    d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=col,width=3)
    d.ellipse([cx-r+9,cy-r+9,cx+r-9,cy+r-9],outline=col,width=1)
    f=font("sans_bold",15); w_,h_=tsize(d,text,f)
    d.text((cx-w_/2,cy-h_/2),text,font=f,fill=col)
def render_invoice(seed,template=0):
    rng=np.random.default_rng(seed)
    paper=(242,241,237) if template==0 else (244,243,239)
    inkc=(30,34,44) if template==0 else (26,30,38)
    im=Image.new("RGB",(W,H),paper); d=ImageDraw.Draw(im)
    comp,addr=COMPANIES[seed%len(COMPANIES)]; inv_no=f"INV-{2024+seed%3}-{1000+seed*7%9000}"; layout={}
    d.rectangle([0,0,W,118],fill=(38,46,66) if template==0 else (52,40,60))
    d.text((48,30),comp,font=font("sans_bold",34),fill=(250,250,250))
    d.text((48,76),addr,font=font("sans",17),fill=(215,218,226))
    d.text((W-260,36),"INVOICE",font=font("serif_bold",40),fill=(250,250,250))
    y=160
    d.text((48,y),f"Invoice No: {inv_no}",font=font("sans",21),fill=inkc)
    d.text((48,y+34),"Bill To: Harlow & Finch Accountants",font=font("sans",21),fill=inkc)
    d.text((48,y+68),"Payment terms: Net 30",font=font("sans",21),fill=inkc)
    date_txt=f"Date: {12+seed%15}/0{1+seed%9}/2025"
    d.text((620,y),date_txt,font=font("sans",21),fill=inkc)
    tw,th=tsize(d,date_txt,font("sans",21)); layout["date"]=(612,y-10,616+tw+12,y+th+14)
    ty=320; d.rectangle([44,ty,W-44,ty+44],fill=(228,230,236))
    for x,txt in [(56,"DESCRIPTION"),(560,"QTY"),(680,"UNIT"),(830,"AMOUNT")]:
        d.text((x,ty+11),txt,font=font("sans_bold",19),fill=(40,44,56))
    rows=[ITEMS[(seed+i)%len(ITEMS)] for i in range(4)]; ry=ty+60; subtotal=0.0
    for name,qty,unit in rows:
        amt=qty*unit; subtotal+=amt
        d.text((56,ry),name,font=font("sans",21),fill=inkc)
        d.text((560,ry),str(qty),font=font("sans",21),fill=inkc)
        d.text((680,ry),f"{unit:,.2f}",font=font("sans",21),fill=inkc)
        d.text((830,ry),f"{amt:,.2f}",font=font("sans",21),fill=inkc)
        d.line([(44,ry+34),(W-44,ry+34)],fill=(205,207,214),width=1); ry+=48
    tax=subtotal*0.2; total=subtotal+tax
    d.text((620,ry+14),"Subtotal:",font=font("sans",21),fill=inkc)
    d.text((830,ry+14),f"{subtotal:,.2f}",font=font("sans",21),fill=inkc)
    d.text((620,ry+50),"VAT 20%:",font=font("sans",21),fill=inkc)
    d.text((830,ry+50),f"{tax:,.2f}",font=font("sans",21),fill=inkc)
    tby=ry+96
    d.rectangle([600,tby,W-44,tby+58],outline=(40,44,56),width=2)
    d.text((616,tby+16),"TOTAL DUE",font=font("sans_bold",22),fill=inkc)
    total_txt=f"${total:,.2f}"; f22=font("sans_bold",24); tw,th=tsize(d,total_txt,f22); tx=W-60-tw
    d.text((tx,tby+15),total_txt,font=f22,fill=inkc)
    layout["total"]=(tx-12,tby+2,W-46,tby+58); layout["total_value"]=total_txt
    sy=1080
    d.text((60,sy),"Received by:",font=font("sans",19),fill=inkc)
    sig=signature_img(rng,bg=paper); im.paste(sig,(60,sy+28))
    layout["sig_src"]=(60,sy+28,60+sig.width,sy+28+sig.height)
    d.text((564,sy),"Authorized by:",font=font("sans",19),fill=inkc)
    d.line([(564,sy+108),(864,sy+108)],fill=(120,122,130),width=1)
    layout["sig_dst"]=(564,sy+28,564+sig.width,sy+28+sig.height)
    if template==1: draw_stamp(d,880,940,62,"PAID")
    d.text((48,H-90),f"{comp}  -  {inv_no}  -  page 1 of 1",font=font("sans",16),fill=(110,112,120))
    d.text((48,H-64),"Remit to: Barclays  Sort 20-45-77  Acct 30415566",font=font("sans",16),fill=(110,112,120))
    return im,layout,{"kind":"invoice","template":template,"inv_no":inv_no,"total":total_txt}
def render_certificate(seed):
    rng=np.random.default_rng(seed); paper=(245,243,235); inkc=(34,32,40)
    im=Image.new("RGB",(W,H),paper); d=ImageDraw.Draw(im)
    d.rectangle([26,26,W-26,H-26],outline=(120,96,40),width=4)
    d.rectangle([38,38,W-38,H-38],outline=(120,96,40),width=1)
    title="Certificate of Achievement"; f=font("serif_bold",44); tw,th=tsize(d,title,f)
    d.text(((W-tw)/2,120),title,font=f,fill=(60,44,20))
    d.text(((W-360)/2,210),"This certifies that",font=font("serif",24),fill=inkc)
    name=["Alice M. Turner","Brian K. Osei","Carla J. Mendez"][seed%3]
    f=font("serif_bold",38); tw,_=tsize(d,name,f); d.text(((W-tw)/2,260),name,font=f,fill=inkc)
    d.text((120,350),"has completed the course",font=font("serif",24),fill=inkc)
    course=["Advanced Accounting","Financial Reporting","Risk & Compliance"][seed%3]
    f=font("serif_bold",30); tw,_=tsize(d,course,f); d.text(((W-tw)/2,400),course,font=f,fill=inkc)
    d.text((120,500),"with final grade:",font=font("serif",26),fill=inkc)
    gtxt=["B","C","B+"][seed%3]; f=font("serif_bold",46); d.text((430,482),gtxt,font=f,fill=(40,36,60))
    tw,th=tsize(d,gtxt,f); layout={"grade":(418,470,424+max(tw,60)+24,476+th+30),"grade_value":gtxt}
    d.text((120,600),f"Awarded on {10+seed%18} June 2025",font=font("serif",22),fill=inkc)
    sig=signature_img(rng,ink=(30,30,70),bg=paper); im.paste(sig,(120,760))
    d.line([(110,850),(400,850)],fill=(90,90,96),width=1)
    d.text((120,862),"Registrar",font=font("serif",20),fill=inkc)
    draw_stamp(d,780,800,74,"REGISTRY",col=(150,60,30))
    return im,layout,{"kind":"certificate","template":2,"inv_no":f"CERT-{seed}","total":gtxt}
def scan_degrade(img,seed):
    rng=np.random.default_rng(seed+999); a=arr(img).astype(np.float32)
    for c in range(3): a[...,c]=gauss_gray(a[...,c],0.8)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    a*=(1.0+0.018*np.sin(xx/W*2.1+seed)+0.015*np.cos(yy/H*1.7))[...,None]
    a+=rng.normal(0,7.5,a.shape).astype(np.float32)
    return jpeg(a,92).astype(np.float32)
def local_paper(a,box):
    x0,y0,x1,y1=box; pad=14
    ctx=a[max(0,y0-pad):y1+pad,max(0,x0-pad):x1+pad]; g=gray_of(ctx); m=g>190
    if m.sum()<20: return (242,241,237)
    return tuple(float(ctx[...,c][m].mean()) for c in range(3))
def tamper_amount(a,layout,seed,field_key="total",new_text=None):
    rng=np.random.default_rng(seed+555); x0,y0,x1,y1=layout[field_key]
    paper=local_paper(a,layout[field_key]); ph,pw=y1-y0,x1-x0
    a[y0:y1,x0:x1]=np.array(paper)[None,None,:]+rng.normal(0,0.35,(ph,pw,3))
    im=pil(a); d=ImageDraw.Draw(im)
    if new_text is None:
        if field_key=="total":
            v=layout.get("total_value","$1,000.00").replace("$","").replace(",","")
            new_text="$"+f"{float(v)*rng.choice([4,6,7]):,.2f}"
        else: new_text="A"
    size=26 if field_key=="total" else 42
    f=font("serif_bold",size); tw,th=tsize(d,new_text,f)
    tx=x1-10-tw if field_key=="total" else x0+8
    ty=y0+max(2,(ph-th)//2-3)
    d.text((tx,ty),new_text,font=f,fill=(12,12,16))
    mask=np.zeros((H,W),np.uint8); mask[y0:y1,x0:x1]=1
    return arr(im),mask,{"edit":"text-replace","field":field_key,"new_text":new_text,"box":(x0,y0,x1,y1)}
def tamper_blur(a,layout,seed,field_key="date"):
    x0,y0,x1,y1=layout[field_key]
    a[y0:y1,x0:x1]=arr(pil(a[y0:y1,x0:x1]).filter(ImageFilter.GaussianBlur(2.6)))
    mask=np.zeros((H,W),np.uint8); mask[y0:y1,x0:x1]=1
    return a,mask,{"edit":"local-blur","field":field_key,"box":(x0,y0,x1,y1)}
def tamper_paste(a,layout,seed):
    rng=np.random.default_rng(seed+777)
    sx0,sy0,sx1,sy1=layout["sig_src"]; dx0,dy0,dx1,dy1=layout["sig_dst"]
    patch=a[sy0:sy1,sx0:sx1].copy()
    for c in range(3): patch[...,c]=gauss_gray(patch[...,c],0.3)
    patch+=rng.normal(0,0.8,patch.shape)+1.5
    ph,pw=patch.shape[:2]; a[dy0:dy0+ph,dx0:dx0+pw]=patch
    mask=np.zeros((H,W),np.uint8); mask[dy0:dy0+ph,dx0:dx0+pw]=1
    return a,mask,{"edit":"signature-paste","field":"signature","box":(dx0,dy0,dx0+pw,dy0+ph),"src_box":(sx0,sy0,sx1,sy1)}
def second_scan(a,mask,seed):
    rng=np.random.default_rng(seed+4242)
    a=a.astype(np.float32)+rng.normal(0,2.0,a.shape).astype(np.float32)
    ang=float(rng.uniform(-0.8,0.8))
    if abs(ang)>0.15:
        a=arr(pil(a).rotate(ang,resample=Image.BICUBIC,fillcolor=(242,241,237))).astype(np.float32)
        mask=(np.asarray(Image.fromarray(mask*255).rotate(ang,resample=Image.NEAREST,fillcolor=0))>127).astype(np.uint8)
    return jpeg(a,95).astype(np.uint8),mask
def make_case(seed,kind,tamper):
    if kind=="certificate": img,layout,meta=render_certificate(seed)
    else: img,layout,meta=render_invoice(seed,template=seed%2)
    a=scan_degrade(img,seed); mask=np.zeros((H,W),np.uint8); info={"edit":"none"}
    if tamper=="amount": a,mask,info=tamper_amount(a,layout,seed)
    elif tamper=="grade": a,mask,info=tamper_amount(a,layout,seed,field_key="grade")
    elif tamper=="blur": a,mask,info=tamper_blur(a,layout,seed)
    elif tamper=="paste": a,mask,info=tamper_paste(a,layout,seed)
    a,mask=second_scan(a,mask,seed)
    meta.update({"seed":seed,"tamper":tamper or "clean","info":info})
    return a,mask,meta
def normalize(a):
    t0=time.perf_counter(); g=gray_of(a)
    th=np.asarray(Image.fromarray(g.astype(np.uint8)).resize((W//4,H//4),Image.BILINEAR))
    binm=(th<150).astype(np.float32); best_ang,best_score=0.0,-1.0
    for ang in np.arange(-1.5,1.51,0.25):
        r=np.asarray(Image.fromarray((binm*255).astype(np.uint8)).rotate(float(ang),resample=Image.BILINEAR,fillcolor=0)).astype(np.float32)
        prof=r.sum(axis=1); score=float(np.var(np.diff(prof)))
        if score>best_score: best_score,best_ang=score,float(ang)
    if abs(best_ang)>0.2:
        a=arr(pil(a).rotate(best_ang,resample=Image.BICUBIC,fillcolor=(242,241,237))); g=gray_of(a)
    lo,hi=np.percentile(g,1),np.percentile(g,99.5)
    return a,g,{"deskew_deg":round(best_ang,2),"contrast":[round(float(lo),1),round(float(hi),1)]},time.perf_counter()-t0
def noise_cue(g):
    t0=time.perf_counter()
    hp=np.abs(g-gauss_gray(g,0.9))
    dark=(g<100).astype(np.float32)*255; darkdens=gauss_gray(dark,6.0)/255.0
    paper0=((g>195)&(darkdens<0.35)).astype(np.uint8)*255
    paper=np.asarray(Image.fromarray(paper0).filter(ImageFilter.MinFilter(15)))>0
    hb=blocks(hp); pb=blocks(paper); gh,gw=hb.shape[:2]
    cnt=pb.sum(axis=(2,3))
    pv=np.where(pb,hb,np.nan).reshape(gh,gw,-1); ps=np.sort(pv,axis=-1)
    med=np.full((gh,gw),np.nan,np.float32)
    fc=cnt.ravel(); fp=ps.reshape(gh*gw,-1); ok=fc>10
    med.ravel()[ok]=fp[np.arange(gh*gw)[ok],(fc[ok]//2).astype(int)]
    valid=(cnt>=60)&np.isfinite(med)
    base=float(np.median(med[valid])) if valid.sum()>=20 else 1.0
    expected=np.full((gh,gw),base,np.float32)
    medf=np.where(valid,med,base)
    low=np.clip((expected-medf)/(expected*0.6+1e-6),0,1)
    low=np.where(medf<0.62*expected,low,low*0.08)
    low[~valid]=0.0
    low[:2,:]=0.0; low[-2:,:]=0.0; low[:,:2]=0.0; low[:,-2:]=0.0
    lp=np.pad(low,1)
    dil=np.maximum.reduce([low,lp[:-2,1:-1],lp[2:,1:-1],lp[1:-1,:-2],lp[1:-1,2:]])
    low=np.where(valid,low,np.maximum(low,dil))
    ev={"paper_noise_sigma":round(base,2),"min_block_sigma":round(float(np.min(med[valid])),2) if valid.sum() else 0.0}
    return low.astype(np.float32),medf,base,ev,time.perf_counter()-t0
def _strip_lines(ink):
    a=ink.astype(np.uint8)
    cs=np.pad(a.cumsum(axis=1),((0,0),(1,0))); win=cs[:,160:]-cs[:,:-160]
    hm=np.zeros_like(a); hm[:,159:]=(win==160)
    for _ in range(6):
        hm[:,1:]|=hm[:,:-1]&a[:,1:]; hm[:,:-1]|=hm[:,1:]&a[:,:-1]
    cs2=np.pad(a.cumsum(axis=0),((1,0),(0,0))); win2=cs2[52:,:]-cs2[:-52,:]
    vm=np.zeros_like(a); vm[51:,:]=(win2==52)
    for _ in range(6):
        vm[1:,:]|=vm[:-1,:]&a[1:,:]; vm[:-1,:]|=vm[1:,:]&a[:-1,:]
    return ink&~((hm|vm).astype(bool))
def _words(g):
    ink=_strip_lines(g<150); rows=ink.sum(axis=1); bands,y=[],0
    while y<H:
        if rows[y]>3:
            y2=y
            while y2+1<H and (rows[y2+1]>3 or (y2+3<H and rows[y2+1:y2+4].max()>3)): y2+=1
            if 7<=y2-y+1<=60: bands.append((y,y2+1))
            y=y2+1
        else: y+=1
    out=[]
    for (y0,y1) in bands:
        cols=ink[y0:y1].sum(axis=0); x=0
        while x<W:
            if cols[x]>0:
                x2=x
                while x2+1<W and (cols[x2+1]>0 or (x2+6<W and cols[x2+1:x2+7].max()>0)): x2+=1
                if x2-x+1>=12: out.append((x,y0,x2+1,y1))
                x=x2+1
            else: x+=1
    return out
def ink_cue(a,g):
    t0=time.perf_counter(); hp=np.abs(g-gauss_gray(g,1.0))
    words=_words(g); feats,boxes=[],[]
    for (x0,y0,x1,y1) in words:
        sub=g[y0:y1,x0:x1]
        if float(np.median(sub))<170: continue
        m=sub<80; n=int(m.sum())
        if n<20: continue
        dens0=float((sub<150).mean())
        if dens0>0.55: continue
        rgb=a[y0:y1,x0:x1]
        chroma=float(np.median(rgb[...,0][m])-np.median(rgb[...,2][m]))
        if abs(chroma)>25: continue
        sharp=float(np.sort(hp[y0:y1,x0:x1][m])[-max(5,n//5):].mean())
        feats.append([y1-y0,chroma,sharp,dens0]); boxes.append((x0,y0,x1,y1))
    m=np.zeros((GH,GW),np.float32); ev_words=[]
    if len(feats)>=8:
        F=np.asarray(feats,np.float32); hgt=F[:,0]
        for i,(x0,y0,x1,y1) in enumerate(boxes):
            peers=np.abs(hgt-hgt[i])<=6
            if peers.sum()<5: peers=np.abs(hgt-hgt[i])<=16
            if peers.sum()<4: continue
            P=F[peers]; med=np.median(P,axis=0)
            mad=np.median(np.abs(P-med),axis=0)*1.4826
            mad=np.maximum(mad,np.array([2.0,2.5,4.0,0.045],np.float32))
            z=(F[i]-med)/mad
            zc=abs(float(z[1])); zs=float(z[2]); zd=abs(float(z[3]))
            score=0.62*np.clip((zc-2.2)/4.0,0,1)+0.38*np.clip((zs-2.2)/4.0,0,1)
            score=max(score,0.5*np.clip((zd-3.2)/4.0,0,1))
            if score>0.12:
                bx0,by0,bx1,by1=x0//B,y0//B,min(GW-1,x1//B),min(GH-1,y1//B)
                m[by0:by1+1,bx0:bx1+1]=np.maximum(m[by0:by1+1,bx0:bx1+1],score)
                if score>0.3:
                    why=[]
                    if zc>2.2: why.append(f"ink chroma z={zc:.1f}")
                    if zs>2.2: why.append(f"stroke crispness z={zs:.1f}")
                    if zd>3.2: why.append(f"stroke density z={zd:.1f}")
                    ev_words.append({"box":(x0,y0,x1,y1),"score":round(float(score),3),"why":why})
    ev_words.sort(key=lambda w:-w["score"])
    return m,ev_words[:6],time.perf_counter()-t0
BS_CM=24
def _best_ncc(b1,b2,rad=8):
    P=48; v1=b1-b1.mean(); v2=b2-b2.mean()
    n1=float(np.sqrt((v1*v1).sum())); n2=float(np.sqrt((v2*v2).sum()))
    if n1<1e-3 or n2<1e-3: return 0.0,0,0
    canvas=np.zeros((P,P),np.float32); canvas[:BS_CM,:BS_CM]=v2
    corr=np.fft.irfft2(np.fft.rfft2(v1,s=(P,P))*np.conj(np.fft.rfft2(canvas)),s=(P,P))
    best,bsy,bsx=-1.0,0,0
    for sy in range(-rad,rad+1,2):
        for sx in range(-rad,rad+1,2):
            v=float(corr[sy%P,sx%P])
            if v>best: best,bsy,bsx=v,sy,sx
    return best/(n1*n2),bsy,bsx
def copymove_cue(g,noise_std,noise_base):
    t0=time.perf_counter(); S=12; BS=BS_CM
    sw=np.lib.stride_tricks.sliding_window_view(g,(BS,BS))[::S,::S]
    ny,nx=sw.shape[:2]; flat=sw.reshape(ny,nx,-1)
    sd=flat.std(axis=-1); inkf=(flat<150).mean(axis=-1)
    rm=sw.mean(axis=3).std(axis=2); cm=sw.mean(axis=2).std(axis=2)
    keep=(sd>=14)&(inkf>=0.05)&(inkf<=0.75)&(np.minimum(rm,cm)>=5)
    ys,xs=np.where(keep); buckets={}; meta_b=[]; band_list=[]
    for y,x in zip(ys,xs):
        blk=sw[y,x]; d6=blk.reshape(6,4,6,4).mean(axis=(1,3)).ravel()
        bits=(d6>np.median(d6)).astype(np.uint8)
        w6=np.array([32,16,8,4,2,1],np.uint8)
        bands=tuple(int(bits[b*6:(b+1)*6]@w6) for b in range(6))
        idx=len(meta_b); meta_b.append((int(x)*S,int(y)*S,blk.copy())); band_list.append(bands)
        for b in range(6): buckets.setdefault((b,bands[b]),[]).append(idx)
    if len(meta_b)==0:
        return np.zeros((GH,GW),np.float32),[],time.perf_counter()-t0
    coords=np.array([(x,y) for (x,y,_) in meta_b],np.int32)
    V=np.stack([(b-b.mean()).ravel() for (_,_,b) in meta_b]).astype(np.float32)
    norms=np.sqrt((V*V).sum(axis=1))+1e-6; Vn=V/norms[:,None]
    band_arr=np.array(band_list,np.uint8)
    votes={}
    for key,idxs in buckets.items():
        K=len(idxs)
        if K<2 or K>600: continue
        ii=np.array(idxs); G=Vn[ii]@Vn[ii].T
        iu=np.triu_indices(K,1); cand=G[iu]>0.55
        li,ri=iu[0][cand],iu[1][cand]
        if len(li)==0: continue
        gi,gr=ii[li],ii[ri]
        dxy=coords[gr]-coords[gi]
        far=(dxy[:,0]**2+dxy[:,1]**2)>=80*80
        shared=(band_arr[gi]==band_arr[gr]).sum(axis=1)>=2
        sel=far&shared
        gi,gr,li,ri=gi[sel],gr[sel],li[sel],ri[sel]
        dxy=dxy[sel]
        for k in range(len(gi)):
            raw=float(G[li[k],ri[k]])
            dx,dy=int(dxy[k,0]),int(dxy[k,1])
            if raw>0.90: ncc,sy,sx=raw,0,0
            else: ncc,sy,sx=_best_ncc(meta_b[gi[k]][2],meta_b[gr[k]][2])
            if ncc>0.93: votes.setdefault(((dx+sx)//16,(dy+sy)//16),[]).append((int(gi[k]),int(gr[k]),ncc))
    m=np.zeros((GH,GW),np.float32); ev=[]
    for off,plist in votes.items():
        if len(plist)<12: continue
        cells={}
        for (i,j,ncc) in plist:
            x,y,_=meta_b[j]; c=(x//64,y//64)
            cells.setdefault(c,[]).append((i,j,ncc))
        seen_c=set(); comps=[]
        for c0 in cells:
            if c0 in seen_c: continue
            stack=[c0]; comp=set()
            while stack:
                c=stack.pop()
                if c in comp or c not in cells: continue
                comp.add(c); seen_c.add(c)
                for dy in (-1,0,1):
                    for dx in (-1,0,1):
                        nb=(c[0]+dx,c[1]+dy)
                        if nb in cells and nb not in comp: stack.append(nb)
            comps.append(comp)
        for comp in comps:
            pl=[p for c in comp for p in cells[c]]
            if len(pl)<8: continue
            src_ids=sorted({p[0] for p in pl}); dst_ids=sorted({p[1] for p in pl})
            def bbox(ids):
                xs_=[meta_b[i][0] for i in ids]; ys_=[meta_b[i][1] for i in ids]
                return (min(xs_),min(ys_),max(xs_)+BS,max(ys_)+BS)
            bA,bB=bbox(src_ids),bbox(dst_ids); ok_shape=True
            for (bx0,by0,bx1,by1) in (bA,bB):
                bw_,bh_=bx1-bx0,by1-by0
                if bw_<70 or bh_<40 or bw_>520 or bh_>520 or bw_*bh_<5500: ok_shape=False
            if not ok_shape: continue
            inkfs=[float((meta_b[i][2]<150).mean()) for i in dst_ids]
            if float(np.mean(inkfs))>0.20: continue
            def nsupport(bb):
                x0,y0,x1,y1=bb
                sl=noise_std[y0//B:min(GH,y1//B+1),x0//B:min(GW,x1//B+1)]
                return float(np.mean(np.clip((noise_base-sl)/(noise_base+1e-6),0,1))) if sl.size else 0.0
            sA,sB=nsupport(bA),nsupport(bB)
            dst,src_=(bB,bA) if sB>=sA else (bA,bB)
            strength=float(np.clip(0.62+0.03*len(pl),0,1))
            x0,y0,x1,y1=dst
            m[y0//B:min(GH,y1//B+1),x0//B:min(GW,x1//B+1)]=np.maximum(m[y0//B:min(GH,y1//B+1),x0//B:min(GW,x1//B+1)],strength)
            ev.append({"dst":dst,"src":src_,"pairs":len(pl),"mean_ncc":round(float(np.mean([p[2] for p in pl])),3),"offset":(off[0]*16,off[1]*16)})
    ev.sort(key=lambda e:-e["pairs"])
    return m,ev[:4],time.perf_counter()-t0
def fuse(nmap,imap,cmap,weights=(1.,1.,1.),block_thr=0.84,img_thr=0.15):
    w1,w2,w3=weights
    n=np.clip(nmap*w1,0,1); i=np.clip(imap*w2,0,1); c=np.clip(cmap*w3,0,1)
    heat=1-(1-n)*(1-i)*(1-c)
    k=np.array([[0.05,0.1,0.05],[0.1,0.4,0.1],[0.05,0.1,0.05]])
    sm=np.zeros_like(heat); hp=np.pad(heat,1)
    for dy in range(3):
        for dx in range(3): sm+=k[dy,dx]*hp[dy:dy+GH,dx:dx+GW]
    heat=np.clip(0.75*heat+0.25*sm,0,1)
    pred=heat>block_thr
    pp=np.pad(pred.astype(np.uint8),1)
    nb=sum(pp[dy:dy+GH,dx:dx+GW] for dy in range(3) for dx in range(3))-pred
    pred=pred&(nb>=1)
    excess=np.clip((heat-block_thr)/max(1e-6,1.0-block_thr),0,1)
    hp2=np.pad(excess,1)
    locmean=sum(hp2[dy:dy+GH,dx:dx+GW] for dy in range(3) for dx in range(3))/9.0
    peak=float(locmean.max())
    img_score=float(np.clip(0.7*peak+0.3*float(excess.max()),0,1))
    return heat,pred,img_score
DEFAULT_CAL={"block_thr":0.84,"img_thr":0.15,"weights":(1.,1.,1.)}
def analyze(a,cal=None):
    t0=time.perf_counter(); cal=cal or DEFAULT_CAL
    na,g,nev,nt=normalize(a)
    nmap,nstd,nbase,nev2,nct=noise_cue(g)
    imap,iev,ict=ink_cue(na,g)
    cmap,cev,cct=copymove_cue(g,nstd,nbase)
    heat,pred,score=fuse(nmap,imap,cmap,cal.get("weights",(1,1,1)),cal["block_thr"],cal["img_thr"])
    heat_px=upsample(heat,(H,W)); mask_px=upsample(pred.astype(np.float32),(H,W))>0.5
    flagged=score>=cal["img_thr"]
    if flagged: conf=float(np.clip(0.55+0.45*(score-cal["img_thr"])/(1-cal["img_thr"]+1e-6),0.55,0.99))
    else: conf=float(np.clip(0.6+0.35*(cal["img_thr"]-score)/(cal["img_thr"]+1e-6),0.6,0.97))
    abstain=abs(score-cal["img_thr"])<0.07
    return {"norm":na,"gray":g,"heat":heat,"heat_px":heat_px,"mask":mask_px,"score":score,"flagged":bool(flagged),
            "confidence":conf,"abstain":bool(abstain),"cues":{"noise":nmap,"ink":imap,"copymove":cmap},
            "evidence":{"normalizer":{**nev,**nev2},"ink_words":iev,"copymove":cev},
            "times":{"normalizer":nt,"noise":nct,"ink":ict,"copymove":cct,"total":time.perf_counter()-t0},"hash":sha(a)}
def pixel_f1(pred,gt):
    p=pred.astype(bool); t=gt.astype(bool); tp=float((p&t).sum())
    if tp==0: return 0.0
    prec=tp/max(p.sum(),1); rec=tp/max(t.sum(),1)
    return 2*prec*rec/max(prec+rec,1e-9)
def auroc(scores,labels):
    s=np.asarray(scores,float); y=np.asarray(labels,int)
    order=np.argsort(s); ranks=np.empty(len(s),float); ranks[order]=np.arange(1,len(s)+1)
    _,inv,cnt=np.unique(s,return_inverse=True,return_counts=True)
    sums=np.zeros(len(cnt)); np.add.at(sums,inv,ranks); ranks=(sums/cnt)[inv]
    npos=int(y.sum()); nneg=len(y)-npos
    if npos==0 or nneg==0: return 0.5
    return float((ranks[y==1].sum()-npos*(npos+1)/2)/(npos*nneg))
def calibrate(clean_results,qb=0.999,qi=0.985):
    bvals=np.concatenate([r["heat"].ravel() for r in clean_results])
    ivals=np.array([r["score"] for r in clean_results])
    return {"block_thr":max(0.55,float(np.quantile(bvals,qb))),"img_thr":max(0.15,float(np.quantile(ivals,qi))),"weights":(1.,1.,1.)}

# ============================ InkForge service layer ============================
import base64, json, datetime, zipfile
from dataclasses import dataclass
import pandas as pd
import streamlit as st

APP_VERSION = "1.1.0"
ACCENT = "#ff5a36"

@dataclass(frozen=True)
class Targets:
    f1: float = 0.75
    auroc: float = 0.93
    ffr: float = 0.03
    time: float = 10.0
TARGETS = Targets()

REGISTRY = [
    {"component": "Normalizer", "version": "1.0.0", "kind": "deterministic", "sha": hashlib.sha256(b"profile-deskew-v1").hexdigest()[:12]},
    {"component": "Residual Analyzer", "version": "1.1.0", "kind": "SRM-style high-pass", "sha": hashlib.sha256(b"noise-floor-v1.1").hexdigest()[:12]},
    {"component": "Line Consistency", "version": "1.1.0", "kind": "robust word statistics", "sha": hashlib.sha256(b"ink-chroma-v1.1").hexdigest()[:12]},
    {"component": "Copy-Move Finder", "version": "1.1.0", "kind": "ordinal LSH + NCC", "sha": hashlib.sha256(b"ordinal-lsh-v1.1").hexdigest()[:12]},
    {"component": "Fusion Model", "version": "1.0.0", "kind": "probabilistic OR", "sha": hashlib.sha256(b"prob-or-v1").hexdigest()[:12]},
    {"component": "Calibration", "version": "1.0.0", "kind": "conformal quantiles", "sha": hashlib.sha256(b"conformal-q-v1").hexdigest()[:12]},
]
STAGES = ["Normalizer", "Residual Analyzer", "Line Consistency", "Copy-Move Finder", "Fusion Model", "Report Builder"]

def now() -> str:
    return datetime.datetime.now().strftime("%H:%M:%S")

def log_event(event: str, detail: str) -> None:
    st.session_state.audit.append({"time": now(), "event": event, "detail": detail})

def png_bytes(a: np.ndarray) -> bytes:
    buf = io.BytesIO(); pil(a).save(buf, "PNG"); return buf.getvalue()

def overlay_rgb(a: np.ndarray, heat_px: np.ndarray, alpha: float = 0.55) -> np.ndarray:
    h = np.clip(heat_px, 0, 1)
    warm = np.zeros_like(a, np.float32)
    warm[..., 0] = 255; warm[..., 1] = 90 + 80*(1-h); warm[..., 2] = 30
    mix = a.astype(np.float32)*(1-alpha*h[..., None]) + warm*(alpha*h[..., None])
    return np.clip(mix, 0, 255).astype(np.uint8)

def cue_map_rgb(m: np.ndarray, shape) -> np.ndarray:
    return overlay_rgb(np.full((*shape, 3), 242, np.uint8), upsample(m, shape), 0.75)

def heat_legend(width: int = 320, height: int = 34) -> Image.Image:
    im = Image.new("RGB", (width, height), (16, 18, 24)); d = ImageDraw.Draw(im)
    for x in range(width):
        t = x/(width-1)
        col = (int(242*(1-0.55*t)+255*0.55*t), int(241*(1-0.55*t)+(90+80*(1-t))*0.55*t), int(237*(1-0.55*t)+30*0.55*t))
        d.line([(x, 4), (x, 18)], fill=col)
    d.text((2, 20), "0.0  clean", font=font("sans", 11), fill=(150, 156, 170))
    d.text((width-70, 20), "1.0  tamper", font=font("sans", 11), fill=(255, 120, 90))
    return im

def auto_crop(a: np.ndarray, heat_px: np.ndarray, cw: int = 440, ch: int = 330) -> tuple:
    hb = blocks(np.asarray(heat_px, np.float32)).mean(axis=(2, 3))
    by, bx = np.unravel_index(int(np.argmax(hb)), hb.shape)
    cy, cx = by*B + B//2, bx*B + B//2
    x0 = max(0, min(W-cw, cx-cw//2)); y0 = max(0, min(H-ch, cy-ch//2))
    return a[y0:y0+ch, x0:x0+cw], (x0, y0, x0+cw, y0+ch)

def stamp_regions(a: np.ndarray) -> list:
    """Detect colored-ink / seal regions (red seals, blue signatures) via chroma clustering."""
    rgb = a.astype(np.int16)
    chroma = rgb[..., 0] - rgb[..., 2]
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    mask = (np.abs(chroma) > 35) & (sat > 45)
    mb = blocks(mask.astype(np.float32)).mean(axis=(2, 3))
    cells = set(map(tuple, np.argwhere(mb > 0.05)))
    seen, out = set(), []
    for c0 in cells:
        if c0 in seen: continue
        stack, comp = [c0], set()
        while stack:
            c = stack.pop()
            if c in comp or c not in cells: continue
            comp.add(c); seen.add(c)
            for dy in (-2, -1, 0, 1, 2):
                for dx in (-2, -1, 0, 1, 2):
                    nb = (c[0]+dy, c[1]+dx)
                    if nb in cells and nb not in comp: stack.append(nb)
        ys = [c[0] for c in comp]; xs = [c[1] for c in comp]
        box = (min(xs)*B, min(ys)*B, (max(xs)+1)*B, (max(ys)+1)*B)
        bw, bh = box[2]-box[0], box[3]-box[1]
        sub = a[box[1]:box[3], box[0]:box[2]]; sm = mask[box[1]:box[3], box[0]:box[2]]
        npx = int(sm.sum())
        if npx < 60: continue
        if bw*bh > 0.25*W*H and npx/(bw*bh) < 0.05: continue   # page border, not a seal
        mean_col = tuple(int(sub[..., c][sm].mean()) for c in range(3))
        kind = "red seal / stamp" if mean_col[0]-mean_col[2] > 60 else ("blue ink / signature" if mean_col[2]-mean_col[0] > 40 else "colored ink")
        out.append({"box": box, "area": npx, "color": mean_col, "kind": kind, "coverage": round(npx/(bw*bh), 3)})
    out.sort(key=lambda r: -r["area"])
    return out[:6]

def fired_cues(res: dict) -> list:
    out = []
    n, i, c = res["cues"]["noise"], res["cues"]["ink"], res["cues"]["copymove"]
    if float(n.max()) > 0.45:
        out.append({"cue": "Noise residual", "strength": float(n.max()),
                    "detail": f"Paper noise floor {res['evidence']['normalizer']['paper_noise_sigma']}σ; "
                              f"quietest block {res['evidence']['normalizer']['min_block_sigma']}σ — "
                              f"repaint/blur drops the sensor-noise floor."})
    if float(i.max()) > 0.30:
        w = res["evidence"]["ink_words"][0] if res["evidence"]["ink_words"] else None
        why = "; ".join(w["why"]) if w else "font/ink outlier"
        out.append({"cue": "Font & ink consistency", "strength": float(i.max()),
                    "detail": f"Word outlier at {w['box'] if w else '—'}: {why}."})
    if float(c.max()) > 0.45 and res["evidence"]["copymove"]:
        e = res["evidence"]["copymove"][0]
        out.append({"cue": "Copy-move", "strength": float(c.max()),
                    "detail": f"Region {e['dst']} duplicates source {e['src']} "
                              f"({e['pairs']} block pairs, NCC {e['mean_ncc']})."})
    return out

def verdict(res: dict) -> tuple:
    if res["abstain"]:
        return "UNCERTAIN", "Score inside the abstention band — routed to human review."
    if res["flagged"]:
        return "TAMPER SUSPECTED", "Localized evidence exceeds the calibrated clean-scan threshold."
    return "NO TAMPER DETECTED", "All cues below the calibrated clean-scan threshold."

def verdict_class(res: dict) -> str:
    return "b-amber" if res["abstain"] else ("b-red" if res["flagged"] else "b-green")

def b64_png(a: np.ndarray, width: int = 460) -> str:
    im = pil(a); im.thumbnail((width, width*2))
    return base64.b64encode(png_bytes(arr(im))).decode()

def report_html(name: str, meta: dict, res: dict, ov: np.ndarray, reviewer: str = "—") -> str:
    v, why = verdict(res)
    rows = "".join(f"<tr><td>{c['cue']}</td><td>{c['strength']:.2f}</td><td>{c['detail']}</td></tr>" for c in fired_cues(res)) or \
           "<tr><td colspan='3'>No cue exceeded its threshold.</td></tr>"
    ev = res["evidence"]["normalizer"]
    regs = "".join(f"<tr><td>{r['component']}</td><td>{r['version']}</td><td>{r['kind']}</td><td>{r['sha']}</td></tr>" for r in REGISTRY)
    crop, box = auto_crop(ov, res["heat_px"])
    return f"""<html><head><meta charset='utf-8'><title>InkForge evidence — {name}</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:32px;color:#1a1d24}}h1{{color:#ff5a36}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccd0d8;padding:8px;font-size:13px;text-align:left}}
.adv{{background:#fff3ef;border:1px solid #ff5a36;padding:12px;border-radius:8px;font-size:13px}}
img{{border:1px solid #ccd0d8;border-radius:6px}}.mono{{font-family:Consolas,monospace}}</style></head><body>
<h1>InkForge — Evidence Report <small>v{APP_VERSION}</small></h1>
<p><b>Case:</b> {name} &nbsp; <b>SHA-256:</b> <span class='mono'>{res['hash']}</span> &nbsp; <b>Generated:</b> {now()} &nbsp; <b>Reviewer:</b> {reviewer}</p>
<p><b>Verdict:</b> {v} &nbsp; <b>Tamper score:</b> {res['score']:.3f} &nbsp; <b>Confidence:</b> {res['confidence']:.2f}</p><p>{why}</p>
<div class='adv'>ADVISORY EVIDENCE ONLY — not proof of fraud. A human reviewer must decide. Synthetic demo data contains no real PII.</div>
<h3>Localized evidence map</h3><img src='data:image/png;base64,{b64_png(ov)}'>
<h3>Zoomed region {box}</h3><img src='data:image/png;base64,{b64_png(crop, 520)}'>
<h3>Cues that fired</h3><table><tr><th>Cue</th><th>Strength</th><th>Evidence</th></tr>{rows}</table>
<h3>Normalization</h3><p>Deskew {ev['deskew_deg']}°; paper noise σ {ev['paper_noise_sigma']}; contrast window {ev['contrast']}.</p>
<h3>Timing</h3><p>Total {res['times']['total']:.2f}s on CPU (budget 10s/page).</p>
<h3>Model registry</h3><table><tr><th>Component</th><th>Version</th><th>Kind</th><th>Config hash</th></tr>{regs}</table>
</body></html>"""

def report_json(name: str, meta: dict, res: dict) -> str:
    return json.dumps({"app_version": APP_VERSION, "document": name,
                       "meta": {k: str(v) for k, v in meta.items()}, "hash": res["hash"],
                       "score": res["score"], "flagged": res["flagged"], "confidence": res["confidence"],
                       "abstain": res["abstain"], "cues": fired_cues(res), "evidence": res["evidence"],
                       "times": res["times"], "registry": REGISTRY, "generated": now(),
                       "disclaimer": "Advisory evidence only; human reviewer decides."}, indent=2, default=str)

def evidence_bundle(name: str, meta: dict, res: dict, ov: np.ndarray, reviewer: str = "—") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("report.html", report_html(name, meta, res, ov, reviewer))
        z.writestr("evidence.json", report_json(name, meta, res))
        z.writestr("overlay.png", png_bytes(ov))
        z.writestr("heatmap.png", png_bytes(cue_map_rgb(res["heat"], (H, W))))
        for cue in ("noise", "ink", "copymove"):
            z.writestr(f"cue_{cue}.png", png_bytes(cue_map_rgb(res["cues"][cue], (H, W))))
        crop, box = auto_crop(ov, res["heat_px"])
        z.writestr("zoom.png", png_bytes(crop))
        z.writestr("manifest.txt", f"InkForge v{APP_VERSION}\ncase={name}\nhash={res['hash']}\nzoom_box={box}\n"
                                   f"score={res['score']:.3f}\nverdict={verdict(res)[0]}\nAdvisory evidence only.\n")
    return buf.getvalue()

def confusion(scores: list, labels: list, thr: float) -> dict:
    s = np.asarray(scores); y = np.asarray(labels, int); p = (s >= thr).astype(int)
    return {"TP": int(((p == 1) & (y == 1)).sum()), "FP": int(((p == 1) & (y == 0)).sum()),
            "TN": int(((p == 0) & (y == 0)).sum()), "FN": int(((p == 0) & (y == 1)).sum())}

def build_demo(seed: int = 11) -> dict:
    specs = [("Clean invoice (control)", "invoice", None, seed),
             ("Invoice — altered amount", "invoice", "amount", seed),
             ("Invoice — pasted signature", "invoice", "paste", seed),
             ("Invoice — blurred date", "invoice", "blur", seed),
             ("Clean certificate (control)", "certificate", None, seed+1),
             ("Certificate — altered grade", "certificate", "grade", seed)]
    docs = {}
    prog = st.progress(0.0, text="Generating synthetic evidence scans…")
    for k, (name, kind, tp, s) in enumerate(specs):
        a, m, meta = make_case(s, kind, tp)
        res = analyze(a, DEFAULT_CAL)
        docs[name] = {"arr": a, "gt": m, "meta": meta, "res": res, "seed": s,
                      "case_id": f"C-{s:03d}-{(tp or 'CLN').upper()[:3]}"}
        prog.progress((k+1)/len(specs), text=f"Analyzed: {name}")
    prog.empty()
    return docs

def demo_kpis(docs: dict) -> dict:
    f1s, scores, labels, times = [], [], [], []
    for d in docs.values():
        r = d["res"]; scores.append(r["score"]); labels.append(1 if d["gt"].sum() else 0)
        times.append(r["times"]["total"])
        if d["gt"].sum(): f1s.append(pixel_f1(r["mask"], d["gt"]))
    cf = [docs[k]["res"]["flagged"] for k in docs if docs[k]["gt"].sum() == 0]
    return {"f1": float(np.mean(f1s)) if f1s else 0.0, "auroc": auroc(scores, labels),
            "ffr": float(np.mean(cf)) if cf else 0.0, "time": float(np.mean(times)), "n": len(docs)}

BENCH_CASES = [(11, "amount", "invoice"), (11, "blur", "invoice"), (11, "paste", "invoice"), (11, "grade", "certificate"),
               (23, "amount", "invoice"), (23, "paste", "invoice"), (23, "grade", "certificate"),
               (42, "blur", "invoice"), (42, "grade", "certificate"), (31, "amount", "invoice")]

def run_benchmark() -> dict:
    total = 6 + len(BENCH_CASES) + 6
    bar = st.progress(0.0, text="Calibrating on clean control scans…")
    cleans = []
    for j, s in enumerate([1, 2, 3, 4, 5, 6]):
        a, m, _ = make_case(s, "invoice" if s % 2 else "certificate", None)
        cleans.append(analyze(a, DEFAULT_CAL))
        bar.progress((j+1)/total, text=f"Clean calibration {j+1}/6")
    cal = calibrate(cleans)
    rows, scores, labels, f1s = [], [], [], []
    for j, (s, tp, kind) in enumerate(BENCH_CASES):
        a, m, meta = make_case(s, kind, tp)
        r = analyze(a, cal)
        f1 = pixel_f1(r["mask"], m); f1s.append(f1)
        scores.append(r["score"]); labels.append(1)
        rows.append({"case": f"s{s}-{tp}", "type": tp, "F1": round(f1, 3), "score": round(r["score"], 3),
                     "flagged": r["flagged"], "time_s": round(r["times"]["total"], 2)})
        bar.progress((6+j+1)/total, text=f"Tampered case {j+1}/{len(BENCH_CASES)}")
    cf = 0
    for j, s in enumerate([7, 8, 9, 10, 12, 13]):
        a, m, _ = make_case(s, "invoice" if s % 2 else "certificate", None)
        r = analyze(a, cal)
        scores.append(r["score"]); labels.append(0); cf += int(r["flagged"])
        rows.append({"case": f"s{s}-clean", "type": "clean", "F1": None, "score": round(r["score"], 3),
                     "flagged": r["flagged"], "time_s": round(r["times"]["total"], 2)})
        bar.progress((6+len(BENCH_CASES)+j+1)/total, text=f"Clean control {j+1}/6")
    bar.empty()
    return {"cal": cal, "rows": rows, "f1": float(np.mean(f1s)), "auroc": auroc(scores, labels),
            "ffr": cf/6, "time": float(np.mean([r["time_s"] for r in rows])),
            "scores": scores, "labels": labels, "conf": confusion(scores, labels, cal["img_thr"])}

SIM_SCRIPT = [
    ("00:00", "Load documents", "Clean synthetic invoice + tampered copy loaded from the seeded generator."),
    ("00:15", "Normalizer", "Deskew and forensic-safe normalization — sensor noise is preserved, not denoised."),
    ("00:30", "Residual Analyzer", "Noise-residual map: the repainted amount patch drops the paper noise floor."),
    ("00:45", "Line Consistency", "Per-word font/ink check: replacement serif digits differ from document ink."),
    ("01:00", "Copy-Move Finder", "Ordinal block hashing + NCC verification finds duplicated signatures."),
    ("01:10", "Fusion Model", "Cues fused into a calibrated heat-map; clean controls stay silent."),
    ("01:20", "Report Builder", "Evidence page assembled; human-approval gate before any escalation."),
    ("01:30", "End card", "KPI tiles: Localization F1 · Image AUROC · False flags · Analysis time."),
]

def sim_frame(doc_clean: dict, doc_tam: dict, step: int, kpis: dict) -> Image.Image:
    FW, FH = 960, 540
    fr = Image.new("RGB", (FW, FH), (13, 15, 21)); d = ImageDraw.Draw(fr)
    d.rectangle([0, 0, FW, 56], fill=(22, 25, 34))
    d.ellipse([18, 20, 34, 36], fill=(255, 90, 54))
    d.text((44, 16), "InkForge  ·  LIVE FORENSIC SIMULATION", font=font("sans_bold", 22), fill=(240, 242, 248))
    ts, title, desc = SIM_SCRIPT[step]
    d.text((FW-168, 18), f"● REC  {ts}", font=font("sans_bold", 18), fill=(255, 80, 80))
    for j in range(len(SIM_SCRIPT)):
        col = (255, 90, 54) if j == step else ((90, 200, 140) if j < step else (52, 58, 74))
        d.ellipse([18+j*22, 66, 30+j*22, 78], fill=col)
    d.text((210, 62), f"{title}", font=font("sans_bold", 22), fill=(255, 120, 90))
    d.text((18, 88), desc[:118], font=font("sans", 14), fill=(160, 166, 182))
    tam_arr, tam_res = doc_tam["arr"], doc_tam["res"]
    if step == 0: left, right = doc_clean["arr"], tam_arr
    elif step == 1: left, right = tam_arr, tam_res["norm"]
    elif step == 2: left, right = tam_arr, cue_map_rgb(tam_res["cues"]["noise"], (H, W))
    elif step == 3: left, right = tam_arr, cue_map_rgb(tam_res["cues"]["ink"], (H, W))
    elif step == 4: left, right = tam_arr, cue_map_rgb(tam_res["cues"]["copymove"], (H, W))
    elif step in (5, 6): left, right = tam_arr, overlay_rgb(tam_arr, tam_res["heat_px"])
    else: left, right = doc_clean["arr"], overlay_rgb(doc_clean["arr"], doc_clean["res"]["heat_px"])
    for k, im_arr in enumerate((left, right)):
        fr.paste(pil(im_arr).resize((250, 350)), (18 + k*270, 118))
        d.rectangle([18+k*270, 118, 268+k*270, 468], outline=(56, 62, 80))
    d.text((18, 474), "INPUT SCAN", font=font("sans_bold", 12), fill=(130, 136, 152))
    d.text((288, 474), "EVIDENCE VIEW", font=font("sans_bold", 12), fill=(255, 120, 90))
    x0 = 580
    d.rectangle([x0-12, 112, FW-14, 474], fill=(20, 23, 31), outline=(56, 62, 80))
    d.text((x0, 124), "CUE PANEL", font=font("sans_bold", 15), fill=(255, 90, 54))
    yy = 152
    cues = fired_cues(tam_res) if step >= 5 else (
        [{"cue": "Noise residual", "strength": float(tam_res["cues"]["noise"].max())}] if step >= 2 else [])
    if step >= 3: cues.append({"cue": "Font & ink", "strength": float(tam_res["cues"]["ink"].max())})
    if step >= 4: cues.append({"cue": "Copy-move", "strength": float(tam_res["cues"]["copymove"].max())})
    for c in cues[:4]:
        d.text((x0, yy), c["cue"], font=font("sans_bold", 14), fill=(235, 238, 245))
        d.rectangle([x0, yy+20, x0+250, yy+28], fill=(38, 42, 56))
        d.rectangle([x0, yy+20, x0+int(250*min(1, c["strength"])), yy+28], fill=(255, 90, 54))
        yy += 42
    if step >= 5:
        v, _ = verdict(tam_res)
        d.text((x0, yy+4), f"VERDICT: {v}", font=font("sans_bold", 15), fill=(255, 120, 90))
        d.text((x0, yy+26), f"score {tam_res['score']:.2f} · conf {tam_res['confidence']:.2f}", font=font("sans", 13), fill=(160, 166, 182))
    if step == 7:
        d.text((x0, 380), f"F1 {kpis['f1']:.2f}   AUROC {kpis['auroc']:.2f}", font=font("sans_bold", 18), fill=(110, 220, 160))
        d.text((x0, 408), f"false flags {kpis['ffr']*100:.0f}%   {kpis['time']:.1f}s/page", font=font("sans", 14), fill=(160, 166, 182))
    d.rectangle([0, FH-26, FW, FH], fill=(22, 25, 34))
    d.text((18, FH-22), "synthetic data · advisory evidence only · human reviewer decides · InkForge v" + APP_VERSION,
           font=font("sans", 12), fill=(120, 126, 142))
    return fr

def sim_gif(docs: dict, kpis: dict) -> bytes:
    dc = docs["Clean invoice (control)"]; dt = docs["Invoice — altered amount"]
    frames = [sim_frame(dc, dt, s, kpis) for s in range(len(SIM_SCRIPT))]
    buf = io.BytesIO()
    frames[0].save(buf, "GIF", save_all=True, append_images=frames[1:], duration=1400, loop=0)
    return buf.getvalue()

# ============================ InkForge professional console ============================
st.set_page_config(page_title="InkForge · Document Tamper Forensics", page_icon="🔥", layout="wide",
                   menu_items={"About": "InkForge v1.1 — multi-cue document tamper localization. CPU-only, no API keys."})
st.markdown("""<style>
.stApp{background:radial-gradient(1200px 600px at 80% -10%, #1a1024 0%, #0e1117 55%)}
block-container{padding-top:1.4rem}
h1,h2,h3{color:#f0f2f8;letter-spacing:.2px}
.card{background:#161922;border:1px solid #262b38;border-radius:14px;padding:16px 18px;margin-bottom:10px}
.kpi{background:linear-gradient(180deg,#181c27,#141720);border:1px solid #262b38;border-radius:14px;padding:14px 16px}
.kpi .l{font-size:12px;color:#9aa2b5;text-transform:uppercase;letter-spacing:.6px}
.kpi .v{font-size:28px;font-weight:800;color:#ff5a36;line-height:1.15}
.kpi .d{font-size:12px;margin-top:2px}
.ok{color:#4ade80}.warn{color:#fbbf24}
.pill{display:inline-block;padding:3px 11px;border-radius:20px;font-size:12px;font-weight:700;margin-right:6px}
.b-red{background:#3a1410;color:#ff6a4a;border:1px solid #ff5a36}
.b-green{background:#0f2a1c;color:#4ade80;border:1px solid #22c55e}
.b-amber{background:#332407;color:#fbbf24;border:1px solid #f59e0b}
.b-gray{background:#1d2230;color:#aab2c5;border:1px solid #333a4a}
.mono{font-family:Consolas,monospace;color:#9aa2b5;font-size:12px}
.sec{font-size:13px;font-weight:800;color:#ff5a36;text-transform:uppercase;letter-spacing:.8px;margin:6px 0 8px}
div[data-testid="stMetric"]{background:#161922;border:1px solid #262b38;border-radius:12px;padding:12px}
div[data-testid="stMetric"] [data-testid="stMetricValue"]{color:#ff5a36}
.stTabs [data-baseweb="tab-list"]{gap:6px}
.stTabs [data-baseweb="tab"]{background:#161922;border:1px solid #262b38;border-radius:10px 10px 0 0;padding:8px 16px}
.stTabs [aria-selected="true"]{background:#22161a;border-bottom:2px solid #ff5a36}
</style>""", unsafe_allow_html=True)

# ---- boot: auto-load realistic data + auto-start simulation ----
if "boot" not in st.session_state:
    with st.status("InkForge booting — generating labelled synthetic evidence…", expanded=True) as s:
        st.write("Rendering invoices & certificates · applying seeded edits · simulating scan + JPEG degradation…")
        st.session_state.docs = build_demo(11)
        st.session_state.kpis = demo_kpis(st.session_state.docs)
        st.session_state.gif = sim_gif(st.session_state.docs, st.session_state.kpis)
        st.session_state.audit = []
        log_event("boot", "6 demo documents analyzed (seed 11)")
        st.session_state.sim_step = 0; st.session_state.sim_play = True; st.session_state.sim_speed = 1.2
        st.session_state.approvals = {}; st.session_state.uploads = {}; st.session_state.lab_case_idx = 1
        st.session_state.reviewer = "Reviewer"
        st.session_state.boot = True
        s.update(label="Boot complete — live simulation starting", state="complete")

docs = st.session_state.docs; kpis = st.session_state.kpis

def kpi(col, label, value, ok, delta):
    col.markdown(f"<div class='kpi'><div class='l'>{label}</div><div class='v'>{value}</div>"
                 f"<div class='d {'ok' if ok else 'warn'}'>{'✅' if ok else '⚠️'} {delta}</div></div>", unsafe_allow_html=True)

def pill(text, cls): return f"<span class='pill {cls}'>{text}</span>"

# ---- sidebar ----
with st.sidebar:
    st.markdown("## 🔥 InkForge")
    st.caption("Forensic detection of altered scanned documents, stamps & signatures.")
    st.markdown(pill(f"v{APP_VERSION}", "b-gray") + pill("CPU-only", "b-green") + pill("LLM_MODE=stub", "b-green") + pill("no API keys", "b-green"), unsafe_allow_html=True)
    st.divider()
    seed = st.number_input("Generator seed", 1, 999, 11)
    if st.button("🔄 Regenerate demo data", use_container_width=True):
        st.session_state.docs = build_demo(int(seed))
        st.session_state.kpis = demo_kpis(st.session_state.docs)
        st.session_state.gif = sim_gif(st.session_state.docs, st.session_state.kpis)
        log_event("regenerate", f"seed {seed}"); st.session_state.sim_step = 0; st.rerun()
    st.divider()
    st.markdown("<div class='sec'>Acceptance targets</div>", unsafe_allow_html=True)
    st.markdown(f"- Pixel F1 ≥ **{TARGETS.f1}**\n- Image AUROC ≥ **{TARGETS.auroc}**\n- False flags < **{TARGETS.ffr*100:.0f}%**\n- < **{TARGETS.time:.0f}s** / page (CPU)")
    with st.expander("🧩 Model registry"):
        st.dataframe(pd.DataFrame(REGISTRY), hide_index=True, use_container_width=True)
    with st.expander("🛡 Governance & privacy"):
        st.caption("All demo documents are synthetic (no real PII). Outputs are advisory evidence, not proof of fraud. "
                   "A human reviewer decides. Audit log is retained for the session; export below.")
        st.download_button("⬇ Audit log (CSV)", pd.DataFrame(st.session_state.audit).to_csv(index=False).encode(),
                           "inkforge_audit.csv", "text/csv", use_container_width=True)
    st.divider()
    st.caption("InkForge C-01 · Computer Vision & Visual Intelligence · image forensics / document tamper localization.")

# ---- header + KPIs ----
st.markdown("# 🔥 InkForge — Document Tamper Forensics")
st.markdown(pill(f"{len(docs)} cases loaded", "b-gray") + pill("seed 11", "b-gray") +
            pill("calibrated" if "bench_cal" in st.session_state else "default calibration", "b-gray") +
            pill("● LIVE", "b-red"), unsafe_allow_html=True)
st.caption("Multi-cue tamper localization: noise residuals · font & ink consistency · copy-move → printable evidence map.")
c1, c2, c3, c4 = st.columns(4)
kpi(c1, "Localization F1", f"{kpis['f1']:.2f}", kpis['f1'] >= TARGETS.f1, f"target ≥ {TARGETS.f1}")
kpi(c2, "Image AUROC", f"{kpis['auroc']:.2f}", kpis['auroc'] >= TARGETS.auroc, f"target ≥ {TARGETS.auroc}")
kpi(c3, "False flags (clean)", f"{kpis['ffr']*100:.0f}%", kpis['ffr'] < TARGETS.ffr, f"target < {TARGETS.ffr*100:.0f}%")
kpi(c4, "Analysis time", f"{kpis['time']:.1f}s", kpis['time'] < TARGETS.time, f"budget {TARGETS.time:.0f}s/page")

tab_sim, lab, tab_queue, tab_bench = st.tabs(["▶ Live Simulation", "🔬 Evidence Lab", "🗂 Case Queue", "📊 Benchmark & Calibration"])

# ================= LIVE SIMULATION =================
with tab_sim:
    a1, a2, a3, a4, a5 = st.columns([1, 1, 1.3, 1.7, 2])
    if a1.button("⏸ Pause" if st.session_state.sim_play else "▶ Play", use_container_width=True):
        st.session_state.sim_play = not st.session_state.sim_play
    if a2.button("⏮ Restart", use_container_width=True):
        st.session_state.sim_step = 0; st.session_state.sim_play = True
    st.session_state.sim_speed = a3.select_slider("Speed", [0.6, 1.2, 2.0], value=st.session_state.sim_speed)
    a4.markdown(pill("● REC", "b-red") + " synthetic storyboard · 01:30 loop", unsafe_allow_html=True)
    a5.download_button("⬇ Export simulation (GIF)", st.session_state.gif, "inkforge_simulation.gif", "image/gif", use_container_width=True)

    def render_sim():
        step = st.session_state.sim_step
        ts, title, desc = SIM_SCRIPT[step]
        st.progress((step+1)/len(SIM_SCRIPT), text=f"{ts} / 01:30 — {title}")
        st.markdown(f"**{title}** — {desc}")
        dc, dt = docs["Clean invoice (control)"], docs["Invoice — altered amount"]
        st.image(sim_frame(dc, dt, step, kpis), use_container_width=True)
        cols = st.columns(6)
        for j, sname in enumerate(STAGES):
            done = step >= j+1; active = step == j+1
            cols[j].markdown(f"<div class='card' style='padding:8px;text-align:center'><div class='mono'>"
                             f"{'🟠' if active else ('✅' if done else '⬜')}</div><div style='font-size:11px;color:#cfd4e0'>{sname}</div></div>",
                             unsafe_allow_html=True)
        if step >= 5:
            r = dt["res"]; v, why = verdict(r)
            st.markdown(pill(v, verdict_class(r)) + f" score **{r['score']:.2f}** · confidence **{r['confidence']:.2f}** — {why}", unsafe_allow_html=True)
        st.caption("Auto-playing. Pause to inspect · export the GIF · capture MP4 with Win+G / OBS while it plays.")
        if st.session_state.sim_play:
            st.session_state.sim_step = (step + 1) % len(SIM_SCRIPT)
    fragment = getattr(st, "fragment", None)
    if fragment is not None:
        @fragment(run_every=st.session_state.sim_speed if st.session_state.sim_play else None)
        def sim_player(): render_sim()
        sim_player()
    else:
        render_sim()
        if st.button("Next step"):
            st.session_state.sim_step = (st.session_state.sim_step + 1) % len(SIM_SCRIPT); st.rerun()
    with st.expander("📈 Real pipeline latency (this demo, CPU)"):
        lat = docs["Invoice — altered amount"]["res"]["times"]
        st.bar_chart(pd.DataFrame({"stage": list(lat.keys())[:-1], "seconds": [lat[k] for k in list(lat.keys())[:-1]]}).set_index("stage"))

# ================= EVIDENCE LAB =================
with lab:
    names = list(docs.keys())
    idx = min(st.session_state.get("lab_case_idx", 1), len(names)-1)
    sel = st.selectbox("Case", names, index=idx)
    st.session_state.lab_case_idx = names.index(sel)
    d = docs[sel]; res = d["res"]
    top_l, top_r = st.columns([3, 2])
    with top_l:
        view = st.radio("Evidence view", ["Fused heat-map", "Noise cue", "Ink cue", "Copy-move cue", "Clean control compare"], horizontal=True)
        with st.expander("🎛 Fusion controls (live re-fusion)", expanded=False):
            fc1, fc2, fc3 = st.columns(3)
            w1 = fc1.slider("Noise weight", 0.0, 1.5, 1.0, 0.05)
            w2 = fc2.slider("Ink weight", 0.0, 1.5, 1.0, 0.05)
            w3 = fc3.slider("Copy-move weight", 0.0, 1.5, 1.0, 0.05)
            thr = st.slider("Localization threshold (block gate)", 0.30, 0.98, float(DEFAULT_CAL["block_thr"]), 0.01)
            alpha = st.slider("Overlay opacity", 0.15, 0.9, 0.55, 0.05)
            zoom = st.checkbox("Zoom to strongest region", True)
        heat, pred, score = fuse(res["cues"]["noise"], res["cues"]["ink"], res["cues"]["copymove"],
                                 (w1, w2, w3), thr, DEFAULT_CAL["img_thr"])
        heat_px = upsample(heat, (H, W))
        if view == "Fused heat-map": ev_img = overlay_rgb(d["arr"], heat_px, alpha)
        elif view == "Noise cue": ev_img = cue_map_rgb(res["cues"]["noise"], (H, W))
        elif view == "Ink cue": ev_img = cue_map_rgb(res["cues"]["ink"], (H, W))
        elif view == "Copy-move cue": ev_img = cue_map_rgb(res["cues"]["copymove"], (H, W))
        else:
            cc = docs["Clean invoice (control)"]
            ev_img = overlay_rgb(cc["arr"], cc["res"]["heat_px"], alpha)
        ia, ib = st.columns(2)
        ia.image(d["arr"], caption="Input scan", use_container_width=True)
        ib.image(ev_img, caption=f"{view} · live score {score:.2f}", use_container_width=True)
        st.image(heat_legend(), caption="Heat legend")
        if zoom and view != "Clean control compare":
            crop, box = auto_crop(ev_img, heat_px)
            st.image(crop, caption=f"Zoomed evidence region {box}", use_container_width=True)
        if d["gt"].sum():
            f1live = pixel_f1(upsample(pred.astype(np.float32), (H, W)) > 0.5, d["gt"])
            st.caption(f"Ground-truth edit: **{d['meta']['info'].get('edit')}** · live pixel F1 **{f1live:.3f}** · case `{d['case_id']}` · hash `{res['hash']}`")
    with top_r:
        v, why = verdict(res)
        st.markdown(f"### {pill(v, verdict_class(res))}", unsafe_allow_html=True)
        st.caption(why)
        st.metric("Tamper score", f"{res['score']:.3f}")
        st.progress(min(1.0, res["score"]), text=f"score vs image gate {DEFAULT_CAL['img_thr']:.2f}")
        st.metric("Confidence", f"{res['confidence']:.2f}")
        if res["abstain"]: st.warning("Abstention band — routed to human review.")
        st.markdown("<div class='sec'>Cues that fired</div>", unsafe_allow_html=True)
        fc = fired_cues(res)
        if fc:
            for c in fc:
                st.markdown(f"<div class='card'><b>{c['cue']}</b> <span class='mono'>{c['strength']:.2f}</span><br>"
                            f"<span style='font-size:13px;color:#cfd4e0'>{c['detail']}</span></div>", unsafe_allow_html=True)
        else:
            st.success("No cue exceeded its threshold — consistent with a clean scan.")
        st.markdown("<div class='sec'>Stamp / seal module</div>", unsafe_allow_html=True)
        stamps = stamp_regions(d["arr"])
        if stamps:
            for sreg in stamps:
                st.markdown(f"<div class='card' style='padding:10px'><span style='display:inline-block;width:12px;height:12px;"
                            f"background:rgb{sreg['color']};border-radius:3px;margin-right:6px'></span>"
                            f"<b>{sreg['kind']}</b> <span class='mono'>box {sreg['box']} · {sreg['area']}px</span></div>", unsafe_allow_html=True)
        else:
            st.caption("No colored-ink seal regions detected.")
        st.markdown("<div class='sec'>Stage timing (CPU)</div>", unsafe_allow_html=True)
        st.dataframe(pd.DataFrame([{"stage": k, "seconds": round(vv, 3)} for k, vv in res["times"].items()]),
                     hide_index=True, use_container_width=True)
    st.divider()
    st.markdown("<div class='sec'>Human-approval gate & exports</div>", unsafe_allow_html=True)
    g1, g2, g3, g4 = st.columns([1.4, 1.6, 1.4, 2.6])
    reviewer = g1.text_input("Reviewer", st.session_state.reviewer)
    st.session_state.reviewer = reviewer
    status = g2.selectbox("Decision", ["Pending review", "Approved — escalate", "Overridden — clear"], key=f"appr_{sel}")
    if g3.button("Record decision", use_container_width=True):
        st.session_state.approvals[sel] = {"status": status, "reviewer": reviewer, "time": now()}
        log_event("decision", f"{sel}: {status} by {reviewer}"); st.toast("Decision recorded in audit log")
    ov_full = overlay_rgb(d["arr"], res["heat_px"])
    g4.download_button("⬇ Evidence bundle (ZIP)", evidence_bundle(sel, d["meta"], res, ov_full, reviewer),
                       f"inkforge_{d['case_id']}.zip", "application/zip", use_container_width=True)
    e1, e2, e3 = st.columns(3)
    e1.download_button("⬇ Report (HTML)", report_html(sel, d["meta"], res, ov_full, reviewer), f"inkforge_{d['case_id']}.html", "text/html", use_container_width=True)
    e2.download_button("⬇ Evidence (JSON)", report_json(sel, d["meta"], res), f"inkforge_{d['case_id']}.json", "application/json", use_container_width=True)
    e3.download_button("⬇ Overlay (PNG)", png_bytes(ov_full), f"inkforge_{d['case_id']}_overlay.png", "image/png", use_container_width=True)
    if status == "Pending review":
        st.warning("Escalation is gated: record a reviewer decision before any irreversible action. Output is advisory, not proof of fraud.")
    with st.expander("🧾 Case audit trail"):
        case_log = [a for a in st.session_state.audit if sel in a["detail"]] or st.session_state.audit[-5:]
        st.dataframe(pd.DataFrame(case_log), hide_index=True, use_container_width=True)

# ================= CASE QUEUE =================
with tab_queue:
    st.markdown("<div class='sec'>Batch intake</div>", unsafe_allow_html=True)
    ups = st.file_uploader("Drop scans to analyze (PNG/JPG, multiple allowed, resized to 1000×1400)",
                           type=["png", "jpg", "jpeg"], accept_multiple_files=True)
    if ups:
        bar = st.progress(0.0, text="Analyzing uploads…")
        for j, up in enumerate(ups):
            key = (up.name, up.size)
            if key not in st.session_state.uploads:
                try:
                    im = Image.open(up).convert("RGB").resize((W, H), Image.LANCZOS)
                    a = arr(im); r = analyze(a, st.session_state.get("bench_cal", DEFAULT_CAL))
                    nm = f"Upload — {up.name}"
                    st.session_state.uploads[key] = nm
                    docs[nm] = {"arr": a, "gt": np.zeros((H, W), np.uint8),
                                "meta": {"kind": "upload", "tamper": "unknown", "seed": -1, "info": {"edit": "unknown"}},
                                "res": r, "seed": -1, "case_id": f"U-{j+1:03d}"}
                    log_event("analyze-upload", up.name)
                except Exception as ex:
                    st.error(f"Could not analyze {up.name}: {type(ex).__name__}")
            bar.progress((j+1)/len(ups), text=f"Analyzed {j+1}/{len(ups)}")
        bar.empty()
    q1, q2 = st.columns([2, 2])
    filt = q1.selectbox("Filter", ["All", "Flagged", "Clean", "Uncertain"])
    search = q2.text_input("Search case", "")
    rows = []
    for nm, d in docs.items():
        r = d["res"]; v, _ = verdict(r)
        if filt == "Flagged" and not r["flagged"]: continue
        if filt == "Clean" and (r["flagged"] or r["abstain"]): continue
        if filt == "Uncertain" and not r["abstain"]: continue
        if search and search.lower() not in nm.lower(): continue
        appr = st.session_state.approvals.get(nm, {}).get("status", "Pending review")
        rows.append({"case": nm, "id": d["case_id"], "kind": d["meta"]["kind"], "verdict": v,
                     "score": round(r["score"], 3), "confidence": round(r["confidence"], 2),
                     "review": appr, "time_s": round(r["times"]["total"], 2)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True,
                 column_config={"score": st.column_config.ProgressColumn("score", min_value=0, max_value=1, format="%.2f"),
                                "confidence": st.column_config.ProgressColumn("confidence", min_value=0, max_value=1, format="%.2f")})
    j1, j2 = st.columns([3, 1])
    jump = j1.selectbox("Open in Evidence Lab", list(docs.keys()), key="jump_case")
    if j2.button("Open →", use_container_width=True):
        st.session_state.lab_case_idx = list(docs.keys()).index(jump); st.toast("Opened in Evidence Lab")
    if st.button("⬇ Export all cases (ZIP of evidence bundles)", use_container_width=True):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for nm, d in docs.items():
                ov = overlay_rgb(d["arr"], d["res"]["heat_px"])
                z.writestr(f"{d['case_id']}/report.html", report_html(nm, d["meta"], d["res"], ov, st.session_state.reviewer))
                z.writestr(f"{d['case_id']}/evidence.json", report_json(nm, d["meta"], d["res"]))
                z.writestr(f"{d['case_id']}/overlay.png", png_bytes(ov))
        st.download_button("⬇ Download queue bundle", buf.getvalue(), "inkforge_queue.zip", "application/zip")

# ================= BENCHMARK =================
with tab_bench:
    st.markdown("### Seeded synthetic benchmark · ground truth from the generator · template split")
    if "bench" not in st.session_state:
        st.info("Full evaluation: 6 clean calibration scans + 10 tampered cases + 6 clean controls (~35 s on CPU).")
        if st.button("🚀 Run full benchmark", use_container_width=True):
            st.session_state.bench = run_benchmark()
            st.session_state.bench_cal = st.session_state.bench["cal"]
            log_event("benchmark", "22-case evaluation"); st.rerun()
    else:
        b = st.session_state.bench
        m1, m2, m3, m4 = st.columns(4)
        kpi(m1, "Pixel F1 (mean)", f"{b['f1']:.3f}", b['f1'] >= TARGETS.f1, f"target ≥ {TARGETS.f1}")
        kpi(m2, "Image AUROC", f"{b['auroc']:.3f}", b['auroc'] >= TARGETS.auroc, f"target ≥ {TARGETS.auroc}")
        kpi(m3, "False-flag rate", f"{b['ffr']*100:.1f}%", b['ffr'] < TARGETS.ffr, f"target < {TARGETS.ffr*100:.0f}%")
        kpi(m4, "Avg time / page", f"{b['time']:.2f}s", b['time'] < TARGETS.time, f"budget {TARGETS.time:.0f}s")
        gate = pd.DataFrame([
            {"metric": "Pixel F1", "target": f"≥ {TARGETS.f1}", "measured": round(b['f1'], 3), "pass": b['f1'] >= TARGETS.f1},
            {"metric": "Image AUROC", "target": f"≥ {TARGETS.auroc}", "measured": round(b['auroc'], 3), "pass": b['auroc'] >= TARGETS.auroc},
            {"metric": "False-flag rate", "target": f"< {TARGETS.ffr}", "measured": round(b['ffr'], 3), "pass": b['ffr'] < TARGETS.ffr},
            {"metric": "Analysis time", "target": f"< {TARGETS.time}s", "measured": round(b['time'], 2), "pass": b['time'] < TARGETS.time}])
        st.markdown("<div class='sec'>CI acceptance gate</div>", unsafe_allow_html=True)
        st.dataframe(gate, hide_index=True, use_container_width=True)
        st.success("ALL TARGETS MET — release gate green." if gate["pass"].all() else "Some targets missed — see table.")
        cc1, cc2 = st.columns(2)
        with cc1:
            st.markdown("<div class='sec'>Image-level confusion</div>", unsafe_allow_html=True)
            cm = b["conf"]
            st.dataframe(pd.DataFrame([{"": "Predicted tamper", "Actual tamper": cm["TP"], "Actual clean": cm["FP"]},
                                       {"": "Predicted clean", "Actual tamper": cm["FN"], "Actual clean": cm["TN"]}]).set_index(""),
                         use_container_width=True)
        with cc2:
            st.markdown("<div class='sec'>Per-type localization F1</div>", unsafe_allow_html=True)
            df = pd.DataFrame(b["rows"]); pt = df[df["F1"].notna()].groupby("type")["F1"].mean()
            st.bar_chart(pt)
        st.markdown(f"Calibrated thresholds: block gate **{b['cal']['block_thr']:.3f}**, image gate **{b['cal']['img_thr']:.3f}** "
                    f"(conformal-style quantiles on clean controls).")
        st.dataframe(df, hide_index=True, use_container_width=True)
        st.markdown("<div class='sec'>Score separation (tampered vs clean)</div>", unsafe_allow_html=True)
        bins = np.linspace(0, 1, 11); sarr = np.array(b["scores"]); larr = np.array(b["labels"])
        chart = pd.DataFrame({"bin": [f"{bins[i]:.1f}-{bins[i+1]:.1f}" for i in range(10)],
            "tampered": [int(((sarr[larr==1] >= bins[i]) & (sarr[larr==1] < bins[i+1])).sum()) for i in range(10)],
            "clean": [int(((sarr[larr==0] >= bins[i]) & (sarr[larr==0] < bins[i+1])).sum()) for i in range(10)]}).set_index("bin")
        st.bar_chart(chart)
        d1, d2 = st.columns(2)
        d1.download_button("⬇ Benchmark results (CSV)", df.to_csv(index=False).encode(), "inkforge_benchmark.csv", "text/csv", use_container_width=True)
        if d2.button("🔁 Re-run benchmark", use_container_width=True):
            del st.session_state.bench; st.rerun()

st.divider()
st.caption(f"InkForge v{APP_VERSION} · C-01 · synthetic demo · advisory evidence only · no real PII · human reviewer decides · "
           "record MP4 with Windows Game Bar (Win+G) or OBS while the simulation plays.")