"""Check the decoded star and window reflections on the issued Selin, hwōshe."""
from session import D, engine, movie_name, np, read, sp
import cv2


def check_motion(movie, seconds):
    # Follow the motion of the whole flare. A brightest-pixel detector can
    # jump from the saturated core to particles passing through the light.
    cmd = ['ffmpeg','-v','error','-i',str(movie),'-an','-vf','crop=1920:50:0:126',
           '-pix_fmt','gray','-frames:v',str(int(seconds*30)+1),'-f','rawvideo','pipe:1']
    point = np.array([[34.,21.]],dtype='f')

    def flow(a,b):
        q,status,_ = cv2.calcOpticalFlowPyrLK(a,b,point,None,winSize=(31,31),maxLevel=0)
        assert status[0,0], 'Lost the star'
        return q[0]-point[0]

    previous = None
    shifts = []
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        for frame in range(int(seconds*30)+1):
            row = np.frombuffer(proc.stdout.read(1920*50),np.uint8).reshape(50,1920)
            x = round(48+1823*frame/(30*seconds))
            patch = row[4:47,x-34:x+35].copy()
            if previous is not None:
                delta = .5*(flow(previous,patch)-flow(patch,previous))
                delta[0] += x-last
                shifts.append(np.linalg.norm(delta))
            previous,last = patch,x
    assert proc.returncode==0
    print(len(shifts)+1,'decoded frames, largest optical flow step',round(float(max(shifts)),3),'px')
    assert max(shifts)<1


def check_lights(movie, seconds):
    # Measure the change in warm light from the unlit to the lit village.
    # The reflection of local row y is row 295-y, apart from the ripples.
    cap = cv2.VideoCapture(str(movie))
    crops = []
    try:
        for k in [0,int(seconds*30)-6]:
            cap.set(cv2.CAP_PROP_POS_FRAMES,k)
            ok,pic = cap.read()
            assert ok
            crops.append(pic[78:386,16:1904].astype('f'))
    finally:
        cap.release()

    def gold(arr):
        return np.maximum(0,arr[:,:,2]*.8+arr[:,:,1]*.2-arr[:,:,0]*.85-40)

    gain = gold(crops[1])-gold(crops[0])
    # Independent reference points on the double-arched windows, in plot pixels.
    centers = [(92,88),(264,101),(488,91),(673,98),(895,86),(1155,95),
               (1370,100),(1570,88),(1791,97)]
    for x,y in centers:
        above = gain[y-4:y+5,x-6:x+7]
        below = gain[295-y-6:295-y+7,x-7:x+8]
        assert above.mean()>0 and below.mean()>5, x
        m = cv2.moments(np.maximum(0,below))
        dx = m['m10']/m['m00']-7
        dy = m['m01']/m['m00']-6
        assert np.hypot(dx,dy)<3,(x,dx,dy)
    print(len(centers),'lit towers and inverted reflections verified')


if __name__=='__main__':
    movie = engine/movie_name('09')
    seconds = read(D/'Performances/09/performance.json')['length']
    check_lights(movie,seconds)
    check_motion(movie,seconds)
