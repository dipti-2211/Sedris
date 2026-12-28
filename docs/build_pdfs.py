"""Local editable layout source. Run from the project root on macOS with reportlab and Pillow installed."""
import csv
from io import BytesIO
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from PIL import Image
from pathlib import Path
Path('output/pdf').mkdir(exist_ok=True, parents=True)
for k,f in {'Body':'Arial.ttf','Strong':'Arial Bold.ttf','Title':'Georgia.ttf','Mono':'Andale Mono.ttf','Italic':'Georgia Italic.ttf'}.items():
 fm.registerFont(TTFont(k,'/System/Library/Fonts/Supplemental/'+f))
fm.registerFontFamily('Body',normal='Body',bold='Strong',italic='Italic',boldItalic='Strong')
W,H=A4
M=41; R=W-M; U=W-2*M
ink='#123831';body='#283E3B';dull='#47625D';orange='#AE451F';peach='#FBEADE';cream='#FAFAF5';mint='#E2EFE7';white='#FFFFFF';line='#CEDBD4'
def C(x):return HexColor(x)
def rect(x,y,w,h,fill,rad=0):
 c.setFillColor(C(fill));c.roundRect(x,H-y-h,w,h,rad,fill=1,stroke=0)
def txt(x,y,t,font='Body',s=11,col=ink,align='left'):
 c.setFillColor(C(col));c.setFont(font,s)
 getattr(c,{'left':'drawString','right':'drawRightString','centre':'drawCentredString'}[align])(x,H-y-s,t)
def rule(y):rect(M,y,U,.65,line)
def para(t,x,y,w,s=11.2,col=body,leading=None,draw=True):
 p=Paragraph(t,ParagraphStyle('p',fontName='Body',fontSize=s,leading=leading or s*1.38,textColor=C(col),splitLongWords=True))
 h=p.wrap(w,2000)[1]
 if draw:p.drawOn(c,x,H-y-h)
 return h
def new(name,title,n):
 global c,page,total,book
 c=canvas.Canvas('output/pdf/'+name+'.pdf',pagesize=A4,pageCompression=1)
 c.setTitle(title);c.setAuthor('Dipti Singh');c.setSubject('Wearable colour recognition')
 page=0;total=n;book='DESIGN REPORT'
def start(tag,title,sub):
 global y,page
 page+=1
 rect(0,0,W,H,cream)
 for i,col in enumerate((ink,'#72AB8A','#EC824F')):
  c.setFillColor(C(col));c.circle(M+6+10*i,H-40,6,stroke=0,fill=1)
 txt(M+40,30,'Colour','Title',16);txt(R,34,book+'    /    '+str(page).zfill(2),'Mono',9.4,dull,'right');rule(60)
 txt(M,80,tag.upper(),'Strong',9.4,orange)
 font=30
 while fm.stringWidth(title,'Title',font)>U:font-=.5
 txt(M,97,title,'Title',font)
 y=146+para(sub,M,146,U,12.3,dull,17)+20
 c.bookmarkPage('p'+str(page));c.addOutlineEntry(title,'p'+str(page))
def end():
 print(book,page,round(y))
 if y>792:raise ValueError(f'Page {page} overflows at {y}')
 rule(796);txt(M,807,'DIPTI SINGH     /     SEDRIS VISION     /     AI PRODUCT INTERN','Mono',8.7,dull)
 txt(R,806,f'{page:02}   /   {total:02}','Mono',9,dull,'right')
 c.showPage()
def finish():
 assert total==page
 c.save()
def heading(t):
 global y
 txt(M,y,t,'Strong',14);y+=24
def p(t,s=11.2):
 global y
 y+=para(t,M,y,U,s)+13
def panel(tag,t,warm=False):
 global y
 h=para(t,0,0,U-32,11,draw=False)+49
 rect(M,y,U,h,peach if warm else mint,9)
 txt(M+16,y+12,tag.upper(),'Strong',9.2,orange if warm else ink)
 para(t,M+16,y+31,U-32,11)
 y+=h+16
def code(t):
 global y
 lines=t.strip('\n').split('\n')
 rect(M,y,U,29+len(lines)*15,ink,8)
 for i,a in enumerate(lines):
  size=min(10.3,(U-30)*1.65/max(1,len(a)))
  txt(M+15,y+12+i*15,a,'Mono',size,'#F4FFF4')
 y+=45+len(lines)*15
def table(cols,rows,widths,s=10.35,pad=8):
 global y
 widths=[U*w/sum(widths) for w in widths]
 for i,row in enumerate([cols]+rows):
  texts=[('<b>'+str(v)+'</b>' if i==0 or j==0 else str(v)) for j,v in enumerate(row)]
  h=max(para(v,0,0,widths[j]-2*pad,s,draw=False) for j,v in enumerate(texts))+2*pad
  rect(M,y,U,h,ink if i==0 else white if i%2 else '#EDF3EE')
  x=M
  for j,v in enumerate(texts):
   para(v,x+pad,y+pad,widths[j]-2*pad,s,white if i==0 else body)
   x+=widths[j]
  y+=h
 y+=16
def photo(name,x,top,w,h,boxes=True):
 f=name
 with Image.open(f) as src:
  iw,ih=src.size
  if str(f).startswith('my_photos/'):
   src.thumbnail((760,760))
   preview=BytesIO()
   src.convert('RGB').save(preview, format='JPEG', quality=92, optimize=True)
   preview.seek(0)
   f=ImageReader(preview)
 scale=min(w/iw,h/ih);iw*=scale;ih*=scale;x+=(w-iw)/2;top+=(h-ih)/2
 c.drawImage(f,x,H-top-ih,iw,ih)
 if boxes:
  for frac in (.16,.42,.8):
   a=min(iw,ih)*frac
   for col,l in [(ink,1.7),(white,.8)]:
    c.setStrokeColor(C(col));c.setLineWidth(l)
    c.rect(x+(iw-a)/2,H-top-(ih+a)/2,a,a,fill=0,stroke=1)
def flower():
 global y
 rect(M,y,U,176,ink,9)
 photo('samples/photos/flower.jpg',M+10,y+10,234,156)
 txt(M+263,y+25,'SPOKEN RESPONSE','Strong',9,'#A7D7B6')
 txt(M+263,y+48,'“Orange and red.”','Title',22,white)
 para('Teal foliage wins across the whole image. The central regions pick up the orange petals and red centre.',M+263,y+94,U-281,10.9,white)
 y+=195
def pairpics(a,b,ta,tb,ha=128):
 global y
 for i,(name,t) in enumerate(((a,ta),(b,tb))):
  w=U/2-6;x=M+i*(w+12)
  rect(x,y,w,ha+40,mint,8);photo(name,x+5,y+6,w-10,ha)
  txt(x+w/2,y+ha+14,t,'Strong',10,ink,'centre')
 y+=ha+56
new('Sedris-Colour','Colour | Product design and evaluation',8)
start('01   /   Product decision','What colour am I pointing at?','When a blind wearer says “Color”, the camera captures one frame. The offline backend returns a short description for the device to read aloud.')
flower()
heading('The user’s intent comes first')
p('Imagine choosing a shirt before leaving home. Hearing “white” because a wall fills most of the frame would be misleading. The useful answer describes the fabric near the aim point. A second colour helps when it occupies a substantial part of that area.')
p('The working assumption is that the wearer can bring the item near the centre. A single frame does not reveal intent. The design limits claims to visible colours and asks for a closer view when several compete. It never guesses an object name.')
heading('Install once, then run offline')
code('python -m pip install -r requirements.txt\npython run.py my_photos -o results.csv')
p('Use Python 3.10 or newer. Replace <b>my_photos</b> with any image folder. The CSV contains <b>image</b>, <b>response</b> and <b>time_taken_seconds</b>. The runtime is offline and uses one library, Pillow.',10.8)
panel('What changed with distance','The full stack triggered a request to move closer. Pointing at pink gave the same prompt. Bringing that fabric to the centre produced “Pink.” Pages 6 to 8 show all nine personal photos, including three misses.',True)
end()
start('02   /   Product analysis','What should the wearer hear?','These scenarios are design hypotheses. The responses aim to be short enough for speech and specific enough to guide the next action.')
table(['Situation','Likely need','Response strategy'],[
('Choosing a shirt','Distinguish navy from a lighter blue.','“Dark blue.” Give the shade only when brightness supports it.'),
('Matching socks','Know whether both colours matter.','“Blue and white.” Avoid claiming stripes from colour alone.'),
('Picking out a small item','Ignore a large contrasting table surface.','“Red in the centre.” State where the colour was found.'),
('A shelf of products','Find out whether the camera is aimed clearly.','“Several colours. Move closer to one item.”'),
('Black fabric in a dim room','Separate a dark item from an underexposed shot.','“It looks black. Try more light to check.”'),
('A glossy white package','Avoid false certainty about a washed-out label.','“It looks white. Glare may hide the colour.”')
],[25,32,43],10.4,7)
heading('Alternatives considered')
table(['Approach','Advantage','Reason for the choice'],[
('One centre pixel','Very little work.','One highlight can decide the answer. Retained as a baseline.'),
('Whole-frame mode','Stable on a plain surface.','Background often wins. Retained as a baseline.'),
('K-means in Lab','Groups similar shades.','Cluster count and initialisation add complexity. Clusters still need a target rule and names.'),
('Learned segmentation','May separate the object.','Needs weights, device profiling and a way to select the intended mask.'),
('Three spatial votes','Fast, explainable and deterministic.','Chosen for this prototype. The trade-off is reliance on aim.')
],[26,26,48],10.2,6)
end()
start('03   /   Implementation','From pixels to a sentence','A centre-biased vote is a transparent way to express the aiming assumption. Each pixel contributes to just one region.')
pairpics('samples/controls/red_target.png','samples/controls/off_axis.png','Centred target  /  “Red in the centre.”','Shifted target  /  “Blue.”',107)
heading('1   Decode and normalise')
p('Process one path at a time. Request reduced JPEG decoding, fit within 112 by 112 pixels, apply EXIF orientation and convert usable RGB profiles to sRGB. White is the backing colour for transparency. Frames under 16 pixels on the short side get a retry prompt.')
heading('2   Name each sampled pixel')
p('Near black, absolute channel differences matter more than hue. A small RGB spread selects black, grey or white. For the rest, HSV hue identifies a family and brightness and saturation separate cases such as brown versus orange. Average brightness and saturation within a family can add “light” or “dark”.')
heading('3   Weight area, then choose words')
p('The squares span 16%, 42% and 80% of the shorter side. Each band is normalised separately. For a colour with shares C, M and O, support is <b>0.50 C + 0.35 M + 0.15 O</b>. Pixels beyond the largest square are ignored.')
p('Exposure checks run first. A family filling at least 78% of the core and less than 30% of the outer band gets a location cue. Weak or fragmented evidence prompts a retake. Otherwise, a runner-up needs at least 23% support and 12% of the core to be spoken. Similar neutrals are simplified.')
panel('Why thresholds?','Each cutoff is a tunable design choice. The rules are easy to inspect, but the resulting support is not a calibrated probability. Thresholds need validation on field photos.')
end()
start('04   /   Development evaluation','What worked, and what failed','Two credited photos and twelve generated controls check colour families or prompts. Scoring ignores word order and shade qualifiers. These are development examples.')
pairpics('samples/photos/flower.jpg','samples/photos/china.jpg','Flower  /  orange and red','Lake and building  /  move closer',110)
table(['Input and intent','Expected','Actual response','Observation'],[
('Flower','Orange, red optional','Orange and red.','Teal wins across the frame. The centre pixel is red.'),
('Lake scene','Ask to re-aim','Several colours. Move closer to one item.','The leading colour had only 22% support.'),
('Red circle on blue','Red','Red in the centre.','Blue wins across the whole frame.'),
('Circle shifted right','Red','Blue.','Miss. Strong evidence at the wrong location.'),
('White spot on green','Green','Green.','The centre pixel alone was white.'),

],[22,20,28,30],9.9,6)
panel('Same scoring rule across 14 examples','The weighted method matched 13 of 14 cases. The whole-frame and centre-pixel methods each matched 5. Both baselines can give only one colour, so they cannot match a pair or a retry. See results/evaluation.csv for each decision.')
p('Photo credits • The two scikit-learn samples are distributed under CC BY 2.0. The source profiles are danielbuechele (china.jpg) and vultilion (flower.jpg). The bundled credit text and original URLs are in samples/ATTRIBUTION.txt. Overlays show sampling regions.',9.4)
end()
start('05   /   Deployment and next steps','How much work does it take?','Warm measurements on an arm64 Mac with Python 3.11.11 and Pillow 10.2.0. Latency, memory and battery use on the wearable remain unmeasured.')
table(['Workload','Calls','Median','95th percentile','Peak RSS'],[
('Mixed sample set','140','7.95 ms','11.82 ms','28.9 MiB'),
('12 MP JPEG','20','24.05 ms','24.76 ms','27.2 MiB'),
('12 MP PNG','20','204.59 ms','208.25 ms','72.4 MiB')],[28,12,18,23,19],10.6,8)
p('Run <b>python benchmark.py</b> to repeat. Each workload uses a fresh process after one untimed pass. The large images use the same 4000 by 3000 tiled photograph. Times include decode through response. Peak RSS includes the interpreter, libraries and decoder. It is the maximum resident memory of the worker.')
p('JPEG can shrink during decoding. PNG may require a full raster before resizing. Request a small camera frame on the device and measure on the actual hardware. The per-frame vote is bounded by the thumbnail size. Batch memory also includes the sorted list of paths.')
heading('Failure handling and privacy')
p('The runner isolates unreadable images, records a spoken retry message, then continues. It saves the CSV through a temporary file. Image content stays local. The optional review embeds thumbnails, so it should be treated as photo data.')
heading('Next tests, in priority order')
p('<b>1. Measure aim sensitivity.</b> Photograph the same item at several offsets and distances. Compare wrong-colour responses against retake frequency. Try an optional aiming cue with blind participants before changing default speech.')
p('<b>2. Vary illumination.</b> Compare daylight, warm LEDs, shadows and glare against known swatches. Check boundaries between navy and black or cream and white. Hold out a separate set before tuning thresholds.')
p('<b>3. Test with the intended users.</b> Ask whether a response helped complete a task. Record task success, repeat commands, unwanted detail, latency and battery cost. Avoid colour-only guidance for safety-critical decisions.')
end()
with open('results/personal/evaluation.csv', newline='', encoding='utf-8') as file:
 cases=list(csv.DictReader(file))
assert len(cases)==9 and sum(r['verdict']=='Match' for r in cases)==6

def trial(offset, captions, notes, height):
 global y
 rows=[]
 for i,(caption,note) in enumerate(zip(captions,notes)):
  r=cases[offset+i]
  num=r['image'][:2]
  assert int(num)==offset+i+1
  width=(U-20)/3
  x=M+i*(width+10)
  ok=r['verdict']=='Match'
  rect(x,y,width,height+45,mint if ok else peach,7)
  photo('my_photos/'+r['image'],x+5,y+6,width-10,height)
  txt(x+width/2,y+height+10,num+'    '+caption,'Strong',10.1,ink,'centre')
  txt(x+width/2,y+height+25,'MATCH' if ok else 'MISS','Mono',9,ink if ok else orange,'centre')
  rows.append((num,r['expected'],r['response'],note))
 y+=height+61
 table(['Case','Expected','Spoken response','Observation'],rows,[9,23,28,40],10.2,6)

start('06   /   Personal photos     •     28 December 2026','What changes when I move closer?',
      'I photographed the stack, pointed to the pink fabric, then brought it closer. The squares show which parts of each frame contributed to the answer.')
trial(0,['Full stack','Pointing at pink','Fabric centred'],[
 'Several layers cross the centre. A retry gives me a useful next step.',
 'My finger points above the centre. The system cannot follow the gesture.',
 'Pink fills the inner square and receives 93.5% of the weighted vote.'
],147)
heading('The same prompt can help or miss the point')
p('The first photo shows several possible targets. In the second, the fingertip clearly selects one. Both produced the same prompt. A more useful instruction would be “Bring one item closer and hold it in the centre.”')
panel('How I scored the nine photos','I compared each answer with the colour families or prompt I expected. I ignored shade words and colour order. The labels are visual estimates. I selected related views to show what changed with framing, so the match count describes these examples only.')
end()
start('07   /   Personal photos     •     Fabric and print','When does a second colour matter?',
      'I aimed at the orange shirt among other clothes, then moved closer to its lettering. The grey fabric tests whether one dark seam can change the answer.')
trial(3,['Shirt in clutter','Closer to the print','Grey beside a seam'],[
 'The whole frame favours brown. The inner square gives orange 59.7% of its vote.',
 'Beige reaches 27.3% of the weighted vote and 37.8% of the core. Both clear the cutoffs.',
 'The centre pixel is black. Grey wins 61.4% of the weighted vote across the three regions.'
],143)
heading('Why the closer view adds beige')
p('Orange received 43.8% of the vote in the wider view and 42.6% in the closer one. The difference was the amount of cream lettering inside the sampling area. I accepted either beige or white for the cream print alongside orange.')
panel('What a single pixel misses','The centre pixel gave “orange” for both shirt photos, losing the detail in the second. On the grey fabric, it landed on the dark seam. Sampling nearby pixels helped in both cases.')
end()
start('08   /   Personal photos     •     Patterns and small targets','Where does the background win?',
      'The first two views move from two objects to the stripes on one scarf. The last tests a small pink case surrounded by patterned bedding.')
trial(6,['Sleeve and scarf','Scarf stripes','Pink case'],[
 'Grey, brown and black compete near the edge of the scarf. The target is ambiguous.',
 'The dark stripe is recognised. Grey takes the place of the narrow white stripes.',
 'Pink fills 50.5% of the core but gets only 31.1% overall, below the 38% minimum.'
],125)
heading('What I would change next')
p('The centre pixel correctly identified the pink case. The wider vote included too much bedding. I would test a smaller sampling area for small objects and repeat the seam test to check whether that change introduces new errors.')
panel('Six matches across nine photos','Four answers named the expected colours and two correctly asked for a closer view. The three misses were the pointing gesture, the scarf stripes and the pink case. The centre pixel matched three cases and the whole frame matched two. Both baselines can give only one colour.')
p('Open <b>results/personal/review.html</b> in the extracted folder to compare all nine photos, the sampling regions, colour votes and timings offline.',10.3)
end()
finish()
