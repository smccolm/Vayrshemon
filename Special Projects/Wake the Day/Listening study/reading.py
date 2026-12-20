"""Ear-led reading. Positions are estimated attacks, not phoneme boundaries."""
from pathlib import Path
import re
here=Path(__file__).resolve().parent
sheet=(here.parent/'Suno lyrics.txt').read_text(encoding='utf-8').splitlines()
score=['']+[s.strip('()') for s in sheet if s and s[0]!='[']
assert len(score)==51
rows=[]
def line(i,onsets,end,txt=None,note='',role='lead',calls=0):
    sung=txt if txt else score[i]
    tokens=sung.split()
    assert len(tokens)==len(onsets),(i,tokens,onsets)
    bounds=onsets+[end]
    assert all(a<b for a,b in zip(bounds,bounds[1:]))
    rows.append(dict(id=len(rows)+1,source=i or None,a=onsets[0],b=end,text=sung,comment=note,role=role,calls=calls,
        words=[dict(text=w,a=a,b=b) for w,a,b in zip(tokens,bounds,bounds[1:])]))
def hook(i,attacks,end,desc='',role='refrain'):
    # Most calls place the W about a beat before the bass arrives on "day".
    on=[]
    for p in attacks:
        if type(p) is tuple:on.extend(p)
        else:on.extend([p,round(p+.26,2),round(p+.39,2)])
    line(i,on,end,', '.join(['Wake the day']*len(attacks)),desc,role,len(attacks))
def sound(a,b,w,why=''):
    line(0,[a],b,w,why,'vowel')
hook(1,[12.23,13.31,14.36],15.57,'Three calls before the space. The singers enter on a pickup.')
hook(2,[16.45,17.51,18.56],19.61,'A bright answering run fills the opening.')
hook(3,[20.65,21.72,22.78],24.04)
hook(4,[24.86,25.93,26.98],29.67,'The last day lengthens across the plucked reply.')
line(5,[31.42,31.56,31.70,32.36,32.53,32.67,33.28,33.54,33.66,34.12,34.27],35.15,note='Close, lower voice. The two river names share a vowel. The names here follow the intended spellings.')
line(6,[35.40,35.62,35.88,36.55,36.72,37.37,37.96,38.30,38.50,38.81,39.00],39.48,note='The consonants on silver, spoons and cups supply rhythmic edges.')
line(7,[39.53,39.82,40.60,40.76,41.66,41.95,42.07,42.52,42.66],43.59,note='Poitou has a conspicuous diphthong. Oléron runs into the preceding of.')
line(8,[43.75,44.01,44.78,44.94,45.92,46.25,46.82,47.13,47.36],48.10,note='Listen for a renewed breath before lemon and the overlap into the next pickup.')
for i,a,tail,end in [(9,47.99,[50.68,51.30],52.31),(10,52.20,[54.87,55.30],56.55),(11,56.42,[60.09],62.77)]:
    # The vowels run together. The vowel divisions mark melodic inflections.
    on=[round(a+d,2) for d in (0,.15,.28,.54,.69,.83,1.07,1.20,1.35,1.60,1.86,2.11)]
    line(i,on+tail,end,note=['The last vowels are one connected figure.','Listen for a higher turn on the second pass.','The last answer takes extra time over a drum build.'][i-9],role='choir')
hook(12,[62.71,63.76,64.81],65.80,'The rhythm section arrives on day. Compare with 0:12.')
hook(13,[66.89,67.96,69.00],69.99)
hook(14,[71.08,72.13,73.18],74.28)
sound(74.50,75.41,'Ah–ah','A high pickup where the written line leaves space.')
hook(15,[75.26,76.31,77.36],79.91,'The final syllable is extended and rearticulated.')
line(16,[79.66,79.85,79.98,80.72,80.88,81.04,81.79,81.92,82.04,82.62,82.77,82.92],83.71)
line(17,[83.62,83.89,84.14,84.94,85.08,85.21,85.94,86.08,86.23,86.82,86.93,87.15],87.98,note='A rising turn opens up room.')
line(18,[87.83,88.07,88.32,89.10,89.23,89.37,89.90,90.19,90.33,90.94,91.15,91.42],92.09)
line(19,[91.97,92.22,92.49,93.21,93.53,94.03,94.33,94.47,94.85,95.12,95.60],96.34,note='The end of this line supplies the next section’s repeated verb.')
line(20,[96.23,96.46,96.65,98.24,98.45,98.57,99.01,99.58],100.52,'Let it ring where the little rivers go','Only one distinct let it ring before where. The vowel takes the time of the written repeat.')
line(21,[100.39,100.60,100.82,102.47,102.70,102.88],103.65)
hook(22,[103.68,104.71],105.74,'Two distinct calls. The third slot goes to the entering lead.','reply')
line(23,[105.55,105.76,105.94,106.50,106.71,106.91],107.67)
line(24,[107.58,107.83,108.05,108.36,108.62,108.93],113.06,note='Reply opens into a changing chord across the next pickup.')
line(25,[112.77,113.02,113.26,113.88,114.33,114.97,115.15,115.33,115.78,116.02,116.32],117.19)
line(26,[116.98,117.23,117.42,121.06,121.27,121.53],125.49,note='Two long vowels. A high tone continues under the first returning call.')
hook(27,[124.26,125.30,126.33,127.36],128.28,'Four consecutive calls. The first is also a pickup to a much longer return.','reply')
hook(0,[129.43,130.47,131.50],132.47,'Extra refrain after the written answer. The start is soft.','added')
hook(0,[133.56,134.61,135.65],136.61,'Extra refrain.','added')
sound(136.92,137.84,'Ah–ah','High pickup returns.')
hook(0,[137.71,138.76,139.80],144.02,'Added refrain. Listen to the held last vowel as the next voice starts.','added')
line(28,[143.94,144.16,144.36,145.08,145.48],146.02)
line(29,[146.00,146.24,146.45,146.84,147.05],148.24)
line(30,[148.11,148.32,148.49,150.21,150.41,150.60],151.27)
hook(31,[151.18],152.17,'One compact call.','reply')
line(32,[152.18,152.45,153.23,153.39,154.31,154.68,155.31,155.56,155.81],156.50,note='The earlier lemon-blossom line is now much higher and more rhythmic.')
line(33,[156.40,156.61,156.82,158.46,158.67,158.90],159.46)
hook(34,[159.48],160.65,'One call. The lower river line enters as the rhythm section withdraws.','reply')
line(35,[160.55,160.79,161.03,161.70,161.89,162.05,162.69,162.90,163.04,163.52,163.70],164.97,note='The low color of the first verse comes back. The last name is less distinct here.')
line(36,[164.73,164.99,165.18,166.91,167.17,167.37],168.49,note='The second ring closes into a hum. No clear title answer for written line 37.')
sound(168.45,172.97,'Mm–mm','A closed and gently moving vowel replaces the expected reply. The low pulse resumes beneath it.')
sound(188.69,191.48,'Ah–ah','A wordless high arch after the instrumental passage.')
sound(191.90,196.36,'Oh–ah','The second arch climbs into the pickup of the returning street line.')
line(38,[196.15,196.39,196.56,197.34,197.71],198.25)
line(39,[198.19,198.44,198.70,199.07,199.24,199.64],200.42,note='A new answer changes the movement from keeping time to leaving the ground.')
line(40,[200.27,200.53,200.69,202.40,202.60,202.79],203.45)
hook(41,[203.39],204.48,'Single reply.','reply')
line(42,[204.38,204.67,205.42,205.64,206.49,206.68,206.84,207.22,207.47],208.60,note='The high group brings the lark line back.')
line(43,[208.58,208.81,209.00,210.65,210.86,211.09],211.72)
hook(44,[211.64],212.79,'Single reply.','reply')
line(45,[212.67,212.95,213.15,216.91,217.13,217.41],219.03,note='The second entrance is short and softer. A low plucked figure carries the pulse alone.')
hook(46,[221.03,222.09,223.12],224.12,'Quiet and high over the plucked pulse.')
hook(47,[225.17,226.24,227.29],228.34)
hook(48,[229.34,230.39,231.43],232.54)
sound(232.72,233.72,'Ah–ah','The same short upper answer precedes an unusually long day.')
hook(49,[233.51,237.69,245.94],251.26,'Three very long calls. The first vowel climbs. The next crest crosses the return of the drums.','sustained')
hook(50,[258.54,262.80,267.07],268.30,'Three separated, increasingly breathy calls with a plucked figure answering each one.','whisper')
# Do not turn long spaces into held syllables.
for r in rows:
    if r['source']==50:
        for j,t in zip([2,5,8],[259.94,263.88,268.30]):r['words'][j]['b']=t
    if r['source']==49:r['words'][5]['b']=245.81
assert set(x['source'] for x in rows)==set(range(51))-{0,37}|{None}
assert sum(x['calls'] for x in rows)==58
if __name__=='__main__':print('Events',len(rows),'tokens',sum(len(r['words']) for r in rows))
